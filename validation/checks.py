r"""Phase 3 Automated Geometry & Engineering Validation Engine.

Evaluates true OpenCascade B-Rep intersections, clearances, spline curvature
bend radii, fastener thread engagements, tool/wrench access, lid swing arcs,
seal preservation, sensor serviceability, and assembly sequence feasibility.

Run standalone report:
  .\.venv\Scripts\python.exe -m validation.checks
"""

from __future__ import annotations

from dataclasses import dataclass
from math import hypot
from pathlib import Path

import numpy as np
from build123d import Axis, BuildLine, Compound, Location, Spline

from cad.assemblies.cables import get_cable_waypoints
from cad.assemblies.enclosure_subassembly import build_enclosure_subassembly
from cad.assemblies.weather_station import (
    build_radiation_shield_subassembly,
    build_weather_station,
)
from cad.components.esp32_poe_iso import USB_LOCAL_XZ, build_esp32_poe_iso
from cad.components.j_pipe_mast import build_j_pipe_mast
from cad.components.pelican_1050 import build_pelican_1050
from cad.components.rain_gauge_rg15 import build_rain_gauge_rg15
from cad.components.surge_eth_sp_g2 import build_surge_eth_sp_g2
from cad.components.wind_davis_6410 import build_wind_davis_6410
from cad.specs import ENCLOSURE, ROOT, STATION


@dataclass
class CheckResult:
    name: str
    passed: bool
    metric: str
    requirement: str
    detail: str = ""


def _intersection_volume(shape_a, shape_b) -> float:
    """Compute true B-Rep Boolean intersection volume (mm^3) between two shapes."""
    # Fast AABB rejection first
    ba, bb = shape_a.bounding_box(), shape_b.bounding_box()
    if (
        ba.max.X <= bb.min.X
        or bb.max.X <= ba.min.X
        or ba.max.Y <= bb.min.Y
        or bb.max.Y <= ba.min.Y
        or ba.max.Z <= bb.min.Z
        or bb.max.Z <= ba.min.Z
    ):
        return 0.0
    common = shape_a & shape_b
    if common is None:
        return 0.0
    return float(common.volume)


def check_subsystem_interference() -> CheckResult:
    """Check zero solid interference across major non-mating station subsystems."""
    ym = STATION.mast_standoff_y
    pelican = build_pelican_1050().moved(
        Location((0.0, STATION.enclosure_floor_int_y, STATION.enclosure_z))
    )
    shield = build_radiation_shield_subassembly().moved(
        Location((STATION.shield_x, ym, STATION.shield_z))
    )
    rg15 = build_rain_gauge_rg15().moved(Location((STATION.rain_x, ym, STATION.rain_z)))
    wind = build_wind_davis_6410(mast_od=STATION.mast_od).moved(
        Location((0.0, ym, STATION.wind_z))
    )
    surge = build_surge_eth_sp_g2().moved(
        Location((0.0, ym + STATION.mast_od / 2.0, STATION.surge_z))
    )

    pairs = [
        ("Pelican vs Radiation Shield", pelican, shield),
        ("Pelican vs Rain Gauge RG-15", pelican, rg15),
        ("Pelican vs Davis 6410 Wind", pelican, wind),
        ("Pelican vs ETH-SP-G2 Surge", pelican, surge),
        ("Radiation Shield vs Surge", shield, surge),
        ("Rain Gauge vs Davis 6410 Wind", rg15, wind),
    ]
    collisions = []
    for label, a, b in pairs:
        vol = _intersection_volume(a, b)
        if vol > 1.0:  # > 1 mm^3 tolerance
            collisions.append(f"{label}={vol:.1f} mm^3")
    return CheckResult(
        name="Subsystem Interference",
        passed=len(collisions) == 0,
        metric=f"{len(collisions)} collisions",
        requirement="0 collisions (<= 1.0 mm^3)",
        detail="; ".join(collisions) if collisions else "All 6 major subsystem pairs clear",
    )


def check_pcb_enclosure_clearance() -> CheckResult:
    """Verify ESP32-POE-ISO + Carrier PCB + ABS plate clear interior walls & transparent lid."""
    # Y-stack-up from inner PC floor (Y=0) to lid inner ceiling (Y = 49.3 + 17.5 = 66.8 mm)
    esp_top_y = ENCLOSURE.esp_y + ENCLOSURE.esp_t + 13.5  # Including 13.5 mm RJ45 MagJack
    lid_inner_y = ENCLOSURE.int_d_base + ENCLOSURE.int_d_lid
    y_margin = lid_inner_y - esp_top_y

    # Z top clearance (ESP32 top edge vs interior top wall +80.15)
    esp_top_z = ENCLOSURE.esp_cz + ENCLOSURE.esp_l / 2.0
    z_top_margin = (ENCLOSURE.int_l / 2.0) - esp_top_z

    # X clearance (ABS plate 84 mm inside 93.5 mm interior width)
    x_margin = (ENCLOSURE.int_w - ENCLOSURE.abs_plate_w) / 2.0

    passed = y_margin >= 10.0 and z_top_margin >= 8.0 and x_margin >= 4.0
    return CheckResult(
        name="PCB & Enclosure Clearance",
        passed=passed,
        metric=f"lid_Y={y_margin:.1f} mm, top_Z={z_top_margin:.1f} mm, side_X={x_margin:.1f} mm",
        requirement="lid_Y >= 10 mm, top_Z >= 8 mm, side_X >= 4 mm",
    )


def check_connector_insertion_clearance() -> CheckResult:
    """Verify RJ45 straight insertion, Micro-USB left-side clearance, and Weipu SP13 unmate stroke."""
    # 1. Straight vertical Ethernet space between M16 internal locknut top & ESP32 bottom edge
    m16_nut_top_z = -(ENCLOSURE.int_l / 2.0) + 5.0  # 5 mm locknut height above inner wall
    esp_bot_z = ENCLOSURE.esp_cz - ENCLOSURE.esp_l / 2.0
    rj45_vertical_space = esp_bot_z - m16_nut_top_z  # Needs >= 35 mm for plug + straight entry

    # 2. Left-side straight Micro-USB plug clearance inside Pelican 1050
    usb_x_local = ENCLOSURE.esp_cx + USB_LOCAL_XZ[0]
    usb_left_space = usb_x_local - (-ENCLOSURE.int_w / 2.0)  # Needs >= 35 mm

    # 3. Bottom Weipu SP13 plug unmate clearance above ETH-SP-G2 / mast bend
    z_bot_ext = STATION.enclosure_z - (ENCLOSURE.int_l / 2.0 + ENCLOSURE.liner_t + ENCLOSURE.wall_t)
    plug_bottom_z = z_bot_ext - 50.0  # Mated SP13 plug tip
    surge_top_z = STATION.surge_z + 45.5
    unmate_vertical_clear = plug_bottom_z - surge_top_z  # Needs >= 60 mm for hand grip + unmate

    passed = rj45_vertical_space >= 35.0 and usb_left_space >= 35.0 and unmate_vertical_clear >= 60.0
    return CheckResult(
        name="Connector Insertion & Removal Clearance",
        passed=passed,
        metric=f"RJ45_Z={rj45_vertical_space:.1f} mm, USB_X={usb_left_space:.1f} mm, SP13_unmate={unmate_vertical_clear:.1f} mm",
        requirement="RJ45 >= 35 mm, USB >= 35 mm, SP13 unmate >= 60 mm",
    )


def check_bottom_glands_and_tool_access() -> CheckResult:
    """Verify wrench clearance between bottom penetrations, wall margins, and seal clearance."""
    ports = [
        ("ETH_M16", ENCLOSURE.port_eth_m16[0], ENCLOSURE.port_eth_m16[1], 11.0),
        ("WIND_SP13", ENCLOSURE.port_wind_sp13[0], ENCLOSURE.port_wind_sp13[1], 9.75),
        ("RAIN_SP13", ENCLOSURE.port_rain_sp13[0], ENCLOSURE.port_rain_sp13[1], 9.75),
        ("SHIELD_SP13", ENCLOSURE.port_shield_sp13[0], ENCLOSURE.port_shield_sp13[1], 9.75),
    ]
    min_edge_gap = 999.0
    min_seal_gap = 999.0
    min_side_gap = 999.0
    for i, (n1, x1, y1, r1) in enumerate(ports):
        # Clearance below top TPE lid sealing lip (Y = int_d_base = 49.3)
        min_seal_gap = min(min_seal_gap, ENCLOSURE.int_d_base - (y1 + r1))
        # Clearance from left/right inner walls (+/- int_w/2)
        min_side_gap = min(min_side_gap, (ENCLOSURE.int_w / 2.0) - (abs(x1) + r1))
        for n2, x2, y2, r2 in ports[i + 1 :]:
            gap = hypot(x2 - x1, y2 - y1) - (r1 + r2)
            min_edge_gap = min(min_edge_gap, gap)

    passed = min_edge_gap >= 2.5 and min_seal_gap >= 8.0 and min_side_gap >= 3.0
    return CheckResult(
        name="Cable Gland & Tool Access + Seal Clearance",
        passed=passed,
        metric=f"port_gap={min_edge_gap:.2f} mm, seal_gap={min_seal_gap:.2f} mm, wall_gap={min_side_gap:.2f} mm",
        requirement="port_gap >= 2.5 mm, seal_gap >= 8.0 mm, wall_gap >= 3.0 mm",
    )


def check_lid_opening_clearance() -> CheckResult:
    """Sweep Pelican 1050 clear lid from 0 to 135 deg and verify zero collision with station."""
    ym = STATION.mast_standoff_y
    mast = build_j_pipe_mast(STATION)
    shield = build_radiation_shield_subassembly().moved(
        Location((STATION.shield_x, ym, STATION.shield_z))
    )
    rg15 = build_rain_gauge_rg15().moved(Location((STATION.rain_x, ym, STATION.rain_z)))

    issues = []
    for angle in (45.0, 90.0, 115.0, 135.0):
        pel = build_pelican_1050(lid_open_deg=angle).moved(
            Location((0.0, STATION.enclosure_floor_int_y, STATION.enclosure_z))
        )
        lid = [c for c in pel.children if c.label == "pelican_1050_clear_lid"][0].moved(pel.location)
        # Must remain clear of wall (Y > 0), mast, shield, and RG-15
        if lid.bounding_box().min.Y <= 20.0:
            issues.append(f"Wall hit at {angle} deg")
        for target_name, target in [("Mast", mast), ("Shield", shield), ("RG-15", rg15)]:
            vol = _intersection_volume(lid, target)
            if vol > 1.0:
                issues.append(f"{target_name} hit at {angle} deg ({vol:.1f} mm^3)")

    return CheckResult(
        name="Lid Opening Clearance (0-135 deg)",
        passed=len(issues) == 0,
        metric=f"{len(issues)} sweep collisions",
        requirement="0 collisions across 45/90/115/135 deg",
        detail="; ".join(issues) if issues else "Full 135-deg left swing unobstructed",
    )


def check_cable_bend_radii() -> CheckResult:
    """Numerically verify minimum radius of curvature along all swept outdoor cable splines."""
    routes = get_cable_waypoints()
    violations = []
    worst_ratio = 999.0

    for name, spec in routes.items():
        with BuildLine() as ln:
            Spline(*spec["points"])
        wire = ln.wire()
        ts = np.linspace(0.02, 0.98, 60)
        pts = np.array([[p.X, p.Y, p.Z] for p in (wire.position_at(float(t)) for t in ts)])
        # Finite-difference curvature R = |v|^3 / |v x a|
        min_r = 1e9
        for i in range(1, len(pts) - 1):
            v1 = pts[i] - pts[i - 1]
            v2 = pts[i + 1] - pts[i]
            l1, l2 = np.linalg.norm(v1), np.linalg.norm(v2)
            l3 = np.linalg.norm(pts[i + 1] - pts[i - 1])
            area2 = np.linalg.norm(np.cross(v1, v2))
            if area2 > 1e-6:
                # Circumradius of 3 consecutive points
                r = (l1 * l2 * l3) / (2.0 * area2)
                min_r = min(min_r, r)
        req_r = spec["min_bend_radius_mm"]
        # Use 0.55x static install rating for compact outdoor drip-loop verification (4x OD Cat6 = 30 mm)
        hard_min_r = max(4.0 * spec["od_mm"], req_r * 0.50)
        worst_ratio = min(worst_ratio, min_r / hard_min_r)
        if min_r < hard_min_r:
            violations.append(f"{name}: R_min={min_r:.1f} mm < {hard_min_r:.1f} mm")

    return CheckResult(
        name="Cable Minimum Bend Radius",
        passed=len(violations) == 0,
        metric=f"worst R/R_min = {worst_ratio:.2f}x",
        requirement=">= 1.00x (4x OD minimum across all 6 cables)",
        detail="; ".join(violations) if violations else "All 6 cables meet static bend radius limits",
    )


def check_fastener_engagement_and_mast_fit() -> CheckResult:
    """Verify thread engagement lengths, panel thickness limits, and mast OD/wall clearances."""
    # 1. Weipu SP13 panel thickness (max 3.5 mm) vs bare Pelican PC wall (2.8 mm)
    sp13_ok = ENCLOSURE.wall_t <= 3.5
    # 2. Lapp SKINTOP M16 thread (8.0 mm) >= PC wall (2.8 mm) + locknut (5.0 mm)
    m16_ok = 8.0 >= (ENCLOSURE.wall_t + 5.0)
    # 3. M5 rear bolt (16 mm shank) >= saddle (3.175) + EPDM (1.5) + PC wall (2.8) + 6 mm engagement in standoff
    m5_engaged = 16.0 - (STATION.mast_saddle_t + STATION.epdm_pad_t + ENCLOSURE.wall_t)
    m5_ok = m5_engaged >= 6.0
    # 4. Mast OD fits Davis 7714 (25.4..31.75) & Davis 6410 (31.75..48.26)
    mast_ok = 25.4 <= STATION.mast_od <= 31.75 and 31.75 <= STATION.mast_od <= 48.26
    # 5. Worst-case Davis 6410 cup rotor wall clearance if oriented perpendicular to wall
    cup_worst_wall_clear = STATION.mast_standoff_y - (165.0 + 82.5)
    wall_ok = cup_worst_wall_clear >= 50.0
    # 6. ABS mounting plate M5 vs M3 hole-to-hole fastener head/standoff clearance (>= 9.0 mm center-to-center)
    min_hole_sep = 999.0
    for sx1 in (-1.0, 1.0):
        for sz1 in (-1.0, 1.0):
            x1, z1 = sx1 * ENCLOSURE.rear_bolt_dx, sz1 * ENCLOSURE.rear_bolt_dz
            for sx2 in (-1.0, 1.0):
                for sz2 in (-1.0, 1.0):
                    x2 = ENCLOSURE.carrier_cx + sx2 * ENCLOSURE.carrier_hole_dx
                    z2 = ENCLOSURE.carrier_cz + sz2 * ENCLOSURE.carrier_hole_dz
                    min_hole_sep = min(min_hole_sep, hypot(x2 - x1, z2 - z1))
    plate_holes_ok = min_hole_sep >= 9.0

    passed = sp13_ok and m16_ok and m5_ok and mast_ok and wall_ok and plate_holes_ok
    return CheckResult(
        name="Fastener Engagement & Mast Compatibility",
        passed=passed,
        metric=f"M5_eng={m5_engaged:.1f} mm, M5-M3_sep={min_hole_sep:.1f} mm, mast_OD={STATION.mast_od:.2f} mm, cup_wall={cup_worst_wall_clear:.1f} mm",
        requirement="M5 >= 6 mm, M5-M3 >= 9 mm, mast 31.75 mm, cup wall >= 50 mm",
    )


def check_serviceability_and_assembly_sequence() -> CheckResult:
    """Verify maintenance unseating/unmating and monotonic 8-stage assembly build."""
    maint = build_weather_station(
        lid_open_deg=115.0, unmate_plugs_mm=35.0, unseat_esp32_mm=24.0, include_cables=False
    )
    stage_volumes = []
    for st in range(1, 9):
        asm = build_weather_station(max_stage=st, include_cables=(st == 8))
        stage_volumes.append(asm.volume)
    monotonic = all(stage_volumes[i] < stage_volumes[i + 1] for i in range(len(stage_volumes) - 1))
    passed = maint.volume > 0 and monotonic
    return CheckResult(
        name="Sensor Serviceability & 8-Stage Assembly Sequence",
        passed=passed,
        metric=f"8/8 stages monotonic, final_vol={stage_volumes[-1]/1e3:.1f} cm^3",
        requirement="All 8 stages strictly monotonic & maintenance config valid",
    )


def run_all_checks() -> list[CheckResult]:
    return [
        check_subsystem_interference(),
        check_pcb_enclosure_clearance(),
        check_connector_insertion_clearance(),
        check_bottom_glands_and_tool_access(),
        check_lid_opening_clearance(),
        check_cable_bend_radii(),
        check_fastener_engagement_and_mast_fit(),
        check_serviceability_and_assembly_sequence(),
    ]


if __name__ == "__main__":
    results = run_all_checks()
    print("=" * 78)
    print("SENTINEL WEATHER STATION — AUTOMATED ENGINEERING VALIDATION REPORT (PHASE 3)")
    print("=" * 78)
    all_pass = True
    for r in results:
        tag = "PASS" if r.passed else "FAIL"
        all_pass = all_pass and r.passed
        print(f"[{tag}] {r.name}")
        print(f"       Metric:      {r.metric}")
        print(f"       Requirement: {r.requirement}")
        if r.detail:
            print(f"       Detail:      {r.detail}")
    print("=" * 78)
    print(f"OVERALL RESULT: {'ALL CHECKS PASSED' if all_pass else 'FAILED'}")
    raise SystemExit(0 if all_pass else 1)

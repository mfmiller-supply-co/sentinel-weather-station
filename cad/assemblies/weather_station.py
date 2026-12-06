r"""Master Parametric Assembly for the Sentinel Modular PoE Weather Station.

Combines all purchased components (cad/components/) and custom fabricated parts
(cad/parts/) into the complete station assembly in Master World Coordinates.
Supports:
  - assembled, exploded, open_enclosure, maintenance, cutaway, and staged builds
  - Reproducible STEP, STL, and glTF exports into exports/

Run from repository root:
  .\.venv\Scripts\python.exe -m cad.assemblies.weather_station
"""

from __future__ import annotations

from pathlib import Path

from build123d import Axis, Compound, Location, export_gltf, export_step, export_stl

from cad.assemblies.cables import build_station_cables
from cad.assemblies.enclosure_subassembly import build_enclosure_subassembly
from cad.components.fasteners import build_ubolt_mast
from cad.components.j_pipe_mast import build_j_pipe_mast
from cad.components.radiation_shield_davis_7714 import build_radiation_shield_davis_7714
from cad.components.rain_gauge_rg15 import build_rain_gauge_rg15
from cad.components.sensors_i2c import build_bmp390, build_sht45
from cad.components.surge_eth_sp_g2 import build_surge_eth_sp_g2
from cad.components.wind_davis_6410 import build_wind_davis_6410
from cad.parts.enclosure_mast_bracket import build_enclosure_mast_bracket
from cad.parts.rain_gauge_bracket import build_rain_gauge_bracket
from cad.parts.shield_sensor_mount import build_shield_sensor_mount
from cad.specs import ENCLOSURE, EXPORTS_DIR, STATION, EnclosureLayout, StationLayout


def build_radiation_shield_subassembly(
    stn: StationLayout = STATION,
    cutaway: bool = False,
    explode: float = 0.0,
) -> Compound:
    """Davis 7714 white passive radiation shield + internal SHT45 & BMP390 sensor mount."""
    shield = build_radiation_shield_davis_7714(
        mast_od=stn.mast_od,
        mast_offset_x=-stn.shield_x,
        cutaway=cutaway,
    )
    mount = build_shield_sensor_mount().moved(Location((0.0, 0.0, -explode * 110.0)))
    sht45 = build_sht45().moved(Location((0.0, 3.0, 12.0 - explode * 110.0)))
    bmp390 = build_bmp390().moved(Location((0.0, 3.0, -18.0 - explode * 110.0)))

    return Compound(
        label="radiation_shield_sensor_module",
        children=[shield, mount, sht45, bmp390],
    )


def build_weather_station(
    enc: EnclosureLayout = ENCLOSURE,
    stn: StationLayout = STATION,
    lid_open_deg: float = 0.0,
    explode: float = 0.0,
    unmate_plugs_mm: float = 0.0,
    unseat_esp32_mm: float = 0.0,
    shield_cutaway: bool = False,
    include_cables: bool = True,
    max_stage: int = 99,
) -> Compound:
    """Build the complete Sentinel Modular PoE Weather Station assembly.

    Stages (for Phase 6 assembly manual illustrations):
      1: J-Pipe Mast & Wall Hardware only
      2: + Ubiquiti ETH-SP-G2 Surge Protector
      3: + Enclosure Aluminum Mast Saddle & U-bolts
      4: + Pelican 1050 Electronics Enclosure Sub-Assembly
      5: + Davis 7714 Radiation Shield & SHT45/BMP390 Sensor Module
      6: + Hydreon RG-15 Rain Gauge & Standoff Arm
      7: + Davis 6410 Wind Speed & Direction Assembly
      8: + Complete Outdoor Cabling Harness & Drip Loops
    """
    children = []
    ym = stn.mast_standoff_y

    # Stage 1: White Aluminum J-Pipe Mounting Mast + Wall Lag Bolts
    if max_stage >= 1:
        children.append(build_j_pipe_mast(stn))

    # Stage 2: Ubiquiti ETH-SP-G2 Outdoor Ethernet Surge Protector (lower mast front)
    if max_stage >= 2:
        surge = build_surge_eth_sp_g2().moved(
            Location((0.0, ym + stn.mast_od / 2.0 + explode * 65.0, stn.surge_z))
        )
        surge_ubolt = build_ubolt_mast("surge_mast_ubolt", mast_od=stn.mast_od, leg_len=36.0).moved(
            Location((0.0, ym, stn.surge_z))
        )
        children.append(Compound(label="surge_protection_module", children=[surge, surge_ubolt]))

    # Stage 3: Fabricated Enclosure Mast Saddle Plate + 2x 316 SS Mast U-Bolts
    if max_stage >= 3:
        saddle = build_enclosure_mast_bracket(enc, stn).moved(
            Location((0.0, ym + stn.mast_od / 2.0 + explode * 30.0, stn.enclosure_z))
        )
        ub_top = build_ubolt_mast("enclosure_ubolt_upper", mast_od=stn.mast_od, leg_len=40.0).moved(
            Location((0.0, ym, stn.enclosure_z + 56.0))
        )
        ub_bot = build_ubolt_mast("enclosure_ubolt_lower", mast_od=stn.mast_od, leg_len=40.0).moved(
            Location((0.0, ym, stn.enclosure_z - 56.0))
        )
        children.append(
            Compound(label="enclosure_mast_mount_assembly", children=[saddle, ub_top, ub_bot])
        )

    # Stage 4: Portrait Pelican 1050 Electronics Hub
    if max_stage >= 4:
        enc_asm = build_enclosure_subassembly(
            cfg=enc,
            lid_open_deg=lid_open_deg,
            explode=explode,
            unmate_plugs_mm=unmate_plugs_mm,
            unseat_esp32_mm=unseat_esp32_mm,
        ).moved(Location((0.0, stn.enclosure_floor_int_y + explode * 70.0, stn.enclosure_z)))
        children.append(enc_asm)

    # Stage 5: Davis 7714 Passive Radiation Shield + SHT45/BMP390 (right side of mast, +X)
    if max_stage >= 5:
        shield_mod = build_radiation_shield_subassembly(
            stn=stn, cutaway=shield_cutaway, explode=explode
        ).moved(Location((stn.shield_x + explode * 95.0, ym, stn.shield_z)))
        children.append(shield_mod)

    # Stage 6: Hydreon RG-15 Optical Rain Gauge + Fabricated Aluminum Standoff Arm (left side, -X)
    if max_stage >= 6:
        rg_arm = build_rain_gauge_bracket(stn).moved(
            Location((-explode * 40.0, ym, stn.rain_z))
        )
        rg_ubolt = (
            build_ubolt_mast("rg15_mast_ubolt", mast_od=stn.mast_od, leg_len=36.0)
            .rotate(Axis.Z, 90)
            .moved(Location((0.0, ym, stn.rain_z - 20.0)))
        )
        rg15 = build_rain_gauge_rg15().moved(
            Location((stn.rain_x - explode * 85.0, ym, stn.rain_z + explode * 35.0))
        )
        children.append(
            Compound(label="rain_gauge_module", children=[rg_arm, rg_ubolt, rg15])
        )

    # Stage 7: Davis 6410 Wind Speed & Direction Assembly (mast top)
    if max_stage >= 7:
        wind = build_wind_davis_6410(mast_od=stn.mast_od).moved(
            Location((0.0, ym, stn.wind_z + explode * 110.0))
        )
        children.append(wind)

    # Stage 8: Routed Outdoor Cabling Harness (hidden in exploded view)
    if max_stage >= 8 and include_cables and explode == 0.0:
        children.append(build_station_cables(enc, stn))

    return Compound(label="sentinel_weather_station", children=children)


def export_all_cad(output_dir: Path = EXPORTS_DIR) -> dict[str, Path]:
    """Generate reproducible STEP, STL, and glTF artifacts for FreeCAD and Blender."""
    output_dir.mkdir(parents=True, exist_ok=True)
    exported: dict[str, Path] = {}

    configs = {
        "sentinel_station_assembled": build_weather_station(),
        "sentinel_station_open_enclosure": build_weather_station(lid_open_deg=115.0),
        "sentinel_station_exploded": build_weather_station(explode=1.0, include_cables=False),
        "sentinel_station_maintenance": build_weather_station(
            lid_open_deg=115.0, unmate_plugs_mm=35.0, unseat_esp32_mm=24.0, include_cables=False
        ),
        "sentinel_enclosure_assembled": build_enclosure_subassembly(),
        "sentinel_enclosure_exploded": build_enclosure_subassembly(explode=1.0),
        "sentinel_radiation_shield_cutaway": build_radiation_shield_subassembly(cutaway=True),
    }

    for name, asm in configs.items():
        step_path = output_dir / f"{name}.step"
        export_step(asm, str(step_path))
        exported[f"{name}.step"] = step_path

        gltf_path = output_dir / f"{name}.glb"
        export_gltf(asm, str(gltf_path), binary=True)
        exported[f"{name}.glb"] = gltf_path

    # Export individual fabricated parts as standalone STEP & STL for CNC/laser/3D printing
    from cad.parts.carrier_pcb import build_carrier_pcb
    from cad.parts.enclosure_mast_bracket import build_enclosure_mast_bracket
    from cad.parts.mounting_plate import build_mounting_plate
    from cad.parts.rain_gauge_bracket import build_rain_gauge_bracket
    from cad.parts.shield_sensor_mount import build_shield_sensor_mount

    fab_parts = {
        "fab_abs_mounting_plate": build_mounting_plate(),
        "fab_sentinel_carrier_pcb": build_carrier_pcb(),
        "fab_enclosure_mast_bracket": build_enclosure_mast_bracket(),
        "fab_rg15_standoff_bracket": build_rain_gauge_bracket(),
        "fab_shield_sensor_mount": build_shield_sensor_mount(),
    }
    for name, part in fab_parts.items():
        step_p = output_dir / f"{name}.step"
        stl_p = output_dir / f"{name}.stl"
        export_step(part, str(step_p))
        export_stl(part, str(stl_p))
        exported[f"{name}.step"] = step_p
        exported[f"{name}.stl"] = stl_p

    return exported


if __name__ == "__main__":
    files = export_all_cad()
    print(f"Exported {len(files)} CAD artifacts to {EXPORTS_DIR}:")
    for k, v in files.items():
        print(f"  - {k} ({v.stat().st_size / 1024:.1f} KB)")

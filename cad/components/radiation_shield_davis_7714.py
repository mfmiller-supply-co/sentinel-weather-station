"""Parametric build123d model of the Davis Instruments 7714 Passive Radiation Shield.

Dimensions per Davis 7714 datasheet & Phase 1 specifications:
  Outer louvered plate stack diameter: ~203 mm (8.0 in)
  Total plate stack height: ~205 mm (7 UV-stabilized white louvered plates + top cap)
  Internal sensor chamber: Ø63.5 mm x 107.9 mm (2.50 x 4.25 in)
  Mast mount: side bracket + 2x stainless U-bolts fitting 1.00-1.25 in OD mast

Local coordinate convention:
  Origin: Center of radiation shield plate stack (0, 0, 0) in X, Y, Z.
  Bracket extends toward -X to clamp onto vertical mast at X = -bracket_offset_x (default -135 mm).
"""

from __future__ import annotations

from build123d import (
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Cone,
    Cylinder,
    Location,
    Locations,
    Mode,
    Plane,
    extrude,
)

from cad.components.fasteners import build_ubolt_mast


def build_radiation_shield_davis_7714(
    mast_od: float = 31.75,
    mast_offset_x: float = -135.0,
    cutaway: bool = False,
) -> Compound:
    """Build the Davis 7714 multi-plate white passive solar radiation shield."""
    plate_od = 203.0
    chamber_id = 63.5
    n_plates = 7
    plate_pitch_z = 26.0
    z_start = -((n_plates - 1) * plate_pitch_z) / 2.0

    # 1. White UV-stabilized louvered plate stack
    with BuildPart() as plates_bp:
        # Solid top dome cap (blocks direct solar radiation and rain)
        top_z = z_start + n_plates * plate_pitch_z
        with Locations((0.0, 0.0, top_z - 8.0)):
            Cone(bottom_radius=plate_od / 2.0, top_radius=plate_od / 2.0 - 14.0, height=16.0)
        with Locations((0.0, 0.0, top_z + 2.0)):
            Cylinder(radius=plate_od / 2.0 - 14.0, height=5.0)

        # Louvered annular plates with angled outer rain-shedding rims
        for i in range(n_plates):
            pz = z_start + i * plate_pitch_z
            with Locations((0.0, 0.0, pz)):
                Cone(bottom_radius=plate_od / 2.0, top_radius=plate_od / 2.0 - 18.0, height=12.0)
                Cylinder(radius=plate_od / 2.0 - 16.0, height=5.0)
            # Keep bottom plate solid with small cable/vent port; middle plates open to inner chamber
            if i > 0:
                with Locations((0.0, 0.0, pz)):
                    Cylinder(radius=chamber_id / 2.0, height=20.0, mode=Mode.SUBTRACT)
            else:
                with Locations((0.0, 0.0, pz)):
                    Cylinder(radius=14.0, height=20.0, mode=Mode.SUBTRACT)

        if cutaway:
            # Optional front quarter-section cutaway for cross-sectional drawings & manual illustrations
            with Locations((0.0, -70.0, 0.0)):
                Box(240.0, 140.0, 260.0, mode=Mode.SUBTRACT)

    plates = plates_bp.part
    plates.label = "davis_7714_white_plates"

    # 2. Three vertical stainless tie-rods spacing the plate stack
    with BuildPart() as rods_bp:
        for angle_idx in range(3):
            import math
            ang = math.radians(angle_idx * 120.0 + 30.0)
            rx = 52.0 * math.cos(ang)
            ry = 52.0 * math.sin(ang)
            with Locations((rx, ry, 5.0)):
                Cylinder(radius=3.0, height=n_plates * plate_pitch_z + 10.0)
    rods = rods_bp.part
    rods.label = "davis_7714_tie_rods"

    # 3. White/stainless L-shaped mast mounting bracket extending from shield top/back to mast
    with BuildPart() as brk_bp:
        # Horizontal top support bar connecting shield center to mast clamp
        bar_len = abs(mast_offset_x) + 15.0
        with Locations((mast_offset_x / 2.0, 0.0, top_z + 10.0)):
            Box(bar_len, 34.0, 6.0)
        # Vertical mast clamp flange at X = mast_offset_x + mast_od/2 + 4
        flange_x = mast_offset_x + mast_od / 2.0 + 4.0
        with Locations((flange_x, 0.0, top_z - 35.0)):
            Box(6.0, 44.0, 96.0)
    bracket = brk_bp.part
    bracket.label = "davis_7714_mast_bracket"

    # 4. Two stainless U-bolts clamping bracket to vertical mast at X = mast_offset_x
    ub1 = build_ubolt_mast("davis_7714_ubolt_upper", mast_od=mast_od, rod_dia=6.0, leg_len=34.0)
    ub1 = ub1.rotate(Axis.Z, -90).moved(Location((mast_offset_x, 0.0, top_z - 10.0)))
    ub2 = build_ubolt_mast("davis_7714_ubolt_lower", mast_od=mast_od, rod_dia=6.0, leg_len=34.0)
    ub2 = ub2.rotate(Axis.Z, -90).moved(Location((mast_offset_x, 0.0, top_z - 60.0)))

    return Compound(
        label="davis_7714_radiation_shield",
        children=[plates, rods, bracket, ub1, ub2],
    )

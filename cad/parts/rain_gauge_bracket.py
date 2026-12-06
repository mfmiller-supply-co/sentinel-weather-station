"""Fabricated Part: 6061-T6 Aluminum Hydreon RG-15 Mast Standoff Arm.

Clamps onto the 1.25 in OD vertical mast at X = 0 via a single 316 SS U-bolt and
extends horizontally to X = -125 mm with a 19.0 mm wide strap end and 2x 6.5 mm
holes on 19.05 mm centers matching the Hydreon RG-15 mounting arm.

Local coordinate frame:
  Origin: Mast centerline (0, 0, 0); arm extends in -X; RG-15 mounts on top face (Z = 0).
"""

from __future__ import annotations

from build123d import (
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Locations,
    Mode,
    Plane,
    RectangleRounded,
    extrude,
)

from cad.specs import STATION, StationLayout


def build_rain_gauge_bracket(stn: StationLayout = STATION) -> Compound:
    """Build the 6061-T6 aluminum L-bracket standoff arm for the Hydreon RG-15."""
    arm_len = abs(stn.rain_x) + 18.0  # Extends from mast edge past -125 mm bolt center
    t = 4.76  # 3/16 in (4.76 mm) rigid 6061-T6 aluminum flat bar
    ubolt_leg_y = stn.mast_od / 2.0 + 3.5

    with BuildPart() as bp:
        # Horizontal 19.0 mm wide strap bar (fits RG-15 0.75 in slot directly!)
        with Locations((-arm_len / 2.0 - stn.mast_od / 2.0 + 18.0, 0.0, -t / 2.0)):
            Box(arm_len, 19.0, t)

        # Vertical mast clamping flange at X = -(mast_od/2 + t/2)
        flange_x = -(stn.mast_od / 2.0 + t / 2.0)
        with Locations((flange_x, 0.0, -18.0)):
            Box(t, 54.0, 44.0)

        # 2x 6.5 mm RG-15 mounting holes on 19.05 mm pitch centered at X = stn.rain_x (-125 mm)
        with BuildSketch(Plane.XY.offset(-t - 1.0)):
            with Locations((stn.rain_x - 19.05 / 2.0, 0.0), (stn.rain_x + 19.05 / 2.0, 0.0)):
                Circle(6.5 / 2.0)
        extrude(amount=t + 2.0, mode=Mode.SUBTRACT)

        # 2x 6.8 mm U-bolt clearance holes in mast flange (at Y = +/-ubolt_leg_y, Z = -20)
        with BuildSketch(Plane.YZ.offset(flange_x - t)):
            for sy in (-ubolt_leg_y, ubolt_leg_y):
                with Locations((sy, -20.0)):
                    Circle(6.8 / 2.0)
        extrude(amount=t * 2.0 + 2.0, mode=Mode.SUBTRACT)

    arm = bp.part
    arm.label = "fab_rg15_standoff_bracket_6061"
    return Compound(label="fab_rg15_standoff_bracket", children=[arm])

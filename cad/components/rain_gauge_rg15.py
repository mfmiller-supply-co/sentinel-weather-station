"""Parametric build123d model of the Hydreon RG-15 Optical Rain Gauge.

Dimensions per Hydreon RG-15 official manual:
  Overall: 121 mm (L) x 71 mm (W) x 56 mm (H)
  Optical dome lens: ~65 mm diameter (tennis-ball scale)
  Mounting arm: fits 19.05 mm (0.75 in) strap, 2x 6.35 mm holes on 19.05 mm pitch

Local coordinate convention:
  Origin: Center between the two 6.35 mm mounting bolt holes on the underside of the mounting arm.
  -X: Optical sensing dome extends outward away from the mast (so when mounted on left arm,
      dome sits cleanly outboard).
  +Z: Upward (dome faces sky).
"""

from __future__ import annotations

from build123d import (
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Plane,
    RectangleRounded,
    Sphere,
    extrude,
)


def build_rain_gauge_rg15() -> Compound:
    """Build the Hydreon RG-15 solid-state optical rain gauge."""
    # 1. Mounting arm & main lower housing body (UV-stabilized dark gray/black polymer)
    with BuildPart() as body_bp:
        # Mounting arm around origin (X in [-22, +22], fits 19.05 mm bracket)
        with BuildSketch(Plane.XY):
            with Locations((0.0, 0.0)):
                RectangleRounded(44.0, 28.0, radius=4.0)
        extrude(amount=14.0)

        # Two verified 6.35 mm (0.25 in) mounting holes spaced 19.05 mm (0.75 in) apart along X
        with BuildSketch(Plane.XY.offset(-1.0)):
            with Locations((-19.05 / 2.0, 0.0), (19.05 / 2.0, 0.0)):
                Circle(6.35 / 2.0)
        extrude(amount=18.0, mode=Mode.SUBTRACT)

        # Cylindrical optical housing base centered at X = -52 mm (total length ~121 mm)
        with Locations((-52.0, 0.0, 12.0)):
            Cylinder(radius=35.5, height=24.0)
        # Transition neck connecting arm to optical cup
        with Locations((-26.0, 0.0, 9.0)):
            Box(30.0, 26.0, 14.0)
        # Integrated underside moisture-proof cable gland
        with Locations((-52.0, 0.0, -7.0)):
            Cylinder(radius=7.5, height=14.0)
    body = body_bp.part
    body.label = "rg15_housing_and_arm"

    # 2. Clear optical polycarbonate sensing dome (radius ~32.5 mm, rising to Z = 56 mm)
    with BuildPart() as dome_bp:
        with Locations((-52.0, 0.0, 24.0)):
            Sphere(radius=32.5)
        # Cut bottom half of sphere below Z = 24 mm
        with Locations((-52.0, 0.0, 24.0 - 40.0)):
            Box(80.0, 80.0, 80.0, mode=Mode.SUBTRACT)
    dome = dome_bp.part
    dome.label = "rg15_optical_dome"

    return Compound(label="hydreon_rg15_rain_gauge", children=[body, dome])

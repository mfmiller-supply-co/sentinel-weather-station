"""Parametric build123d model of the Davis Instruments 6410 Wind Speed & Direction Assembly.

Verified envelope (Davis 6410 datasheet):
  Overall: 381 mm (L) x 457 mm (H); fits 1.25 to 1.90 in OD masts.
  Anemometer: 3-cup polycarbonate rotor (~165 mm swept diameter) on sealed stainless bearings.
  Wind Vane: Hand-balanced aerodynamic tail fin & counterweight arrow over 20 kOhm potentiometer.
  Arm: Black-anodized aluminum crossbar with stainless U-bolt mast clamp.

Local coordinate convention:
  Origin: Mast centerline at clamp vertical center (0, 0, 0).
  X: Horizontal crossbar axis (-X = anemometer cups, +X = wind vane).
  Z: Vertical mast axis (+Z upward).
"""

from __future__ import annotations

from math import cos, radians, sin

from build123d import (
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Cylinder,
    Location,
    Locations,
    Mode,
    Plane,
    Polygon,
    Sphere,
    extrude,
)

from cad.components.fasteners import build_ubolt_mast


def build_wind_davis_6410(mast_od: float = 31.75, vane_angle_deg: float = 25.0) -> Compound:
    """Build the Davis Instruments 6410 combined anemometer & wind vane assembly."""
    # 1. Black-anodized aluminum arm + mast mounting saddle & sensor cartridges
    with BuildPart() as arm_bp:
        # Central mast mounting base block
        with Locations((0.0, 0.0, 0.0)):
            Box(46.0, mast_od + 16.0, 52.0)
        # Cut central mast bore
        with Locations((0.0, 0.0, 0.0)):
            Cylinder(radius=mast_od / 2.0 + 0.3, height=60.0, mode=Mode.SUBTRACT)
        # Main horizontal crossbar arm (360 mm total span, centered slightly above clamp)
        with Locations((0.0, 0.0, 14.0)):
            Box(350.0, 18.0, 14.0)
        # Left vertical anemometer sensor cartridge (hanging below arm at X = -165 mm)
        with Locations((-165.0, 0.0, -18.0)):
            Cylinder(radius=17.0, height=56.0)
        # Right vertical wind vane potentiometer housing (rising above arm at X = +165 mm)
        with Locations((165.0, 0.0, 48.0)):
            Cylinder(radius=16.0, height=62.0)
    arm = arm_bp.part
    arm.label = "davis_6410_arm_and_housings"

    # 2. Anemometer 3-cup rotor assembly (centered at X = -165, Z = -58, swept dia ~165 mm)
    cup_r_arm = 62.0
    cup_rad = 20.5
    cup_z = -58.0
    with BuildPart() as cups_bp:
        # Central hub & shaft
        with Locations((-165.0, 0.0, cup_z + 10.0)):
            Cylinder(radius=10.0, height=24.0)
        for idx in range(3):
            ang = radians(idx * 120.0 + 15.0)
            cx = -165.0 + cup_r_arm * cos(ang)
            cy = cup_r_arm * sin(ang)
            # Radial stainless/ABS spoke arm
            mid_x = -165.0 + (cup_r_arm / 2.0) * cos(ang)
            mid_y = (cup_r_arm / 2.0) * sin(ang)
            with Locations(Location((mid_x, mid_y, cup_z), (0, 0, idx * 120.0 + 15.0))):
                Box(cup_r_arm, 4.0, 4.0)
            # Hemispherical wind cup oriented tangentially
            with Locations((cx, cy, cup_z)):
                Sphere(radius=cup_rad)
            # Hollow out cup mouth on tangential face
            open_x = cx - 12.0 * sin(ang)
            open_y = cy + 12.0 * cos(ang)
            with Locations((open_x, open_y, cup_z)):
                Sphere(radius=cup_rad - 2.5, mode=Mode.SUBTRACT)
    cups = cups_bp.part
    cups.label = "davis_6410_cup_rotor"

    # 3. Wind Vane arrow & tail fin (pivoting at X = +165, Z = +92 mm)
    vane_z = 92.0
    with BuildPart() as vane_bp:
        # Hub & spindle
        with Locations((0.0, 0.0, -8.0)):
            Cylinder(radius=9.0, height=22.0)
        # Horizontal shaft (210 mm long)
        with Locations((15.0, 0.0, 0.0)):
            Box(210.0, 5.0, 5.0)
        # Forward aerodynamic nose cone counterweight (-X_vane = pointer)
        with Locations((-95.0, 0.0, 0.0)):
            Cylinder(radius=7.5, height=26.0, rotation=(0, 90, 0))
        # Swept trapezoidal tail fin (+X_vane)
        with BuildSketch(Plane.XZ):
            Polygon(
                (45.0, -2.0),
                (120.0, -28.0),
                (128.0, 42.0),
                (55.0, 26.0),
            )
        extrude(amount=3.5, both=True)
    vane = vane_bp.part.rotate(Axis.Z, vane_angle_deg).moved(Location((165.0, 0.0, vane_z)))
    vane.label = "davis_6410_wind_vane"

    # 4. Stainless U-bolt securing 6410 to 1.25 in mast
    ubolt = build_ubolt_mast("davis_6410_ubolt", mast_od=mast_od, rod_dia=6.0, leg_len=36.0)

    return Compound(label="davis_6410_wind_assembly", children=[arm, cups, vane, ubolt])

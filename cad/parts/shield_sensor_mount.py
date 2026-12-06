"""Fabricated Part: Internal Sensor Mount inside Davis 7714 Radiation Shield.

Fits comfortably inside the Ø63.5 x 107.9 mm inner chamber of the Davis 7714 shield,
suspending the Adafruit SHT45 (PID 5665) and BMP390 (PID 4816) breakouts vertically
on M2.5 nylon standoffs for unobstructed 360-degree laminar airflow.

Material: 3D-printed UV-resistant White ASA/PETG (or 2.5 mm Delrin/ABS strip).
Local coordinate frame: Origin at center of Davis 7714 sensor chamber (0, 0, 0).
"""

from __future__ import annotations

from build123d import (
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


def build_shield_sensor_mount() -> Compound:
    """Build the vertical sensor carrier bracket mounted inside the Davis 7714 chamber."""
    with BuildPart() as bp:
        # Circular base collar resting on bottom plate of Davis 7714 chamber (Z = -48 mm)
        with BuildSketch(Plane.XY.offset(-48.0)):
            Circle(radius=24.0)
            Circle(radius=11.0, mode=Mode.SUBTRACT)  # Central cable entry & air draft hole
        extrude(amount=4.0)

        # Slim vertical spine (34 mm W x 76 mm H x 3.0 mm T) centered in chamber airflow (Y = -1.5..+1.5)
        with BuildSketch(Plane.XZ.offset(1.5)):
            with Locations((0.0, -6.0)):
                RectangleRounded(34.0, 76.0, radius=4.0)
        extrude(amount=-3.0)

        # Large ventilation cutout behind sensor ICs to maximize thermal equilibrium
        with BuildSketch(Plane.XZ.offset(3.0)):
            with Locations((0.0, 12.0), (0.0, -18.0)):
                RectangleRounded(16.0, 10.0, radius=3.0)
            # 2x M2.5 mounting holes for SHT45 (upper, Z = +18.35 mm, pitch 20.32 mm)
            with Locations((-10.16, 18.35), (10.16, 18.35)):
                Circle(2.6 / 2.0)
            # 2x M2.5 mounting holes for BMP390 (lower, Z = -11.65 mm, pitch 20.32 mm)
            with Locations((-10.16, -11.65), (10.16, -11.65)):
                Circle(2.6 / 2.0)
        extrude(amount=-6.0, mode=Mode.SUBTRACT)

    part = bp.part
    part.label = "fab_shield_sensor_mount"
    return Compound(label="fab_shield_sensor_mount", children=[part])

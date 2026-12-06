"""Parametric build123d models for Adafruit STEMMA QT / Qwiic I2C modules.

Covers:
  - Adafruit SHT45 Precision T/H Sensor (PID 5665): 25.5 x 17.7 x 4.8 mm
  - Adafruit BMP390 Precision Barometric Pressure (PID 4816): 25.4 x 17.8 x 4.6 mm
  - Adafruit LTC4311 I2C Active Terminator (PID 4756): 25.5 x 17.7 x 4.6 mm
  - Adafruit BME280 Baseline T/H/P (PID 2652): 25.2 x 18.0 x 4.6 mm

Local coordinate frame:
  Origin: Center of PCB on back face (Y = 0), component side +Y, long axis X, short axis Z.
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


def build_stemma_qt_breakout(
    label: str,
    length_x: float = 25.4,
    width_z: float = 17.8,
    pcb_t: float = 1.6,
    hole_pitch_x: float = 20.32,
    hole_z_offset: float = 6.35,
    ic_size: tuple[float, float, float] = (2.5, 1.0, 2.5),
) -> Compound:
    """Build a standard Adafruit STEMMA QT breakout PCB with dual JST-SH ports and IC."""
    with BuildPart() as pcb_bp:
        with BuildSketch(Plane.XZ):
            RectangleRounded(length_x, width_z, radius=2.5)
        extrude(amount=-pcb_t)
        # 2x M2.5 mounting holes on 20.32 mm (0.80 in) centers
        with BuildSketch(Plane.XZ.offset(0.2)):
            with Locations((-hole_pitch_x / 2.0, hole_z_offset), (hole_pitch_x / 2.0, hole_z_offset)):
                Circle(2.5 / 2.0)
        extrude(amount=-(pcb_t + 0.5), mode=Mode.SUBTRACT)
    pcb = pcb_bp.part
    pcb.label = f"{label}_pcb"

    # Dual 4-pin JST-SH STEMMA QT connectors (left & right edges) + MEMS sensor IC
    with BuildPart() as comp_bp:
        for sx in (-1.0, 1.0):
            with Locations((sx * (length_x / 2.0 - 2.2), pcb_t + 1.5, 0.0)):
                Box(4.3, 3.0, 6.0)
        with Locations((0.0, pcb_t + ic_size[1] / 2.0, 0.0)):
            Box(*ic_size)
    comps = comp_bp.part
    comps.label = f"{label}_components"

    return Compound(label=label, children=[pcb, comps])


def build_sht45() -> Compound:
    return build_stemma_qt_breakout(
        "adafruit_sht45_5665", length_x=25.5, width_z=17.7, ic_size=(1.8, 0.9, 1.8)
    )


def build_bmp390() -> Compound:
    return build_stemma_qt_breakout(
        "adafruit_bmp390_4816", length_x=25.4, width_z=17.8, ic_size=(2.2, 0.8, 2.2)
    )


def build_ltc4311() -> Compound:
    return build_stemma_qt_breakout(
        "adafruit_ltc4311_4756", length_x=25.5, width_z=17.7, ic_size=(3.0, 1.1, 2.8)
    )

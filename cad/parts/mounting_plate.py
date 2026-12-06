"""Fabricated Part: Matte Black ABS Internal Electronics Mounting Plate.

Stock: 1/8 in (3.175 mm) Matte Black ABS Sheet (McMaster-Carr 8586K161).
Dimensions: 84.0 mm (W) x 146.0 mm (L) x 3.175 mm (T), R11.0 mm corners.
Local coordinates match Pelican 1050 interior frame (back face at Y = 0, extrudes +Y).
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
    SlotOverall,
    extrude,
)

from cad.specs import ENCLOSURE, EnclosureLayout


def build_mounting_plate(cfg: EnclosureLayout = ENCLOSURE) -> Compound:
    """Build the custom fabricated black ABS internal mounting plate."""
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            RectangleRounded(cfg.abs_plate_w, cfg.abs_plate_l, radius=cfg.abs_plate_r)
        extrude(amount=-cfg.abs_plate_t)

        # 4x M5 clearance holes (5.3 mm) for rear standoffs on (+/-31, +/-61) mm
        with BuildSketch(Plane.XZ.offset(0.5)):
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with Locations((sx * cfg.rear_bolt_dx, sz * cfg.rear_bolt_dz)):
                        Circle(5.3 / 2.0)
            # 4x M3 clearance holes (3.2 mm) for Sentinel Carrier PCB standoffs
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with Locations(
                        (
                            cfg.carrier_cx + sx * cfg.carrier_hole_dx,
                            cfg.carrier_cz + sz * cfg.carrier_hole_dz,
                        )
                    ):
                        Circle(3.2 / 2.0)
            # 2x zip-tie strain-relief slots on left wiring channel (-X side)
            for sz in (-22.0, 28.0):
                with Locations((-30.0, sz)):
                    SlotOverall(width=12.0, height=3.5, rotation=90)
        extrude(amount=-(cfg.abs_plate_t + 1.0), mode=Mode.SUBTRACT)

    plate = bp.part
    plate.label = "fab_abs_mounting_plate"
    return Compound(label="fab_abs_mounting_plate", children=[plate])

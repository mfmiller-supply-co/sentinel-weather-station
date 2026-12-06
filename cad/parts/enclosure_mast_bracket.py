"""Fabricated Part: 6061-T6 Aluminum Enclosure Mast Saddle Plate & EPDM Isolation Pad.

Attaches the rear of the Pelican 1050 (4x M5 bolts on 62 x 122 mm pattern) rigidly
to the 1.25 in (31.75 mm) OD vertical aluminum J-pipe mast via 2x 316 SS U-bolts.

Local coordinate frame:
  Origin: Center of back face tangent to front of vertical mast (Y = 0), plate extrudes +Y.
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

from cad.specs import ENCLOSURE, STATION, EnclosureLayout, StationLayout


def build_enclosure_mast_bracket(
    enc: EnclosureLayout = ENCLOSURE,
    stn: StationLayout = STATION,
) -> Compound:
    """Build the laser-cut 6061-T6 aluminum mast saddle plate + 1.5 mm EPDM isolation pad."""
    plate_w = 100.0
    plate_h = 160.0
    plate_t = stn.mast_saddle_t
    ubolt_leg_x = stn.mast_od / 2.0 + 3.5  # Matches M6 U-bolt leg center (~19.375 mm)
    ubolt_z = 56.0  # Clears rear M5 bolts (Z=+/-61) and sits within Pelican footprint

    with BuildPart() as plate_bp:
        with BuildSketch(Plane.XZ):
            RectangleRounded(plate_w, plate_h, radius=8.0)
        extrude(amount=-plate_t)

        with BuildSketch(Plane.XZ.offset(0.5)):
            # 4x M5 Pelican mounting holes (+/-31, +/-61)
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with Locations((sx * enc.rear_bolt_dx, sz * enc.rear_bolt_dz)):
                        Circle(5.3 / 2.0)
            # 4x M6 U-bolt clearance holes (+/-ubolt_leg_x, +/-ubolt_z)
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with Locations((sx * ubolt_leg_x, sz * ubolt_z)):
                        Circle(6.8 / 2.0)
        extrude(amount=-(plate_t + 1.0), mode=Mode.SUBTRACT)
    plate = plate_bp.part
    plate.label = "fab_enclosure_mast_saddle_6061"

    # Matching 1.5 mm black EPDM vibration/sealing pad between aluminum saddle and Pelican rear wall
    with BuildPart() as pad_bp:
        with BuildSketch(Plane.XZ.offset(-plate_t)):
            RectangleRounded(plate_w - 6.0, plate_h - 6.0, radius=6.0)
        extrude(amount=-stn.epdm_pad_t)
        with BuildSketch(Plane.XZ.offset(-(plate_t - 0.5))):
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with Locations((sx * enc.rear_bolt_dx, sz * enc.rear_bolt_dz)):
                        Circle(5.5 / 2.0)
        extrude(amount=-(stn.epdm_pad_t + 1.0), mode=Mode.SUBTRACT)
    pad = pad_bp.part
    pad.label = "fab_enclosure_epdm_pad"

    return Compound(label="fab_enclosure_mast_bracket", children=[plate, pad])

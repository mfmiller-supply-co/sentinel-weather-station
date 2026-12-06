"""Parametric build123d standard stainless fasteners, standoffs, washers, and U-bolts."""

from __future__ import annotations

from build123d import (
    Axis,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Cylinder,
    Line,
    Location,
    Locations,
    Mode,
    Plane,
    RegularPolygon,
    ThreePointArc,
    extrude,
    sweep,
)


def build_hex_standoff(
    label: str,
    across_flats: float,
    height: float,
    bore_dia: float,
) -> Compound:
    """Hex standoff oriented along +Y (from Y=0 to Y=height)."""
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            RegularPolygon(radius=across_flats / 2.0 / 0.8660254, side_count=6)
            Circle(radius=bore_dia / 2.0, mode=Mode.SUBTRACT)
        extrude(amount=-height)
    p = bp.part
    p.label = label
    return Compound(label=label, children=[p])


def build_sealing_washer(label: str, od: float = 12.0, id_: float = 5.3, thickness: float = 2.0) -> Compound:
    """Bonded 316 SS + EPDM sealing washer oriented along +Y."""
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            Circle(radius=od / 2.0)
            Circle(radius=id_ / 2.0, mode=Mode.SUBTRACT)
        extrude(amount=-thickness)
    p = bp.part
    p.label = label
    return Compound(label=label, children=[p])


def build_bolt_y(
    label: str,
    shank_dia: float,
    shank_len: float,
    head_dia: float,
    head_h: float,
) -> Compound:
    """Machine bolt with head on -Y side and shank extending along +Y."""
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ.offset(head_h)):
            Circle(radius=head_dia / 2.0)
        extrude(amount=-head_h)
        with BuildSketch(Plane.XZ):
            Circle(radius=shank_dia / 2.0)
        extrude(amount=-shank_len)
    p = bp.part
    p.label = label
    return Compound(label=label, children=[p])


def build_ubolt_mast(
    label: str,
    mast_od: float = 31.75,
    rod_dia: float = 6.0,
    leg_len: float = 42.0,
) -> Compound:
    """316 SS U-bolt wrapping around a vertical mast centered at (0, 0, 0), legs extending +Y."""
    bend_r = mast_od / 2.0 + rod_dia / 2.0 + 0.5
    with BuildPart() as bp:
        with BuildLine(Plane.XY) as path:
            Line((-bend_r, leg_len), (-bend_r, 0.0))
            ThreePointArc((-bend_r, 0.0), (0.0, -bend_r), (bend_r, 0.0))
            Line((bend_r, 0.0), (bend_r, leg_len))
        with BuildSketch(Plane.XZ.offset(-leg_len)):
            with Locations((-bend_r, 0.0)):
                Circle(radius=rod_dia / 2.0)
        sweep(path=path.wire())
    rod = bp.part
    rod.label = f"{label}_rod"

    # Pair of M6 stainless locknuts + washers at Y = mast_od/2 + 8 mm
    nut_y = mast_od / 2.0 + 8.0
    with BuildPart() as nuts_bp:
        for sx in (-1.0, 1.0):
            with BuildSketch(Plane.XZ.offset(-nut_y)):
                with Locations((sx * bend_r, 0.0)):
                    Circle(radius=6.0)
                    Circle(radius=rod_dia / 2.0, mode=Mode.SUBTRACT)
            extrude(amount=-1.6)
            with BuildSketch(Plane.XZ.offset(-(nut_y + 1.6))):
                with Locations((sx * bend_r, 0.0)):
                    RegularPolygon(radius=10.0 / 2.0 / 0.8660254, side_count=6)
                    Circle(radius=rod_dia / 2.0, mode=Mode.SUBTRACT)
            extrude(amount=-6.0)
    nuts = nuts_bp.part
    nuts.label = f"{label}_nuts"
    return Compound(label=label, children=[rod, nuts])

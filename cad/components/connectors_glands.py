"""Parametric build123d models for cable glands and weatherproof sensor connectors.

Covers:
  - LAPP SKINTOP ST-M 16x1.5 Black (MPN 53111210) + M16 Hex Locknut (53119110)
  - Weipu SP1312/S4 4-Pin IP68 Panel Receptacle + Rear Nut + SP1310/P4 Cable Plug

Local coordinate frame (oriented for bottom enclosure wall installation):
  Origin: Exterior polycarbonate wall seating face (Z = 0).
  +Z: Extends INSIDE the enclosure (threaded barrel + internal retaining locknut).
  -Z: Extends OUTSIDE the enclosure (gland dome nut or mated cable plug).
"""

from __future__ import annotations

from build123d import (
    Align,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Plane,
    RegularPolygon,
    extrude,
)


def build_skintop_m16(wall_t: float = 2.8) -> Compound:
    """LAPP SKINTOP ST-M M16x1.5 black polyamide gland + internal hex locknut."""
    # Exterior flange, O-ring, body, and dome compression nut (-Z) + threaded barrel (+Z)
    with BuildPart() as body_bp:
        # Threaded M16 barrel entering enclosure (8.0 mm length)
        with Locations((0, 0, 4.0)):
            Cylinder(radius=8.0, height=8.0)
        # Exterior EPDM sealing O-ring seated against PC exterior face
        with Locations((0, 0, -0.75)):
            Cylinder(radius=10.5, height=1.5)
        # Main hex wrench flats (SW 19 mm)
        with BuildSketch(Plane.XY.offset(-1.5)):
            RegularPolygon(radius=19.0 / 2.0 / 0.8660254, side_count=6)
        extrude(amount=-7.0)
        # Dome sealing nut (total exterior protrusion ~26 mm -> 34 mm overall)
        with Locations((0, 0, -17.0)):
            Cylinder(radius=9.5, height=17.0)
        # Central cable bore (8 mm nominal for Cat6)
        with Locations((0, 0, -9.0)):
            Cylinder(radius=4.0, height=38.0, mode=Mode.SUBTRACT)
    body = body_bp.part
    body.label = "lapp_skintop_m16_body"

    # Internal M16x1.5 hexagonal retaining locknut seated directly on bare inner PC wall (Z = wall_t)
    with BuildPart() as nut_bp:
        with BuildSketch(Plane.XY.offset(wall_t)):
            RegularPolygon(radius=19.0 / 2.0 / 0.8660254, side_count=6)
            Circle(radius=8.0, mode=Mode.SUBTRACT)
        extrude(amount=5.0)
    nut = nut_bp.part
    nut.label = "lapp_skintop_m16_locknut"

    return Compound(label="lapp_skintop_m16_gland", children=[body, nut])


def build_weipu_sp13(
    label: str = "weipu_sp13",
    wall_t: float = 2.8,
    include_mated_plug: bool = True,
    plug_unmate_offset_z: float = 0.0,
) -> Compound:
    """Weipu SP1312/S4 panel receptacle + rear nut + optional mated SP1310/P4 plug."""
    # Panel receptacle (flange OD 19.5 mm outside, M13x1.0 threaded barrel inside)
    with BuildPart() as recep_bp:
        # Exterior flange & threaded mating collar (-Z, ~11 mm outside)
        with Locations((0, 0, -1.5)):
            Cylinder(radius=19.5 / 2.0, height=3.0)
        with Locations((0, 0, -7.5)):
            Cylinder(radius=14.8 / 2.0, height=9.0)
        # Interior M13 barrel + solder-cup tail (+Z, ~12 mm inside)
        with Locations((0, 0, 6.0)):
            Cylinder(radius=13.0 / 2.0, height=12.0)
    recep = recep_bp.part
    recep.label = f"{label}_receptacle"

    # Rear M13 retaining nut clamped on bare inner PC wall (Z = wall_t)
    with BuildPart() as nut_bp:
        with BuildSketch(Plane.XY.offset(wall_t)):
            RegularPolygon(radius=16.0 / 2.0 / 0.8660254, side_count=6)
            Circle(radius=13.0 / 2.0, mode=Mode.SUBTRACT)
        extrude(amount=4.0)
    nut = nut_bp.part
    nut.label = f"{label}_locknut"

    children = [recep, nut]

    if include_mated_plug:
        # SP1310/P4 cable plug (OD 15 mm, length ~44 mm below receptacle face)
        z_top = -9.0 - plug_unmate_offset_z
        with BuildPart() as plug_bp:
            # Blue/black knurled coupling ring
            with Locations((0, 0, z_top - 6.0)):
                Cylinder(radius=17.5 / 2.0, height=12.0)
            # Main plug barrel
            with Locations((0, 0, z_top - 23.0)):
                Cylinder(radius=15.0 / 2.0, height=22.0)
            # Rear cable strain-relief nut
            with Locations((0, 0, z_top - 39.0)):
                Cylinder(radius=13.5 / 2.0, height=10.0)
        plug = plug_bp.part
        plug.label = f"{label}_mated_plug"
        children.append(plug)

    return Compound(label=label, children=children)

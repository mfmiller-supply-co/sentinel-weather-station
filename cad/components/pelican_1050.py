"""Parametric build123d model of the Pelican 1050 Micro Case (1050-025-100).

Modeled in enclosure-local coordinates:
  Origin: center of interior base cavity on the inner polycarbonate floor (Y = 0).
  X: left (-, hinge side) to right (+, latch & factory purge valve side)
  Y: back polycarbonate inner floor (0) toward front transparent lid (+Y)
  Z: bottom short wall (-80.15) to top short wall (+80.15)

Supports:
  - Unmodified vs machined (bottom cable penetrations + rear M5 mounting holes)
  - Separate identities for: base shell, transparent lid (configurable opening angle),
    removable black TPE rubber liner (with factory perimeter lid seal preserved),
    hinge knuckles & stainless pins, Xylex latch, and factory ePTFE purge valve.
"""

from __future__ import annotations

from build123d import (
    Align,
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
    RectangleRounded,
    extrude,
)

from cad.specs import ENCLOSURE, EnclosureLayout


def build_pelican_1050(
    cfg: EnclosureLayout = ENCLOSURE,
    lid_open_deg: float = 0.0,
    machined: bool = True,
    explode_lid_y: float = 0.0,
    explode_liner_y: float = 0.0,
) -> Compound:
    """Build the Pelican 1050 Micro Case sub-assembly."""
    # Exterior base depth vs lid depth
    base_ext_d = cfg.wall_t + cfg.int_d_base  # ~52.1 mm
    lid_ext_d = cfg.ext_d - base_ext_d        # ~27.1 mm
    outer_w = cfg.ext_w - 18.0                # Main body width excluding latch/hinge ears (~110.5 mm)
    outer_l = cfg.ext_l - 22.0                # Main body length excluding carabiner/bumper ribs (~180.9 mm)
    # Use verified interior cavity + walls so internal clearances match datasheet exactly
    body_w = cfg.int_w + 2 * (cfg.wall_t + cfg.liner_t)  # 104.1 mm nominal wall outer
    body_l = cfg.int_l + 2 * (cfg.wall_t + cfg.liner_t)  # 170.9 mm nominal wall outer

    # 1. Polycarbonate Base Shell (Clear PC)
    with BuildPart() as base_bp:
        # Outer body shifted so inner floor sits at Y = 0
        with BuildSketch(Plane.XZ.offset(cfg.wall_t)):
            RectangleRounded(body_w, body_l, radius=14.0)
        extrude(amount=-base_ext_d)

        # Exterior protective perimeter bumper ribs (characteristic Pelican 1050 aesthetic)
        for z_rib in (-body_l / 2 + 18.0, 0.0, body_l / 2 - 18.0):
            with BuildSketch(Plane.XZ.offset(cfg.wall_t + 1.5)):
                with Locations((0, z_rib)):
                    RectangleRounded(body_w + 4.0, 9.0, radius=3.0)
            extrude(amount=-(base_ext_d - 4.0))

        # Top rim flange around parting line
        with BuildSketch(Plane.XZ.offset(-(cfg.int_d_base - 6.0))):
            RectangleRounded(body_w + 6.0, body_l + 6.0, radius=15.0)
        extrude(amount=-6.0)

        # Hollow out interior cavity (Y = 0 to Y = int_d_base)
        with BuildSketch(Plane.XZ.offset(0.0)):
            RectangleRounded(
                cfg.int_w + 2 * cfg.liner_t,
                cfg.int_l + 2 * cfg.liner_t,
                radius=11.0,
            )
        extrude(amount=-(cfg.int_d_base + 1.0), mode=Mode.SUBTRACT)

        # Apply machined penetrations (Option A + Z-staggered bottom entries)
        if machined:
            # Bottom short wall penetrations (along Z axis through bottom wall)
            bottom_holes = [
                (cfg.port_eth_m16[0], cfg.port_eth_m16[1], 16.3 / 2.0),
                (cfg.port_wind_sp13[0], cfg.port_wind_sp13[1], 13.2 / 2.0),
                (cfg.port_rain_sp13[0], cfg.port_rain_sp13[1], 13.2 / 2.0),
                (cfg.port_shield_sp13[0], cfg.port_shield_sp13[1], 13.2 / 2.0),
            ]
            for px, py, rad in bottom_holes:
                with BuildSketch(Plane.XY.offset(-body_l / 2.0 - 5.0)):
                    with Locations((px, py)):
                        Circle(rad)
                extrude(amount=25.0, mode=Mode.SUBTRACT)

            # Rear wall 4x M5 mounting holes (through rear PC wall Y = -wall_t..0)
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with BuildSketch(Plane.XZ.offset(cfg.wall_t + 4.0)):
                        with Locations((sx * cfg.rear_bolt_dx, sz * cfg.rear_bolt_dz)):
                            Circle(5.3 / 2.0)
                    extrude(amount=-10.0, mode=Mode.SUBTRACT)

    base_part = base_bp.part
    base_part.label = "pelican_1050_base_pc"

    # 2. Removable Black TPE Rubber Liner (floor + side walls + integrated top perimeter O-ring seal)
    with BuildPart() as liner_bp:
        with BuildSketch(Plane.XZ.offset(0.0)):
            RectangleRounded(
                cfg.int_w + 2 * cfg.liner_t - 0.2,
                cfg.int_l + 2 * cfg.liner_t - 0.2,
                radius=10.8,
            )
        extrude(amount=-cfg.int_d_base)

        # Integrated raised O-ring sealing lip around entire top perimeter (PRESERVED 100%)
        with BuildSketch(Plane.XZ.offset(-(cfg.int_d_base - 1.0))):
            RectangleRounded(body_w + 3.0, body_l + 3.0, radius=13.5)
        extrude(amount=-3.0)

        # Hollow inner cavity of liner
        with BuildSketch(Plane.XZ.offset(-cfg.liner_t)):
            RectangleRounded(cfg.int_w, cfg.int_l, radius=9.5)
        extrude(amount=-(cfg.int_d_base + 5.0), mode=Mode.SUBTRACT)

        if machined:
            # Circular reliefs in bottom liner wall so gland/connector locknuts seat on bare PC
            liner_reliefs = [
                (cfg.port_eth_m16[0], cfg.port_eth_m16[1], 24.0 / 2.0),
                (cfg.port_wind_sp13[0], cfg.port_wind_sp13[1], 20.0 / 2.0),
                (cfg.port_rain_sp13[0], cfg.port_rain_sp13[1], 20.0 / 2.0),
                (cfg.port_shield_sp13[0], cfg.port_shield_sp13[1], 20.0 / 2.0),
            ]
            for px, py, rad in liner_reliefs:
                with BuildSketch(Plane.XY.offset(-cfg.int_l / 2.0 - cfg.liner_t - 2.0)):
                    with Locations((px, py)):
                        Circle(rad)
                extrude(amount=10.0, mode=Mode.SUBTRACT)

            # Circular reliefs in floor liner for M5 internal standoffs (14 mm dia relief)
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with BuildSketch(Plane.XZ.offset(1.0)):
                        with Locations((sx * cfg.rear_bolt_dx, sz * cfg.rear_bolt_dz)):
                            Circle(14.0 / 2.0)
                    extrude(amount=-(cfg.liner_t + 3.0), mode=Mode.SUBTRACT)

    liner_part = liner_bp.part.moved(Location((0, explode_liner_y, 0)))
    liner_part.label = "pelican_1050_tpe_liner"

    # 3. Hinge Assembly (Left long edge, X = -(body_w/2 + 4.5))
    hinge_x = -(body_w / 2.0 + 4.5)
    hinge_y = cfg.int_d_base
    with BuildPart() as hinge_bp:
        for hz in (-52.0, 52.0):
            with Locations((hinge_x, hinge_y, hz)):
                Cylinder(radius=4.5, height=26.0)
                Cylinder(radius=1.6, height=30.0)
    hinge_part = hinge_bp.part
    hinge_part.label = "pelican_1050_hinge_pins"

    # 4. Factory Integrated ePTFE Purge Valve & Xylex Latch (Right long edge, X = +(body_w/2 + 3))
    latch_x = body_w / 2.0 + 4.0
    with BuildPart() as latch_bp:
        # Xylex latch body spanning parting line
        with Locations((latch_x + 3.0, cfg.int_d_base - 4.0, 0.0)):
            Box(10.0, 26.0, 48.0)
        # Factory oleophobic ePTFE purge valve directly below latch on base right wall
        with Locations((body_w / 2.0 + 1.5, cfg.int_d_base - 20.0, 0.0)):
            Cylinder(radius=6.5, height=4.0, rotation=(0, 90, 0))
    latch_part = latch_bp.part
    latch_part.label = "pelican_1050_latch_and_purge_valve"

    # 5. Transparent Polycarbonate Lid (rotates around hinge axis at X=hinge_x, Y=hinge_y)
    with BuildPart() as lid_bp:
        with BuildSketch(Plane.XZ.offset(-(cfg.int_d_base + 1.5))):
            RectangleRounded(body_w + 5.0, body_l + 5.0, radius=14.5)
        extrude(amount=-(lid_ext_d - 1.5))
        # Hollow lid interior
        with BuildSketch(Plane.XZ.offset(-(cfg.int_d_base + 0.5))):
            RectangleRounded(cfg.int_w + 2.0, cfg.int_l + 2.0, radius=10.0)
        extrude(amount=-cfg.int_d_lid, mode=Mode.SUBTRACT)
        # Subtle exterior top ribs on lid
        for z_rib in (-body_l / 2 + 20.0, body_l / 2 - 20.0):
            with Locations((0, cfg.int_d_base + lid_ext_d - 0.5, z_rib)):
                Box(body_w - 10.0, 2.0, 8.0)

    lid_part = lid_bp.part
    if lid_open_deg != 0.0:
        # Right-hand rule around +Z: +angle swings the right (+X) latch edge OUTWARD (+Y) and open to -X
        lid_part = lid_part.rotate(
            Axis((hinge_x, hinge_y, 0.0), (0.0, 0.0, 1.0)),
            +lid_open_deg,
        )
    if explode_lid_y != 0.0:
        lid_part = lid_part.moved(Location((0, explode_lid_y, 0)))
    lid_part.label = "pelican_1050_clear_lid"

    return Compound(
        label="pelican_1050_case",
        children=[base_part, liner_part, hinge_part, latch_part, lid_part],
    )

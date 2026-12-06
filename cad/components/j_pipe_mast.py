"""Parametric build123d model of the White Powder-Coated Aluminum J-Pipe Wall Mast.

Built directly in Master Station World Coordinates:
  Origin (0, 0, 0): Center of wall-mount base plate mating surface against exterior wall.
  Y = 0: Wall exterior plane; +Y extends outdoors.
  Vertical mast centerline: X = 0, Y = cfg.mast_standoff_y (320.0 mm), Z = 70..985 mm.
  Tube OD: 31.75 mm (1.25 in), 2.0 mm wall aluminum, white powder-coated finish.
"""

from __future__ import annotations

from build123d import (
    Axis,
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
    RegularPolygon,
    extrude,
    revolve,
)

from cad.specs import STATION, StationLayout


def build_j_pipe_mast(cfg: StationLayout = STATION) -> Compound:
    """Build the white aluminum J-pipe mast, wall base plate, pivot bracket, and wall lag bolts."""
    r_out = cfg.mast_od / 2.0
    r_in = r_out - cfg.mast_wall
    y_arm_end = cfg.mast_standoff_y - cfg.mast_bend_r

    # 1. Wall-mount base plate (120 W x 178 H x 5 T mm, Y = 0..5) + pivot clevis ears
    with BuildPart() as base_bp:
        with BuildSketch(Plane.XZ):
            RectangleRounded(120.0, 178.0, radius=8.0)
        extrude(amount=-5.0)
        # 4x 9 mm clearance holes for 5/16 in stainless lag screws at (+/-44, +/-70)
        with BuildSketch(Plane.XZ.offset(1.0)):
            for sx in (-44.0, 44.0):
                for sz in (-70.0, 70.0):
                    with Locations((sx, sz)):
                        Circle(4.5)
        extrude(amount=-8.0, mode=Mode.SUBTRACT)

        # Dual vertical pivot clevis ears extending +Y from base plate (Y = 5..62 mm)
        for sx in (-(r_out + 4.5), r_out + 4.5):
            with Locations((sx, 34.0, 0.0)):
                Box(5.0, 58.0, 74.0)
        # Pivot lock bolt & angle-locking pin spanning clevis ears
        with Locations((0.0, 42.0, 0.0)):
            Cylinder(radius=4.5, height=cfg.mast_od + 26.0, rotation=(0, 90, 0))
        with Locations((0.0, 22.0, -20.0)):
            Cylinder(radius=4.0, height=cfg.mast_od + 24.0, rotation=(0, 90, 0))
    base = base_bp.part
    base.label = "jpipe_wall_base_plate"

    # 2. Analytic Hollow Aluminum J-Pipe Tube (31.75 mm OD, 2.0 mm wall):
    #    Horizontal standoff (Y=28..y_arm_end, Z=0) + 90-deg bend (R=70) + Vertical mast (Y=320, Z=70..985)
    with BuildPart() as tube_bp:
        # Horizontal standoff arm along +Y
        with BuildSketch(Plane.XZ.offset(-28.0)):
            Circle(radius=r_out)
            Circle(radius=r_in, mode=Mode.SUBTRACT)
        extrude(amount=-(y_arm_end - 28.0))

        # 90-degree elbow revolved around +X axis through (0, y_arm_end, mast_bend_r):
        # rotates (0, y_arm_end, 0) seamlessly forward+up to (0, mast_standoff_y, mast_bend_r)
        with BuildSketch(Plane.XZ.offset(-y_arm_end)):
            Circle(radius=r_out)
            Circle(radius=r_in, mode=Mode.SUBTRACT)
        revolve(
            axis=Axis((0.0, y_arm_end, cfg.mast_bend_r), (1.0, 0.0, 0.0)),
            revolution_arc=90.0,
        )

        # Vertical mast along +Z at X=0, Y=mast_standoff_y
        with BuildSketch(Plane.XY.offset(cfg.mast_bend_r)):
            with Locations((0.0, cfg.mast_standoff_y)):
                Circle(radius=r_out)
                Circle(radius=r_in, mode=Mode.SUBTRACT)
        extrude(amount=cfg.mast_top_z - cfg.mast_bend_r)
    tube = tube_bp.part
    tube.label = "jpipe_aluminum_tube_white"

    # 3. Black UV weather cap plugged into top of mast (Z = mast_top_z)
    with BuildPart() as cap_bp:
        with Locations((0.0, cfg.mast_standoff_y, cfg.mast_top_z + 2.0)):
            Cylinder(radius=r_out + 0.8, height=5.0)
    cap = cap_bp.part
    cap.label = "jpipe_top_weather_cap"

    # 4. 4x 316 SS Wall Lag Screws (5/16" hex heads + EPDM washers protruding on +Y, shanks into wall -Y)
    with BuildPart() as lags_bp:
        for sx in (-44.0, 44.0):
            for sz in (-70.0, 70.0):
                # EPDM/SS sealing washer at Y = 5..7.5
                with BuildSketch(Plane.XZ.offset(-5.0)):
                    with Locations((sx, sz)):
                        Circle(radius=9.5)
                extrude(amount=-2.5)
                # Hex lag head at Y = 7.5..13.5
                with BuildSketch(Plane.XZ.offset(-7.5)):
                    with Locations((sx, sz)):
                        RegularPolygon(radius=12.7 / 2.0 / 0.8660254, side_count=6)
                extrude(amount=-6.0)
                # Lag shank penetrating into structural wall framing (Y = -65..+5)
                with BuildSketch(Plane.XZ.offset(65.0)):
                    with Locations((sx, sz)):
                        Circle(radius=4.0)
                extrude(amount=-70.0)
    lags = lags_bp.part
    lags.label = "wall_lag_bolts_316ss"

    return Compound(label="j_pipe_mounting_mast", children=[base, tube, cap, lags])

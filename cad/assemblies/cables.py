"""Parametric 3D outdoor cable routing with enforced minimum bend radii & drip loops.

Cables modeled (Master Station World Coordinates):
  1. Outdoor Shielded Cat6 PoE (OD 7.5 mm, R_min >= 55 mm):
     - Building wall entry -> lower mast -> Ubiquiti ETH-SP-G2 IN port
     - Ubiquiti ETH-SP-G2 OUT port -> gravity drip loop -> Pelican 1050 M16 Ethernet gland
  2. Wind Sensor 4C Cable (OD 5.0 mm, R_min >= 45 mm):
     - Davis 6410 bottom -> mast run -> drip loop -> Pelican Weipu SP13 Port 2 (Wind)
  3. Rain Gauge 22/4 Outdoor TPE Cable (OD 5.6 mm, R_min >= 45 mm):
     - Hydreon RG-15 bottom gland -> smooth sweep -> drip loop -> Pelican Weipu SP13 Port 3 (Rain)
  4. Radiation Shield I2C 22/4 Outdoor TPE Cable (OD 5.6 mm, R_min >= 45 mm):
     - Davis 7714 bottom chamber -> drip loop -> Pelican Weipu SP13 Port 4 (Shield)
  5. Surge Protector Ground Bonding Wire (14 AWG Green/Copper insulated, OD 3.5 mm):
     - ETH-SP-G2 M5 ground lug -> mast/earth bond
"""

from __future__ import annotations

from build123d import (
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Plane,
    Spline,
    sweep,
)

from cad.specs import ENCLOSURE, STATION, EnclosureLayout, StationLayout


def _sweep_cable(label: str, pts: list[tuple[float, float, float]], od_mm: float):
    """Sweep a circular cable profile smoothly along a 3D C2 spline."""
    with BuildPart() as bp:
        with BuildLine() as path:
            Spline(*pts)
        tangent = path.wire().tangent_at(0)
        start_plane = Plane(origin=pts[0], z_dir=tangent)
        with BuildSketch(start_plane):
            Circle(radius=od_mm / 2.0)
        sweep(path=path.wire())
    part = bp.part
    part.label = label
    return part


def get_cable_waypoints(
    enc: EnclosureLayout = ENCLOSURE,
    stn: StationLayout = STATION,
) -> dict[str, dict]:
    """Return all cable spline waypoints and nominal ODs for both CAD and bend-radius tests."""
    y_floor = stn.enclosure_floor_int_y
    z_bot_ext = stn.enclosure_z - (enc.int_l / 2.0 + enc.liner_t + enc.wall_t)

    # Bottom port cable exit tips (world coords)
    eth_exit = (enc.port_eth_m16[0], y_floor + enc.port_eth_m16[1], z_bot_ext - 26.0)
    wind_exit = (enc.port_wind_sp13[0], y_floor + enc.port_wind_sp13[1], z_bot_ext - 50.0)
    rain_exit = (enc.port_rain_sp13[0], y_floor + enc.port_rain_sp13[1], z_bot_ext - 50.0)
    shield_exit = (enc.port_shield_sp13[0], y_floor + enc.port_shield_sp13[1], z_bot_ext - 50.0)

    y_mast = stn.mast_standoff_y
    surge_y = y_mast + stn.mast_od / 2.0 + 16.0
    surge_z_bot = stn.surge_z - 45.0

    return {
        "cat6_wall_to_surge": {
            "od_mm": 7.5,
            "min_bend_radius_mm": 55.0,
            "points": [
                (-12.0, 4.0, -35.0),
                (-12.0, 140.0, -35.0),
                (-12.0, 265.0, 5.0),
                (-12.0, surge_y, 65.0),
                (-12.0, surge_y, surge_z_bot),
            ],
        },
        "cat6_surge_to_pelican": {
            "od_mm": 7.5,
            "min_bend_radius_mm": 55.0,
            "points": [
                (12.0, surge_y, surge_z_bot),
                (38.0, surge_y + 16.0, surge_z_bot - 52.0),
                (92.0, surge_y + 28.0, surge_z_bot - 36.0),
                (118.0, surge_y + 32.0, surge_z_bot + 70.0),
                (92.0, eth_exit[1] + 16.0, z_bot_ext - 125.0),
                eth_exit,
            ],
        },
        "sensor_wind_cable": {
            "od_mm": 5.0,
            "min_bend_radius_mm": 45.0,
            "points": [
                (-22.0, y_mast - 18.0, stn.wind_z - 15.0),
                (-20.0, y_mast - 20.0, 740.0),
                (-20.0, y_mast - 20.0, 510.0),
                (-18.0, y_mast - 12.0, z_bot_ext - 105.0),
                (-4.0, wind_exit[1] - 6.0, z_bot_ext - 120.0),
                wind_exit,
            ],
        },
        "sensor_rain_cable": {
            "od_mm": 5.6,
            "min_bend_radius_mm": 45.0,
            "points": [
                (stn.rain_x - 52.0, y_mast, stn.rain_z - 12.0),
                (stn.rain_x - 45.0, y_mast, stn.rain_z - 95.0),
                (-118.0, y_mast - 6.0, 520.0),
                (-68.0, rain_exit[1] - 10.0, z_bot_ext - 125.0),
                (-28.0, rain_exit[1] - 4.0, z_bot_ext - 118.0),
                rain_exit,
            ],
        },
        "sensor_shield_i2c_cable": {
            "od_mm": 5.6,
            "min_bend_radius_mm": 45.0,
            "points": [
                (stn.shield_x, y_mast, stn.shield_z - 105.0),
                (stn.shield_x - 25.0, y_mast + 12.0, stn.shield_z - 165.0),
                (42.0, y_mast + 28.0, stn.shield_z - 150.0),
                (-40.0, shield_exit[1] + 6.0, z_bot_ext - 125.0),
                shield_exit,
            ],
        },
        "ground_bond_wire": {
            "od_mm": 3.5,
            "min_bend_radius_mm": 25.0,
            "points": [
                (34.0, y_mast + stn.mast_od / 2.0 + 10.0, stn.surge_z - 22.0),
                (52.0, y_mast + 10.0, stn.surge_z - 80.0),
                (26.0, y_mast - 15.0, 50.0),
                (18.0, 125.0, -25.0),
                (18.0, 4.0, -55.0),
            ],
        },
    }


def build_station_cables(
    enc: EnclosureLayout = ENCLOSURE,
    stn: StationLayout = STATION,
) -> Compound:
    """Build all swept outdoor cables for the assembled station."""
    routes = get_cable_waypoints(enc, stn)
    parts = [
        _sweep_cable(name, spec["points"], spec["od_mm"])
        for name, spec in routes.items()
    ]
    return Compound(label="outdoor_cabling_harness", children=parts)

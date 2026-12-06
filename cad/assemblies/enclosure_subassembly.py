"""Complete Pelican 1050 Electronics Hub Sub-Assembly (Enclosure-Local Frame).

Assembles:
  - Pelican 1050 case (machined clear PC base, removable black TPE liner w/ factory seal,
    transparent lid, hinge pins, Xylex latch, factory ePTFE purge valve)
  - 4x M5 316 SS rear bolts + 4x EPDM bonded sealing washers + 4x M5x10 mm SS standoffs
  - Fabricated Matte Black ABS internal mounting plate (84 x 146 x 3.175 mm)
  - 4x M3x8 mm SS standoffs + Fabricated Sentinel Carrier PCB (54 x 112 x 1.6 mm)
  - Olimex ESP32-POE-ISO-IND Rev. O (verified 28.00 x 98.15 mm) + 3x M2 support standoffs
  - Adafruit LTC4311 I2C Active Terminator mounted on left side of Carrier PCB
  - 1x LAPP SKINTOP ST-M M16 Ethernet gland + locknut + 3x Weipu SP1312/S4 & SP1310/P4 connectors
"""

from __future__ import annotations

from build123d import Compound, Location

from cad.components.connectors_glands import build_skintop_m16, build_weipu_sp13
from cad.components.esp32_poe_iso import MOUNTING_HOLES_LOCAL, build_esp32_poe_iso
from cad.components.fasteners import (
    build_bolt_y,
    build_hex_standoff,
    build_sealing_washer,
)
from cad.components.pelican_1050 import build_pelican_1050
from cad.components.sensors_i2c import build_ltc4311
from cad.parts.carrier_pcb import build_carrier_pcb
from cad.parts.mounting_plate import build_mounting_plate
from cad.specs import ENCLOSURE, EnclosureLayout


def build_enclosure_subassembly(
    cfg: EnclosureLayout = ENCLOSURE,
    lid_open_deg: float = 0.0,
    explode: float = 0.0,
    unmate_plugs_mm: float = 0.0,
    unseat_esp32_mm: float = 0.0,
    include_rj45_plug: bool = True,
    include_lid: bool = True,
) -> Compound:
    """Build the complete portrait Pelican 1050 electronics enclosure sub-assembly.

    Args:
        explode: 0.0 (assembled) to 1.0 (full axial Y explosion of internal stack-up).
    """
    children = []

    # 1. Pelican 1050 Shell, Liner, Hinge, Latch & Lid
    pelican = build_pelican_1050(
        cfg=cfg,
        lid_open_deg=lid_open_deg,
        machined=True,
        explode_lid_y=explode * 115.0,
        explode_liner_y=explode * 18.0,
    )
    if not include_lid:
        pelican = Compound(
            label="pelican_1050_open_no_lid",
            children=[c for c in pelican.children if c.label != "pelican_1050_clear_lid"],
        )
    children.append(pelican)

    # 2. Rear 4x M5 bolts, EPDM sealing washers, and M5x10 mm internal hex standoffs
    y_plate_exp = explode * 36.0
    hw_children = []
    for idx, (sx, sz) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        bx = sx * cfg.rear_bolt_dx
        bz = sz * cfg.rear_bolt_dz
        # Exterior M5 bolt entering from rear (-Y) through mast saddle & Pelican rear wall
        bolt = build_bolt_y(
            f"m5_rear_bolt_{idx+1}", shank_dia=5.0, shank_len=16.0, head_dia=9.5, head_h=2.8
        ).moved(Location((bx, -cfg.wall_t - 5.0 - explode * 25.0, bz)))
        # Bonded EPDM/316SS sealing washer against exterior Pelican rear PC face
        washer = build_sealing_washer(f"m5_epdm_washer_{idx+1}").moved(
            Location((bx, -cfg.wall_t - 2.0 - explode * 12.0, bz))
        )
        # Internal M5x10 mm hex standoff seated on bare inner PC floor (liner relieved)
        so_m5 = build_hex_standoff(
            f"m5_plate_standoff_{idx+1}", across_flats=8.0, height=cfg.m5_standoff_h, bore_dia=5.0
        ).moved(Location((bx, explode * 24.0, bz)))
        hw_children.extend([bolt, washer, so_m5])
    children.append(Compound(label="enclosure_m5_retention_hardware", children=hw_children))

    # 3. Fabricated Black ABS Mounting Plate
    abs_plate = build_mounting_plate(cfg).moved(Location((0.0, cfg.abs_plate_y + y_plate_exp, 0.0)))
    children.append(abs_plate)

    # 4. 4x M3x8 mm standoffs + Fabricated Sentinel Carrier PCB
    y_carrier_exp = explode * 62.0
    m3_children = []
    for idx, (sx, sz) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        cx = cfg.carrier_cx + sx * cfg.carrier_hole_dx
        cz = cfg.carrier_cz + sz * cfg.carrier_hole_dz
        so_m3 = build_hex_standoff(
            f"m3_carrier_standoff_{idx+1}", across_flats=5.5, height=cfg.m3_standoff_h, bore_dia=3.0
        ).moved(Location((cx, cfg.abs_plate_y + cfg.abs_plate_t + explode * 48.0, cz)))
        m3_children.append(so_m3)
    children.append(Compound(label="carrier_m3_standoffs", children=m3_children))

    carrier = build_carrier_pcb(cfg).moved(
        Location((cfg.carrier_cx, cfg.carrier_y + y_carrier_exp, cfg.carrier_cz))
    )
    children.append(carrier)

    # 5. Adafruit LTC4311 I2C Active Terminator (mounted vertically on left side of Carrier PCB)
    ltc4311 = build_ltc4311().moved(
        Location((cfg.carrier_cx - 14.0, cfg.carrier_y + cfg.carrier_t + 3.0 + y_carrier_exp, cfg.carrier_cz + 14.0))
    )
    children.append(ltc4311)

    # 6. 3x M2 support standoffs + Olimex ESP32-POE-ISO-IND Rev. O
    y_esp_exp = explode * 86.0 + unseat_esp32_mm
    m2_children = []
    for idx, (mx, mz) in enumerate(MOUNTING_HOLES_LOCAL):
        so_m2 = build_hex_standoff(
            f"m2_esp32_standoff_{idx+1}", across_flats=4.0, height=cfg.esp_header_h, bore_dia=2.0
        ).moved(Location((cfg.esp_cx + mx, cfg.carrier_y + cfg.carrier_t + y_carrier_exp, cfg.esp_cz + mz)))
        m2_children.append(so_m2)
    children.append(Compound(label="esp32_m2_standoffs", children=m2_children))

    esp32 = build_esp32_poe_iso(include_rj45_plug=include_rj45_plug).moved(
        Location((cfg.esp_cx, cfg.esp_y + y_esp_exp, cfg.esp_cz))
    )
    children.append(esp32)

    # 7. Bottom Short Wall Penetrations (Z_ext = -(int_l/2 + liner_t + wall_t))
    z_bottom_ext = -(cfg.int_l / 2.0 + cfg.liner_t + cfg.wall_t)
    z_gland_exp = -explode * 28.0

    # Port 1: LAPP SKINTOP ST-M M16 Ethernet Gland
    gland_eth = build_skintop_m16(wall_t=cfg.wall_t).moved(
        Location((cfg.port_eth_m16[0], cfg.port_eth_m16[1], z_bottom_ext + z_gland_exp))
    )
    # Ports 2-4: Weipu SP1312/S4 + SP1310/P4 Sensor Connectors (Z-staggered in Y)
    conn_wind = build_weipu_sp13(
        "weipu_sp13_wind",
        wall_t=cfg.wall_t,
        include_mated_plug=True,
        plug_unmate_offset_z=unmate_plugs_mm + explode * 35.0,
    ).moved(Location((cfg.port_wind_sp13[0], cfg.port_wind_sp13[1], z_bottom_ext + z_gland_exp)))

    conn_rain = build_weipu_sp13(
        "weipu_sp13_rain",
        wall_t=cfg.wall_t,
        include_mated_plug=True,
        plug_unmate_offset_z=unmate_plugs_mm + explode * 35.0,
    ).moved(Location((cfg.port_rain_sp13[0], cfg.port_rain_sp13[1], z_bottom_ext + z_gland_exp)))

    conn_shield = build_weipu_sp13(
        "weipu_sp13_shield",
        wall_t=cfg.wall_t,
        include_mated_plug=True,
        plug_unmate_offset_z=unmate_plugs_mm + explode * 35.0,
    ).moved(Location((cfg.port_shield_sp13[0], cfg.port_shield_sp13[1], z_bottom_ext + z_gland_exp)))

    children.append(
        Compound(
            label="bottom_glands_and_connectors",
            children=[gland_eth, conn_wind, conn_rain, conn_shield],
        )
    )

    return Compound(label="pelican_1050_enclosure_subassembly", children=children)

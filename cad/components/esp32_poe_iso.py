"""Parametric build123d model of the Olimex ESP32-POE-ISO-IND (Rev. O).

All key coordinates are directly verified from the official Olimex KiCad 7 PCB:
  references/olimex-esp32-poe-iso/HARDWARE/ESP32-PoE-ISO-Rev.O/ESP32-PoE-ISO_Rev_O.kicad_pcb
  Board outline: 28.000 mm (X) x 98.150 mm (Z in portrait) x 1.600 mm (Y)

Local coordinate convention (matches portrait orientation inside Pelican 1050):
  Origin: Center of PCB on back copper face (Y = 0).
  X: -14.00 (left edge, Micro-USB side) to +14.00 (right edge, EXT2 side)
  Y: 0 (back of PCB) to +Y (component side facing transparent lid)
  Z: -49.075 (bottom edge, RJ45 MagJack) to +49.075 (top edge, ESP32 antenna)
"""

from __future__ import annotations

from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Locations,
    Mode,
    Plane,
    Rectangle,
    extrude,
)

# Verified Rev. O coordinates relative to board top-left (x_kicad, y_kicad)
# Mapping to portrait centered frame: x = x_kicad - 14.0, z = 49.075 - y_kicad
PCB_W = 28.00
PCB_L = 98.15
PCB_T = 1.60


def _kicad_to_local(xk: float, yk: float) -> tuple[float, float]:
    return (xk - PCB_W / 2.0, PCB_L / 2.0 - yk)


# Verified 3x 2.20 mm NPTH M2 mounting holes
MOUNTING_HOLES_LOCAL = [
    _kicad_to_local(7.64, 95.42),   # MH1 near RJ45 bottom-left
    _kicad_to_local(2.56, 27.47),   # MH2 mid-upper-left
    _kicad_to_local(25.42, 27.47),  # MH3 mid-upper-right
]

EXT1_X = 1.29 - PCB_W / 2.0   # -12.71 mm
EXT2_X = 26.69 - PCB_W / 2.0  # +12.69 mm (25.40 mm pitch!)
RJ45_LOCAL_XZ = _kicad_to_local(19.05, 95.29)
USB_LOCAL_XZ = _kicad_to_local(3.58, 62.65)
UEXT_LOCAL_XZ = _kicad_to_local(13.99, 34.33)
DCDC_LOCAL_XZ = _kicad_to_local(18.18, 63.16)
WROOM_LOCAL_XZ = _kicad_to_local(13.99, 9.44)


def build_esp32_poe_iso(include_rj45_plug: bool = False) -> Compound:
    """Build the verified Olimex ESP32-POE-ISO-IND Rev. O board assembly."""
    # 1. FR-4 PCB substrate with verified 3x 2.20 mm M2 mounting holes (Y = 0..+PCB_T)
    with BuildPart() as pcb_bp:
        with BuildSketch(Plane.XZ):
            Rectangle(PCB_W, PCB_L)
        extrude(amount=-PCB_T)
        with BuildSketch(Plane.XZ.offset(0.2)):
            with Locations(*MOUNTING_HOLES_LOCAL):
                Circle(2.20 / 2.0)
        extrude(amount=-(PCB_T + 0.5), mode=Mode.SUBTRACT)
    pcb = pcb_bp.part
    pcb.label = "esp32_poe_iso_pcb"

    # 2. ESP32-WROOM-32E RF shield module (18.0 x 25.5 x 3.1 mm)
    wx, wz = WROOM_LOCAL_XZ
    with BuildPart() as wroom_bp:
        with Locations((wx, PCB_T + 1.55, wz)):
            Box(18.0, 3.1, 25.5)
    wroom = wroom_bp.part
    wroom.label = "esp32_wroom_32e_module"

    # 3. LPJ4112CNL RJ45 MagJack (16.0 W x 13.5 H x 21.5 L mm, overhanging bottom edge ~2.5 mm)
    rx, rz = RJ45_LOCAL_XZ
    with BuildPart() as rj45_bp:
        with Locations((rx, PCB_T + 6.75, rz + 8.0)):
            Box(16.0, 13.5, 21.5)
    rj45 = rj45_bp.part
    rj45.label = "esp32_rj45_magjack"

    # 4. Mornsun F0505S-2WR2 Isolated 2W SIP-7 DC-DC Converter (19.6 x 6.0 x 10.0 mm)
    dx, dz = DCDC_LOCAL_XZ
    with BuildPart() as dcdc_bp:
        with Locations((dx, PCB_T + 5.0, dz)):
            Box(7.0, 10.0, 19.6)
    dcdc = dcdc_bp.part
    dcdc.label = "esp32_f0505s_2wr2_iso_dcdc"

    # 5. UEXT 2x5 shrouded box header (20.0 x 9.0 x 8.5 mm)
    ux, uz = UEXT_LOCAL_XZ
    with BuildPart() as uext_bp:
        with Locations((ux, PCB_T + 4.5, uz)):
            Box(20.0, 9.0, 8.8)
    uext = uext_bp.part
    uext.label = "esp32_uext_header"

    # 6. Micro-USB receptacle facing LEFT long edge (-X)
    usbx, usbz = USB_LOCAL_XZ
    with BuildPart() as usb_bp:
        with Locations((usbx - 1.5, PCB_T + 1.5, usbz)):
            Box(5.6, 3.0, 7.6)
    usb = usb_bp.part
    usb.label = "esp32_micro_usb_port"

    # 7. Dual 1x10 male pin headers (EXT1 & EXT2) extending downward into carrier sockets
    with BuildPart() as hdr_bp:
        for hx in (EXT1_X, EXT2_X):
            with Locations((hx, -4.25, -4.5)):
                Box(2.54, 8.5, 25.4)
    headers = hdr_bp.part
    headers.label = "esp32_ext_headers"

    children = [pcb, wroom, rj45, dcdc, uext, usb, headers]

    # Optional inserted shielded RJ45 plug envelope for clearance validation
    if include_rj45_plug:
        with BuildPart() as plug_bp:
            with Locations((rx, PCB_T + 6.75, rz - 14.0)):
                Box(13.0, 11.5, 26.0)
        plug = plug_bp.part
        plug.label = "esp32_inserted_rj45_plug"
        children.append(plug)

    return Compound(label="olimex_esp32_poe_iso_ind", children=children)

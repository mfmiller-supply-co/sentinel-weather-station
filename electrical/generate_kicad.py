"""Phase 4 Reproducible KiCad Project, Schematic, Carrier PCB & Vector Wiring Diagram Generator.

Produces:
  - electrical/sentinel_weather_station.kicad_pro
  - electrical/sentinel_weather_station.kicad_sch  (valid KiCad 8/9/10 S-expression schematic)
  - electrical/sentinel_weather_station.kicad_pcb  (valid 2-layer 54 x 112 mm Carrier PCB)
  - electrical/wiring_diagram.svg                  (clean vector block & harness wiring diagram)
  - electrical/wiring_diagram.pdf                  (print-ready PDF wiring diagram)

Run from repository root:
  .venv/Scripts/python.exe -m electrical.generate_kicad
"""

from __future__ import annotations

import json
from pathlib import Path
import uuid

import svgwrite
from reportlab.graphics import renderPDF
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from cad.components.esp32_poe_iso import EXT1_X, EXT2_X, MOUNTING_HOLES_LOCAL
from cad.specs import ENCLOSURE, ROOT

ELEC_DIR = ROOT / "electrical"


def _uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"sentinel-wx.{seed}"))


def write_kicad_project(out_dir: Path = ELEC_DIR) -> Path:
    pro = {
        "board": {"design_settings": {"defaults": {"board_outline_line_width": 0.15}}},
        "meta": {"filename": "sentinel_weather_station.kicad_pro", "version": 1},
        "schematic": {"drawing": {"default_line_thickness": 6.0}},
        "text_variables": {
            "PROJECT_NAME": "Sentinel Modular PoE Weather Station",
            "REVISION": "1.0",
            "CONTROLLER": "Olimex ESP32-POE-ISO-IND Rev. O",
        },
    }
    p = out_dir / "sentinel_weather_station.kicad_pro"
    p.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")
    return p


def _pin_sexp(name: str, num: str, x: float, y: float, angle: int = 0, length: float = 2.54) -> str:
    return (
        f'        (pin passive line (at {x:.2f} {y:.2f} {angle}) (length {length:.2f})\n'
        f'          (name "{name}" (effects (font (size 1.27 1.27))))\n'
        f'          (number "{num}" (effects (font (size 1.27 1.27))))\n'
        f'        )'
    )


def _lib_box_symbol(
    sym_id: str,
    ref_prefix: str,
    w: float,
    h: float,
    left_pins: list[tuple[str, str]],
    right_pins: list[tuple[str, str]],
) -> str:
    lines = [
        f'    (symbol "{sym_id}" (in_bom yes) (on_board yes)',
        f'      (property "Reference" "{ref_prefix}" (at 0 {h/2 + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
        f'      (property "Value" "{sym_id}" (at 0 {-h/2 - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
        f'      (symbol "{sym_id}_0_1"',
        f'        (rectangle (start {-w/2:.2f} {h/2:.2f}) (end {w/2:.2f} {-h/2:.2f})'
        f' (stroke (width 0.254) (type default)) (fill (type background)))',
        f'      )',
        f'      (symbol "{sym_id}_1_1"',
    ]
    for i, (num, name) in enumerate(left_pins):
        py = h / 2.0 - 2.54 - i * 2.54
        lines.append(_pin_sexp(name, num, -w / 2.0 - 2.54, py, angle=0))
    for i, (num, name) in enumerate(right_pins):
        py = h / 2.0 - 2.54 - i * 2.54
        lines.append(_pin_sexp(name, num, w / 2.0 + 2.54, py, angle=180))
    lines.append("      )")
    lines.append("    )")
    return "\n".join(lines)


def write_kicad_schematic(out_dir: Path = ELEC_DIR) -> Path:
    """Generate a valid KiCad 8/9/10 S-expression schematic (.kicad_sch)."""
    esp_sym = _lib_box_symbol(
        "Sentinel:ESP32-POE-ISO-IND",
        "U",
        30.48,
        35.56,
        left_pins=[
            ("1", "POE_RJ45_IN"),
            ("2", "+5V_ISO"),
            ("3", "+3V3_ISO"),
            ("4", "GND"),
            ("5", "USB_UART0"),
        ],
        right_pins=[
            ("10", "GPIO13_SDA"),
            ("11", "GPIO16_SCL"),
            ("12", "GPIO4_U1TX"),
            ("13", "GPIO36_U1RX"),
            ("14", "GPIO32_WSPD"),
            ("15", "GPIO33_WDIR"),
            ("16", "GPIO5_SPARE"),
        ],
    )
    conn4_sym = _lib_box_symbol(
        "Sentinel:WEIPU_SP13_4P",
        "J",
        17.78,
        15.24,
        left_pins=[("1", "P1"), ("2", "P2"), ("3", "P3"), ("4", "P4")],
        right_pins=[],
    )
    ltc_sym = _lib_box_symbol(
        "Sentinel:ADAFRUIT_LTC4311",
        "U",
        17.78,
        15.24,
        left_pins=[("1", "VCC"), ("2", "GND"), ("3", "SDA"), ("4", "SCL")],
        right_pins=[],
    )
    surge_sym = _lib_box_symbol(
        "Sentinel:UBIQUITI_ETH_SP_G2",
        "SP",
        22.86,
        15.24,
        left_pins=[("1", "CAT6_IN"), ("2", "EARTH_M5")],
        right_pins=[("3", "CAT6_OUT")],
    )
    cond_sym = _lib_box_symbol(
        "Sentinel:PROT_COND_NET",
        "PC",
        20.32,
        15.24,
        left_pins=[("1", "IN1"), ("2", "IN2"), ("3", "PWR_IN"), ("4", "GND")],
        right_pins=[("5", "OUT1"), ("6", "OUT2"), ("7", "PWR_OUT")],
    )

    def inst(lib_id: str, ref: str, val: str, x: float, y: float, fp: str = "") -> str:
        return (
            f'  (symbol (lib_id "{lib_id}") (at {x:.2f} {y:.2f} 0) (unit 1)\n'
            f'    (in_bom yes) (on_board yes) (dnp no)\n'
            f'    (uuid "{_uid(ref)}")\n'
            f'    (property "Reference" "{ref}" (at {x:.2f} {y-10:.2f} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (property "Value" "{val}" (at {x:.2f} {y+10:.2f} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (property "Footprint" "{fp}" (at {x:.2f} {y+12:.2f} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'  )'
        )

    def wire(x1: float, y1: float, x2: float, y2: float, tag: str) -> str:
        return (
            f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))\n'
            f'    (stroke (width 0) (type default)) (uuid "{_uid(tag)}")\n'
            f'  )'
        )

    def glabel(name: str, x: float, y: float, angle: int = 0) -> str:
        return (
            f'  (global_label "{name}" (shape bidirectional) (at {x:.2f} {y:.2f} {angle})\n'
            f'    (effects (font (size 1.27 1.27))) (uuid "{_uid(f"lbl_{name}_{x}_{y}")}")\n'
            f'  )'
        )

    def note(text: str, x: float, y: float) -> str:
        return (
            f'  (text "{text}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0)\n'
            f'    (effects (font (size 1.5 1.5)) (justify left))\n'
            f'    (uuid "{_uid(text[:24])}")\n'
            f'  )'
        )

    sch_parts = [
        '(kicad_sch (version 20231120) (generator "sentinel_generate_kicad")',
        f'  (uuid "{_uid("root_sch")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "Sentinel Modular PoE Weather Station — Complete Electrical Architecture")',
        '    (date "2026-12-06")',
        '    (rev "1.0")',
        '    (company "Sentinel Self-Hosted Home Automation")',
        '    (comment 1 "Single IEEE 802.3af PoE Cable | 3000 VDC Isolated | -40C to +85C Industrial")',
        '    (comment 2 "Controller: Olimex ESP32-POE-ISO-IND Rev. O + Custom Carrier PCB")',
        '    (comment 3 "Sensors: Davis 6410 Wind | Hydreon RG-15 Rain | Adafruit SHT45 + BMP390 (I2C + LTC4311)")',
        '  )',
        '  (lib_symbols',
        esp_sym,
        conn4_sym,
        ltc_sym,
        surge_sym,
        cond_sym,
        '  )',
        # Placed schematic blocks
        inst("Sentinel:UBIQUITI_ETH_SP_G2", "SP1", "Ubiquiti ETH-SP-G2 (External Mast)", 55.88, 101.60),
        inst("Sentinel:ESP32-POE-ISO-IND", "U1", "Olimex ESP32-POE-ISO-IND Rev.O", 121.92, 101.60),
        inst("Sentinel:ADAFRUIT_LTC4311", "U2", "Adafruit LTC4311 (PID 4756) + 4.7k PU", 190.50, 58.42),
        inst("Sentinel:PROT_COND_NET", "PC1", "I2C Shield Prot: PTC 100mA + PESD3V3", 190.50, 91.44),
        inst("Sentinel:PROT_COND_NET", "PC2", "RG-15 UART Prot: PTC 100mA + 470R + TVS", 190.50, 124.46),
        inst("Sentinel:PROT_COND_NET", "PC3", "Davis 6410 Cond: 10k/100nF Debounce + 1k/100nF ADC", 190.50, 157.48),
        inst("Sentinel:WEIPU_SP13_4P", "J_SHIELD", "Weipu SP13 Port 4 -> Davis 7714 (SHT45+BMP390)", 279.40, 91.44),
        inst("Sentinel:WEIPU_SP13_4P", "J_RAIN", "Weipu SP13 Port 3 -> Hydreon RG-15 (J2 UART)", 279.40, 124.46),
        inst("Sentinel:WEIPU_SP13_4P", "J_WIND", "Weipu SP13 Port 2 -> Davis 6410 Wind Assembly", 279.40, 157.48),
        # Wiring PoE surge protector to ESP32-POE-ISO
        wire(69.85, 96.52, 104.14, 86.36, "w_poe_cat6"),
        glabel("CAT6_POE_IN_802_3AF", 41.91, 96.52, 180),
        glabel("EARTH_GROUND_14AWG", 41.91, 99.06, 180),
        # Power & GPIO net labels on ESP32-POE-ISO
        glabel("+5V_ISO_400MA", 104.14, 88.90, 180),
        glabel("+3V3_ISO_330MA", 104.14, 91.44, 180),
        glabel("GND", 104.14, 93.98, 180),
        glabel("I2C_SDA_GPIO13", 139.70, 86.36, 0),
        glabel("I2C_SCL_GPIO16", 139.70, 88.90, 0),
        glabel("UART1_TX_GPIO4", 139.70, 91.44, 0),
        glabel("UART1_RX_GPIO36", 139.70, 93.98, 0),
        glabel("WIND_SPD_GPIO32", 139.70, 96.52, 0),
        glabel("WIND_DIR_GPIO33_ADC1", 139.70, 99.06, 0),
        # Interconnects to Weipu SP13 ports
        glabel("SHIELD_3V3_FUSED", 267.97, 86.36, 180),
        glabel("SHIELD_GND", 267.97, 88.90, 180),
        glabel("SHIELD_SDA_PROT", 267.97, 91.44, 180),
        glabel("SHIELD_SCL_PROT", 267.97, 93.98, 180),
        glabel("RAIN_5V_FUSED", 267.97, 119.38, 180),
        glabel("RAIN_GND", 267.97, 121.92, 180),
        glabel("RAIN_TX_3V3_PROT", 267.97, 124.46, 180),
        glabel("RAIN_RX_3V3_PROT", 267.97, 127.00, 180),
        glabel("WIND_3V3_REF_1K", 267.97, 152.40, 180),
        glabel("WIND_GND_RED", 267.97, 154.94, 180),
        glabel("WIND_SPD_BLK_RC", 267.97, 157.48, 180),
        glabel("WIND_DIR_GRN_LPF", 267.97, 160.02, 180),
        # Engineering notes directly on schematic sheet
        note("POWER BUDGET (Ethernet Only, Wi-Fi/BLE OFF): ~150-180 mA steady (<1.0 W) vs 400 mA (2.0 W) Mornsun F0505S-2WR2 limit.", 35.0, 215.0),
        note("EXTERNAL CABLES: Cat6 Outdoor Shielded CMX (OD 7.5 mm) via LAPP M16; Sensors via 22/4 Alpha Wire Xtra-Guard 4 TPE (OD 5.6 mm) & Weipu SP13.", 35.0, 222.0),
        note("PROTECTION: C1=100uF Low-ESR Polymer on +5V_ISO; F1/F2=100mA PTC Polyfuses; D1-D6=PESD3V3S1UB & SMBJ5.0A TVS; Single-ended shield drain at Carrier GND.", 35.0, 229.0),
        note("ATMOSPHERIC SENSORS (in Davis 7714): Adafruit SHT45 (I2C 0x44, on-chip heater) + BMP390 (I2C 0x77); BME280 (0x77) drop-in compatible.", 35.0, 236.0),
        ")",
    ]
    p = out_dir / "sentinel_weather_station.kicad_sch"
    p.write_text("\n".join(sch_parts) + "\n", encoding="utf-8")
    return p


def write_kicad_pcb(out_dir: Path = ELEC_DIR) -> Path:
    """Generate a valid 2-layer 54.0 x 112.0 mm KiCad Carrier PCB matching CAD geometry exactly."""
    w, h = ENCLOSURE.carrier_w, ENCLOSURE.carrier_l
    ox, oy = 100.0, 100.0  # Board top-left origin on KiCad canvas

    esp_dx = ENCLOSURE.esp_cx - ENCLOSURE.carrier_cx  # +12.0 mm
    esp_dz = ENCLOSURE.esp_cz - ENCLOSURE.carrier_cz  # +5.0 mm

    def bpt(lx: float, lz: float) -> tuple[float, float]:
        # Map Carrier PCB local (X, Z) -> KiCad board (X_mm, Y_mm)
        return (ox + w / 2.0 + lx, oy + h / 2.0 - lz)

    def hole_fp(ref: str, lx: float, lz: float, drill: float, pad_od: float) -> str:
        kx, ky = bpt(lx, lz)
        return (
            f'  (footprint "MountingHole:MountingHole_{drill:.1f}mm" (layer "F.Cu")\n'
            f'    (at {kx:.3f} {ky:.3f})\n'
            f'    (fp_text reference "{ref}" (at 0 -3.0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
            f'    (pad "1" thru_hole circle (at 0 0) (size {pad_od:.2f} {pad_od:.2f}) (drill {drill:.2f}) (layers "*.Cu" "*.Mask"))\n'
            f'  )'
        )

    def header_1xN(ref: str, val: str, lx: float, lz_center: float, n_pins: int, pitch: float = 2.54) -> str:
        kx, ky = bpt(lx, lz_center)
        pads = []
        y0 = -((n_pins - 1) * pitch) / 2.0
        for i in range(n_pins):
            py = y0 + i * pitch
            shape = "rect" if i == 0 else "oval"
            pads.append(
                f'    (pad "{i+1}" thru_hole {shape} (at 0 {py:.3f}) (size 1.70 1.70) (drill 1.00) (layers "*.Cu" "*.Mask"))'
            )
        return (
            f'  (footprint "Connector_PinSocket_2.54mm:PinSocket_1x{n_pins:02d}_P2.54mm_Vertical" (layer "F.Cu")\n'
            f'    (at {kx:.3f} {ky:.3f})\n'
            f'    (fp_text reference "{ref}" (at 0 {-((n_pins*pitch)/2 + 2):.2f}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
            f'    (fp_text value "{val}" (at 0 {((n_pins*pitch)/2 + 2):.2f}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
            + "\n".join(pads)
            + "\n  )"
        )

    lines = [
        '(kicad_pcb (version 20231014) (generator "sentinel_generate_kicad")',
        '  (general (thickness 1.6))',
        '  (paper "A4")',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (49 "F.Fab" user)',
        '  )',
        # Exact 54.0 x 112.0 mm rectangular board outline on Edge.Cuts
        f'  (gr_rect (start {ox:.3f} {oy:.3f}) (end {ox+w:.3f} {oy+h:.3f}) (stroke (width 0.15) (type solid)) (fill none) (layer "Edge.Cuts"))',
        f'  (gr_text "SENTINEL WX CARRIER REV 1.0" (at {ox+w/2:.2f} {oy+5.0:.2f}) (layer "F.SilkS") (effects (font (size 1.5 1.5) (thickness 0.25))))',
    ]

    # 4x M3 corner mounting holes matching ABS mounting plate exactly
    for i, (sx, sz) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)], start=1):
        lines.append(hole_fp(f"H{i}", sx * ENCLOSURE.carrier_hole_dx, sz * ENCLOSURE.carrier_hole_dz, 3.2, 5.8))

    # 3x M2 support holes aligned with verified Olimex Rev. O MH1-MH3
    for i, (mx, mz) in enumerate(MOUNTING_HOLES_LOCAL, start=1):
        lines.append(hole_fp(f"MH_ESP{i}", esp_dx + mx, esp_dz + mz, 2.2, 4.2))

    # Dual 1x10 female sockets for Olimex ESP32-POE-ISO (25.40 mm exact spacing!)
    lines.append(header_1xN("J_EXT1", "ESP32_EXT1", esp_dx + EXT1_X, esp_dz - 4.5, 10))
    lines.append(header_1xN("J_EXT2", "ESP32_EXT2", esp_dx + EXT2_X, esp_dz - 4.5, 10))

    # 3x 4-pin JST-XH internal sensor headers along bottom-left wiring edge
    lines.append(header_1xN("J_WIND", "JST-XH-4P_WIND", -18.5, -38.0, 4))
    lines.append(header_1xN("J_RAIN", "JST-XH-4P_RAIN", -18.5, -20.0, 4))
    lines.append(header_1xN("J_SHIELD", "JST-XH-4P_SHIELD", -18.5, -2.0, 4))

    # LTC4311 4-pin header on left side
    lines.append(header_1xN("U_LTC4311", "LTC4311_4756", -14.0, 14.0, 4))

    lines.append(")")
    p = out_dir / "sentinel_weather_station.kicad_pcb"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def write_wiring_diagram_svg_and_pdf(out_dir: Path = ELEC_DIR) -> tuple[Path, Path]:
    """Generate a clean, publication-grade vector electrical wiring diagram (SVG + PDF)."""
    svg_path = out_dir / "wiring_diagram.svg"
    pdf_path = out_dir / "wiring_diagram.pdf"

    # Build clean vector diagram in ReportLab (PDF) and matching SVG
    dwg = svgwrite.Drawing(str(svg_path), size=("1100px", "720px"), viewBox="0 0 1100 720")
    dwg.add(dwg.rect((0, 0), (1100, 720), fill="#ffffff"))
    dwg.add(dwg.rect((12, 12), (1076, 696), fill="none", stroke="#1e293b", stroke_width=2))
    dwg.add(dwg.text("SENTINEL MODULAR PoE WEATHER STATION — ELECTRICAL & WIRING DIAGRAM (REV 1.0)",
                     insert=(28, 42), font_size="18px", font_family="sans-serif", font_weight="bold", fill="#0f172a"))
    dwg.add(dwg.text("Single IEEE 802.3af PoE Cable | 3000 VDC Galvanic Isolation | 3x Weatherproof Weipu SP13 Sensor Ports | -40°C to +85°C",
                     insert=(28, 62), font_size="12px", font_family="sans-serif", fill="#475569"))

    def box(x, y, w, h, title, lines, fill="#f8fafc", stroke="#334155", header="#1e293b"):
        dwg.add(dwg.rect((x, y), (w, h), rx=6, ry=6, fill=fill, stroke=stroke, stroke_width=1.8))
        dwg.add(dwg.rect((x, y), (w, 26), rx=6, ry=6, fill=header))
        dwg.add(dwg.text(title, insert=(x + 10, y + 17), font_size="12px", font_family="sans-serif", font_weight="bold", fill="#ffffff"))
        for idx, txt in enumerate(lines):
            dwg.add(dwg.text(txt, insert=(x + 10, y + 44 + idx * 16), font_size="10.5px", font_family="monospace", fill="#0f172a"))

    # Pelican 1050 boundary box
    dwg.add(dwg.rect((275, 85), (475, 515), rx=10, ry=10, fill="#f1f5f9", stroke="#0284c7", stroke_width=2, stroke_dasharray="8,4"))
    dwg.add(dwg.text("PELICAN 1050 ENCLOSURE (PORTRAIT)", insert=(290, 106), font_size="12px", font_family="sans-serif", font_weight="bold", fill="#0369a1"))

    # Left: Indoor PoE + External ETH-SP-G2
    box(30, 120, 210, 110, "INDOOR PoE SWITCH / SENTINEL", [
        "IEEE 802.3af (48V nom)",
        "100Base-TX Local LAN",
        "Cat6 Outdoor Shielded CMX",
        "23 AWG Bare Copper (7.5mm)",
    ], header="#0f766e")

    box(30, 280, 210, 130, "UBIQUITI ETH-SP-G2 (MAST)", [
        "IPX5 Outdoor PoE Surge",
        "Ports: Facing DOWN",
        "M5 Ground Lug -> <=14 AWG",
        "Bond <=40cm to Earth/Mast",
        "Cat6 -> LAPP M16 Gland",
    ], fill="#fff7ed", stroke="#c2410c", header="#c2410c")

    # Center: ESP32-POE-ISO + Carrier PCB
    box(295, 125, 225, 225, "OLIMEX ESP32-POE-ISO-IND (Rev O)", [
        "ESP32-WROOM-32E (-40..+85C)",
        "LAN8710A 100Base-TX PHY",
        "3000 VDC Galvanic Isolation",
        "Mornsun F0505S-2WR2 (5V 400mA)",
        "------------------------------",
        "GPIO13: I2C SDA  | GPIO16: SCL",
        "GPIO4 : U1TX     | GPIO36: U1RX",
        "GPIO32: Wind Spd | GPIO33: Dir",
        "RJ45: Bottom (M16 Straight)",
        "USB : Left Edge (35mm clear)",
        "Load: ~165 mA (<1.0 W / 2.0 W)",
    ], fill="#ecfdf5", stroke="#047857", header="#047857")

    box(295, 375, 435, 205, "SENTINEL CARRIER PCB (54 x 112 mm) + CONDITIONING", [
        "Sockets: 2x 1x10 (25.40mm) + 3x M2 Standoffs (Rev O MH1-MH3)",
        "Power:   C1=100uF Low-ESR Polymer | F1=100mA PTC (+5V Rain) | F2=100mA PTC (+3V3)",
        "I2C Bus: Adafruit LTC4311 Active Terminator (PID 4756) + 4.7k PU + PESD3V3 TVS",
        "RG-15:   470R series TX/RX + SMBJ5.0A (+5V) + PESD3V3S1UB (TX/RX)",
        "Wind:    Speed 10k PU + 10k/100nF RC Debounce (tau=1.0ms); Dir 1k top + 100nF LPF",
        "Bulkhead Pigtails (JST-XH 4P -> Weipu SP1312/S4 Solder Cups w/ Heatshrink):",
        "  Port 2 (Wind):   P1=+3V3(Yel) | P2=GND(Red) | P3=SPD(Blk) | P4=DIR(Grn)",
        "  Port 3 (Rain):   P1=+5V(Red)  | P2=GND(Blk) | P3=TX(Grn)  | P4=RX(Wht)",
        "  Port 4 (Shield): P1=+3V3(Red) | P2=GND(Blk) | P3=SDA(Grn) | P4=SCL(Wht)",
        "Shield Drain: Single-ended termination to Carrier GND (no ground loops)",
    ], fill="#eff6ff", stroke="#1d4ed8", header="#1d4ed8")

    box(540, 125, 190, 125, "BOTTOM PENETRATIONS", [
        "Z-Staggered (93.5mm wall):",
        "P1: LAPP SKINTOP M16 (Cat6)",
        "P2: Weipu SP13 (Wind)",
        "P3: Weipu SP13 (Rain)",
        "P4: Weipu SP13 (Shield)",
        "Liner relieved -> Bare PC",
    ], header="#334155")

    # Right: 3 External Modular Sensors
    box(785, 115, 285, 145, "DAVIS 7714 RADIATION SHIELD (PORT 4)", [
        "Cable: Alpha Wire 45224 22/4 TPE (~0.8m)",
        "Sensor 1: Adafruit SHT45 (I2C 0x44)",
        "  +/-0.1C, +/-1% RH, On-Chip Heater",
        "Sensor 2: Adafruit BMP390 (I2C 0x77)",
        "  +/-0.5 hPa Barometric Pressure",
        "Drop-in Alt: Adafruit BME280 (2652)",
    ], fill="#f0fdf4", stroke="#15803d", header="#15803d")

    box(785, 290, 285, 135, "HYDREON RG-15 RAIN GAUGE (PORT 3)", [
        "Cable: Alpha Wire 45224 22/4 TPE (~0.9m)",
        "Power: +5V_ISO -> J2 Pin 2 (V+ 5-15V)",
        "UART:  3.3V Logic, 9600 8N1 (J2 P4/P5)",
        "Draw:  0.11 mA idle / 4.0 mA raining",
        "Note:  Unheated liquid rain only",
    ], fill="#fefce8", stroke="#a16207", header="#a16207")

    box(785, 455, 285, 145, "DAVIS 6410 WIND ASSEMBLY (PORT 2)", [
        "Cable: Trimmed Factory 26/4 UV (~1.2m)",
        "Speed: Reed Switch (Blk/Red) -> GPIO32",
        "       1 Hz = 2.25 mph (max 200 mph)",
        "Dir:   20k Pot (Yel/Grn/Red) -> GPIO33",
        "       ADC1_CH5 (eFuse calibrated)",
        "Bearings: Sealed 316 SS (-40..+65C)",
    ], fill="#faf5ff", stroke="#7e22ce", header="#7e22ce")

    # Connection lines
    lines_pts = [
        ((135, 230), (135, 280), "#0f766e", 3),
        ((240, 345), (295, 235), "#c2410c", 3),
        ((410, 350), (410, 375), "#047857", 2.5),
        ((730, 460), (785, 185), "#15803d", 2.5),
        ((730, 490), (785, 355), "#a16207", 2.5),
        ((730, 520), (785, 525), "#7e22ce", 2.5),
    ]
    for p1, p2, col, sw in lines_pts:
        dwg.add(dwg.line(p1, p2, stroke=col, stroke_width=sw))

    # Footer Legend
    dwg.add(dwg.rect((30, 620), (1040, 72), rx=4, ry=4, fill="#f8fafc", stroke="#94a3b8", stroke_width=1))
    dwg.add(dwg.text("GROUNDING & SAFETY NOTES:", insert=(42, 640), font_size="11px", font_family="sans-serif", font_weight="bold", fill="#0f172a"))
    dwg.add(dwg.text("1. ETH-SP-G2 MUST be bonded to building earth ground via <=14 AWG copper wire (<=40 cm) per NEC 800.100.", insert=(42, 658), font_size="10.5px", font_family="sans-serif", fill="#334155"))
    dwg.add(dwg.text("2. Never connect non-isolated USB power to a non-ISO ESP32; ESP32-POE-ISO provides 3000 VDC isolation for safe USB debugging.", insert=(42, 675), font_size="10.5px", font_family="sans-serif", fill="#334155"))
    dwg.save()

    # Generate matching crisp PDF sheet via ReportLab
    c = canvas.Canvas(str(pdf_path), pagesize=landscape(letter))
    pw, ph = landscape(letter)
    c.setStrokeColorRGB(0.12, 0.16, 0.23)
    c.setLineWidth(1.5)
    c.rect(10 * mm, 10 * mm, pw - 20 * mm, ph - 20 * mm)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(16 * mm, ph - 20 * mm, "SENTINEL MODULAR PoE WEATHER STATION — WIRING & PINOUT DIAGRAM (REV 1.0)")
    c.setFont("Helvetica", 9.5)
    c.drawString(16 * mm, ph - 26 * mm, "IEEE 802.3af PoE | Olimex ESP32-POE-ISO-IND Rev. O | Weipu SP13 Modular Ports | Outdoor -40C to +85C")

    # Draw structured pinout & interface tables cleanly on the PDF
    y = ph - 38 * mm
    tables = [
        ("1. POWER & ETHERNET PATH", [
            "Indoor PoE Switch (802.3af 48V) --[Cat6 Shielded CMX, 23 AWG]--> Ubiquiti ETH-SP-G2 (External Mast, M5 -> 14 AWG Earth Ground)",
            "Ubiquiti ETH-SP-G2 OUT --[Cat6 Shielded CMX via LAPP SKINTOP M16]--> Olimex ESP32-POE-ISO-IND RJ45 (3000 VDC Isolated, 5V 400mA max)",
        ]),
        ("2. ESP32-POE-ISO REV. O GPIO ALLOCATION (Zero Ethernet/Boot/SD Conflicts)", [
            "GPIO13 (EXT2-10/UEXT-6): I2C SDA (4.7k PU + LTC4311)     | GPIO16 (EXT2-7/UEXT-5): I2C SCL (4.7k PU + LTC4311)",
            "GPIO4  (EXT1-9 /UEXT-3): UART1 TX -> RG-15 J2-P5 (470R)   | GPIO36 (EXT2-2/UEXT-4): UART1 RX <- RG-15 J2-P4 (470R, Input-Only)",
            "GPIO32 (EXT2-6):         Davis 6410 Wind Speed (10k/100nF)| GPIO33 (EXT2-5):        Davis 6410 Wind Dir (ADC1_CH5, 1k/100nF)",
            "GPIO5  (EXT1-10):        Spare / Optional RG-15 Pulse     | Reserved ETH PHY:       GPIO12, 17, 18, 19, 21, 22, 23, 25, 26, 27",
        ]),
        ("3. WEATHERPROOF WEIPU SP13 BULKHEAD CONNECTOR PINOUTS (4-PIN IP68)", [
            "PORT 2 — WIND (Davis 6410, 26/4 UV, 1.2m):       Pin 1 = +3.3V Ref (Yellow, 1k) | Pin 2 = GND (Red)   | Pin 3 = Speed (Black) | Pin 4 = Dir Wiper (Green)",
            "PORT 3 — RAIN (Hydreon RG-15, 22/4 TPE, 0.9m):   Pin 1 = +5V Fused (Red -> J2-2)| Pin 2 = GND (Black) | Pin 3 = U1TX (Green)  | Pin 4 = U1RX (White)",
            "PORT 4 — SHIELD (SHT45+BMP390, 22/4 TPE, 0.8m):  Pin 1 = +3.3V Fused (Red)      | Pin 2 = GND (Black) | Pin 3 = I2C SDA (Grn) | Pin 4 = I2C SCL (White)",
        ]),
        ("4. SIGNAL CONDITIONING & PROTECTION (SENTINEL CARRIER PCB)", [
            "Bulk Decoupling: C1 = 100 uF / 16V Low-ESR Polymer on +5V_ISO; C_3v3 = 22 uF + 100 nF ceramic decoupling.",
            "Overcurrent:     F1 = 100 mA PTC Polyfuse on +5V_RAIN; F2 = 100 mA PTC Polyfuse on +3V3_SHIELD.",
            "ESD / Surge:     SMBJ5.0A TVS on +5V_RAIN; PESD3V3S1UB bidirectional TVS on SDA, SCL, TX, RX, WIND_SPD, WIND_DIR.",
            "Shield Drain:    Connect 22/4 cable foil drain wires at Carrier PCB GND end ONLY; leave sensor end floating to avoid ground loops.",
        ]),
    ]
    for heading, rows in tables:
        c.setFont("Helvetica-Bold", 10.5)
        c.setFillColorRGB(0.05, 0.25, 0.55)
        c.drawString(16 * mm, y, heading)
        y -= 5.5 * mm
        c.setFont("Courier", 7.2)
        c.setFillColorRGB(0.08, 0.08, 0.08)
        for r in rows:
            c.drawString(18 * mm, y, r)
            y -= 4.8 * mm
        y -= 4.0 * mm

    c.showPage()
    c.save()
    return svg_path, pdf_path


def generate_all_electrical() -> dict[str, Path]:
    ELEC_DIR.mkdir(parents=True, exist_ok=True)
    pro = write_kicad_project()
    sch = write_kicad_schematic()
    pcb = write_kicad_pcb()
    svg, pdf = write_wiring_diagram_svg_and_pdf()
    return {"pro": pro, "sch": sch, "pcb": pcb, "svg": svg, "pdf": pdf}


if __name__ == "__main__":
    out = generate_all_electrical()
    for k, v in out.items():
        print(f"Generated {k}: {v} ({v.stat().st_size} bytes)")

r"""Phase 5 Technical Drawing Package, 1:1 Printable Templates & BOM Generator.

ALL engineering views are projected directly from live build123d / OpenCascade
B-Rep solid geometry using OpenCascade Hidden Line Removal (project_to_viewport)
— zero hand-drawn or AI-generated illustrations.

Produces:
  - drawings/01_station_elevations_and_iso.pdf  (Iso, Front, Side, Rear, Top + callouts)
  - drawings/02_exploded_section_cables.pdf     (Exploded, Enclosure X-Section, Cable Routing)
  - drawings/03_fabricated_parts_drawings.pdf   (Dimensioned drawings of all 5 fabricated parts)
  - drawings/04_template_pelican_drilling_1to1.pdf  (True 1:1 printable drilling template w/ scale bar)
  - drawings/05_template_abs_plate_1to1.pdf         (True 1:1 printable ABS plate template w/ scale bar)
  - drawings/bill_of_materials.csv & bill_of_materials.md

Run from repository root:
  .venv/Scripts/python.exe -m drawings.generate_drawings
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from build123d import Box, Compound, Location, Mode, Shape
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from cad.assemblies.enclosure_subassembly import build_enclosure_subassembly
from cad.assemblies.weather_station import (
    build_radiation_shield_subassembly,
    build_weather_station,
)
from cad.parts.carrier_pcb import build_carrier_pcb
from cad.parts.enclosure_mast_bracket import build_enclosure_mast_bracket
from cad.parts.mounting_plate import build_mounting_plate
from cad.parts.rain_gauge_bracket import build_rain_gauge_bracket
from cad.parts.shield_sensor_mount import build_shield_sensor_mount
from cad.projection import project_shape_hlr
from cad.specs import DRAWINGS_DIR, ENCLOSURE, STATION, load_components_spec


def _project_edges_2d(
    shape: Shape,
    origin: tuple[float, float, float],
    up: tuple[float, float, float] = (0.0, 0.0, 1.0),
    look_at: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> tuple[list[list[tuple[float, float]]], list[list[tuple[float, float]]]]:
    """Project actual OpenCascade 3D B-Rep geometry to 2D polylines via native HLR."""
    return project_shape_hlr(shape, origin=origin, look_at=look_at, up=up, include_hidden=False)


def _draw_projected_view(
    c: canvas.Canvas,
    vis: list[list[tuple[float, float]]],
    hid: list[list[tuple[float, float]]],
    box_x_mm: float,
    box_y_mm: float,
    box_w_mm: float,
    box_h_mm: float,
    title: str,
    show_hidden: bool = False,
    padding_mm: float = 8.0,
) -> tuple[float, float, float, float, float]:
    """Render 2D projected CAD curves centered inside a drawing viewport box.

    Returns (scale, cx_cad, cy_cad, cx_pdf, cy_pdf) for dimensioning/callouts.
    """
    c.saveState()
    c.setStrokeColorRGB(0.75, 0.78, 0.82)
    c.setLineWidth(0.5)
    c.rect(box_x_mm * mm, box_y_mm * mm, box_w_mm * mm, box_h_mm * mm)
    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColorRGB(0.1, 0.15, 0.25)
    c.drawString((box_x_mm + 2.5) * mm, (box_y_mm + box_h_mm - 4.5) * mm, title)

    all_pts = [pt for poly in vis for pt in poly]
    if not all_pts:
        c.restoreState()
        return (1.0, 0.0, 0.0, box_x_mm + box_w_mm / 2, box_y_mm + box_h_mm / 2)

    xs = [p[0] for p in all_pts]
    ys = [p[1] for p in all_pts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    dx = max(max_x - min_x, 1e-3)
    dy = max(max_y - min_y, 1e-3)

    avail_w = (box_w_mm - 2 * padding_mm) * mm
    avail_h = (box_h_mm - 2 * padding_mm - 5.0) * mm
    scale = min(avail_w / dx, avail_h / dy)

    cx_cad = (min_x + max_x) / 2.0
    cy_cad = (min_y + max_y) / 2.0
    cx_pdf = (box_x_mm + box_w_mm / 2.0) * mm
    cy_pdf = (box_y_mm + (box_h_mm - 4.0) / 2.0) * mm

    def to_pdf(px: float, py: float) -> tuple[float, float]:
        return (cx_pdf + (px - cx_cad) * scale, cy_pdf + (py - cy_cad) * scale)

    if show_hidden:
        c.setStrokeColorRGB(0.65, 0.68, 0.72)
        c.setLineWidth(0.25)
        c.setDash(2, 2)
        for poly in hid:
            p = c.beginPath()
            x0, y0 = to_pdf(*poly[0])
            p.moveTo(x0, y0)
            for pt in poly[1:]:
                p.lineTo(*to_pdf(*pt))
            c.drawPath(p, stroke=1, fill=0)
        c.setDash()

    c.setStrokeColorRGB(0.06, 0.09, 0.14)
    c.setLineWidth(0.55)
    for poly in vis:
        p = c.beginPath()
        x0, y0 = to_pdf(*poly[0])
        p.moveTo(x0, y0)
        for pt in poly[1:]:
            p.lineTo(*to_pdf(*pt))
        c.drawPath(p, stroke=1, fill=0)

    c.restoreState()
    return (scale, cx_cad, cy_cad, cx_pdf / mm, cy_pdf / mm)


def _draw_title_block(c: canvas.Canvas, sheet_no: str, title: str, scale_note: str) -> None:
    pw, ph = landscape(letter)
    c.setStrokeColorRGB(0.1, 0.14, 0.2)
    c.setLineWidth(1.2)
    c.rect(8 * mm, 8 * mm, pw - 16 * mm, ph - 16 * mm)
    # Bottom-right title block
    tb_w, tb_h = 115 * mm, 18 * mm
    tb_x = pw - 8 * mm - tb_w
    tb_y = 8 * mm
    c.rect(tb_x, tb_y, tb_w, tb_h)
    c.setFont("Helvetica-Bold", 9)
    c.setFillColorRGB(0.05, 0.1, 0.2)
    c.drawString(tb_x + 3 * mm, tb_y + 12.5 * mm, "SENTINEL MODULAR PoE WEATHER STATION")
    c.setFont("Helvetica", 7.5)
    c.drawString(tb_x + 3 * mm, tb_y + 7.5 * mm, f"DRAWING: {title}")
    c.drawString(tb_x + 3 * mm, tb_y + 2.8 * mm, f"SHEET {sheet_no} | REV 1.0 | UNITS: mm (in) | SCALE: {scale_note} | CAD-PROJECTED")


def generate_sheet_01_elevations_and_iso(out_dir: Path = DRAWINGS_DIR) -> Path:
    """Sheet 01: Assembled Isometric + Front, Side, Rear, Top Elevations from CAD."""
    pdf_path = out_dir / "01_station_elevations_and_iso.pdf"
    asm = build_weather_station(include_cables=True)
    center = (0.0, 260.0, 480.0)

    c = canvas.Canvas(str(pdf_path), pagesize=landscape(letter))
    _draw_title_block(c, "1 of 5", "COMPLETE STATION — ISOMETRIC & ORTHOGRAPHIC ELEVATIONS", "NTS (FIT)")

    # Isometric (large left panel)
    vis, hid = _project_edges_2d(asm, origin=(950.0, 1150.0, 880.0), look_at=center)
    _draw_projected_view(c, vis, hid, 12, 30, 108, 174, "ISOMETRIC ASSEMBLED VIEW (BOM CALLOUTS 1-11)")

    # Add numbered BOM callout legend on bottom-left
    c.setFont("Helvetica", 6.8)
    c.setFillColorRGB(0.1, 0.15, 0.2)
    callouts = [
        "[1] Pelican 1050-025-100 Enclosure",
        "[2] Olimex ESP32-POE-ISO-IND Rev.O",
        "[3] Sentinel Carrier PCB + LTC4311",
        "[4] Black ABS Plate (84x146x3.18)",
        "[5] Davis 6410 Wind Assembly",
        "[6] Hydreon RG-15 Rain Gauge",
        "[7] Davis 7714 Shield (SHT45+BMP390)",
        "[8] White 1.25in Aluminum J-Pipe Mast",
        "[9] Ubiquiti ETH-SP-G2 PoE Surge",
        "[10] LAPP SKINTOP M16 + 3x Weipu SP13",
        "[11] 6061-T6 Brackets & 316 SS Hardware",
    ]
    for idx, txt in enumerate(callouts):
        col = idx // 6
        row = idx % 6
        c.drawString((14 + col * 52) * mm, (26.5 - row * 3.1) * mm, txt)

    # Front Elevation (+Y looking -Y toward wall)
    vis, hid = _project_edges_2d(asm, origin=(0.0, 1800.0, 480.0), look_at=center)
    _draw_projected_view(c, vis, hid, 124, 116, 70, 88, "FRONT ELEVATION (+Y)")

    # Right Side Elevation (+X looking -X)
    vis, hid = _project_edges_2d(asm, origin=(1800.0, 260.0, 480.0), look_at=center)
    _draw_projected_view(c, vis, hid, 198, 116, 70, 88, "SIDE ELEVATION (+X) — 320 mm STANDOFF")

    # Rear Elevation (-Y looking +Y)
    vis, hid = _project_edges_2d(asm, origin=(0.0, -1500.0, 480.0), look_at=center)
    _draw_projected_view(c, vis, hid, 124, 30, 70, 82, "REAR ELEVATION (-Y) — WALL MOUNT")

    # Top Elevation (+Z looking down)
    vis, hid = _project_edges_2d(asm, origin=(0.0, 260.0, 2200.0), up=(0.0, 1.0, 0.0), look_at=center)
    _draw_projected_view(c, vis, hid, 198, 30, 70, 82, "TOP PLAN VIEW (+Z)")

    c.showPage()
    c.save()
    return pdf_path


def generate_sheet_02_exploded_and_section(out_dir: Path = DRAWINGS_DIR) -> Path:
    """Sheet 02: Exploded Assembly, Enclosure Cross-Section & Cable Routing."""
    pdf_path = out_dir / "02_exploded_section_cables.pdf"
    exploded = build_weather_station(explode=1.0, include_cables=False)
    enc = build_enclosure_subassembly(include_rj45_plug=True)
    # True B-Rep vertical cross-section cutting right half (X > +10 mm removed) to expose stack-up!
    cutter = Box(200.0, 300.0, 400.0).moved(Location((100.0 + 18.0, 40.0, 0.0)))
    enc_section = enc - cutter

    c = canvas.Canvas(str(pdf_path), pagesize=landscape(letter))
    _draw_title_block(c, "2 of 5", "EXPLODED ASSEMBLY, ENCLOSURE CROSS-SECTION & SHIELD CUTAWAY", "NTS (FIT)")

    vis, hid = _project_edges_2d(exploded, origin=(1100.0, 1300.0, 950.0), look_at=(0.0, 300.0, 500.0))
    _draw_projected_view(c, vis, hid, 12, 30, 130, 174, "EXPLODED MASTER ASSEMBLY (ALL SUBSYSTEMS & HARDWARE)")

    # Cross-section side view of Pelican 1050 showing Y stack-up
    vis, hid = _project_edges_2d(enc_section, origin=(500.0, 35.0, 0.0), look_at=(0.0, 35.0, 0.0))
    _draw_projected_view(c, vis, hid, 146, 116, 122, 88, "SECTION A-A: PELICAN 1050 STACK-UP (20.4 mm LID CLEARANCE)")

    # Davis 7714 radiation shield cutaway exposing SHT45 + BMP390 mount
    shield_cut = build_radiation_shield_subassembly(cutaway=True)
    vis, hid = _project_edges_2d(shield_cut, origin=(320.0, -450.0, 220.0), look_at=(-30.0, 0.0, 0.0))
    _draw_projected_view(c, vis, hid, 146, 30, 122, 82, "DETAIL B: DAVIS 7714 CUTAWAY (SHT45 + BMP390 VERTICAL MOUNT)")

    c.showPage()
    c.save()
    return pdf_path


def generate_sheet_03_fabricated_parts(out_dir: Path = DRAWINGS_DIR) -> Path:
    """Sheet 03: Dimensioned Manufacturing Drawings for all 5 Custom Fabricated Parts."""
    pdf_path = out_dir / "03_fabricated_parts_drawings.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=landscape(letter))
    _draw_title_block(c, "3 of 5", "CUSTOM FABRICATED PARTS — MANUFACTURING DRAWINGS", "NTS (SEE DIMS)")

    parts = [
        (
            "FAB-01: ABS PLATE (84x146x3.18 mm)",
            build_mounting_plate(),
            (0.0, 400.0, 0.0),
            (0.0, 0.0, 1.0),
            (12, 116, 82, 88),
            "4x Ø5.3 on 62x122 | 4x Ø3.2 on 44x80 | 2x 3.5x12 slots | R11 corners",
        ),
        (
            "FAB-02: CARRIER PCB (54x112x1.6 mm)",
            build_carrier_pcb(),
            (0.0, 400.0, 0.0),
            (0.0, 0.0, 1.0),
            (98, 116, 82, 88),
            "4x Ø3.2 on 44x80 | 3x Ø2.2 Rev.O MH1-3 | EXT1/EXT2 25.40 mm pitch",
        ),
        (
            "FAB-03: MAST SADDLE (100x160x3.18 mm)",
            build_enclosure_mast_bracket(),
            (0.0, 400.0, 0.0),
            (0.0, 0.0, 1.0),
            (184, 116, 84, 88),
            "4x Ø5.3 Pelican M5 (62x122) | 4x Ø6.8 U-bolt (38.75x112) + 1.5 mm EPDM",
        ),
        (
            "FAB-04: RG-15 STANDOFF BRACKET (6061-T6 4.76 mm / 3/16 in)",
            build_rain_gauge_bracket(),
            (-75.0, 320.0, 180.0),
            (0.0, 0.0, 1.0),
            (12, 30, 124, 82),
            "19.0 mm strap width | 2x Ø6.5 @ 19.05 mm pitch | X=-125 mm offset",
        ),
        (
            "FAB-05: RADIATION SHIELD SENSOR MOUNT (WHITE ASA/PETG)",
            build_shield_sensor_mount(),
            (180.0, 240.0, 110.0),
            (0.0, 0.0, 1.0),
            (140, 30, 128, 82),
            "Fits Ø63.5x107.9 Davis 7714 chamber | SHT45 + BMP390 (Ø2.6 @ 20.32 mm)",
        ),
    ]

    for title, part, orig, up, (bx, by, bw, bh), dim_note in parts:
        bb = part.bounding_box()
        mid = (
            (bb.min.X + bb.max.X) / 2.0,
            (bb.min.Y + bb.max.Y) / 2.0,
            (bb.min.Z + bb.max.Z) / 2.0,
        )
        vis, hid = _project_edges_2d(part, origin=orig, up=up, look_at=mid)
        _draw_projected_view(c, vis, hid, bx, by, bw, bh, title)
        c.setFont("Helvetica", 6.8)
        c.setFillColorRGB(0.15, 0.2, 0.3)
        c.drawString((bx + 2.5) * mm, (by + 2.2) * mm, dim_note)

    c.showPage()
    c.save()
    return pdf_path


def _draw_scale_verification_bar(c: canvas.Canvas, x_mm: float, y_mm: float) -> None:
    """Draw exact 100.0 mm and 4.000 inch (101.6 mm) calibration ruler bars for 1:1 print checks."""
    c.saveState()
    c.setStrokeColorRGB(0.8, 0.1, 0.1)
    c.setFillColorRGB(0.8, 0.1, 0.1)
    c.setLineWidth(0.8)
    # 100.0 mm bar
    c.line(x_mm * mm, y_mm * mm, (x_mm + 100.0) * mm, y_mm * mm)
    for tick in range(0, 101, 10):
        th = 4.0 if tick % 50 == 0 else 2.2
        c.line((x_mm + tick) * mm, (y_mm - th / 2) * mm, (x_mm + tick) * mm, (y_mm + th / 2) * mm)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(x_mm * mm, (y_mm + 3.2) * mm, "SCALE CHECK: MUST MEASURE EXACTLY 100.0 mm (PRINT AT 100% / ACTUAL SIZE — NO FIT-TO-PAGE)")
    # 4.000 in (101.6 mm) bar below
    y2 = y_mm - 8.0
    c.setStrokeColorRGB(0.1, 0.3, 0.7)
    c.setFillColorRGB(0.1, 0.3, 0.7)
    c.line(x_mm * mm, y2 * mm, (x_mm + 101.6) * mm, y2 * mm)
    for inch in range(5):
        tx = x_mm + inch * 25.4
        c.line(tx * mm, (y2 - 2.0) * mm, tx * mm, (y2 + 2.0) * mm)
    c.setFont("Helvetica", 7.5)
    c.drawString(x_mm * mm, (y2 + 2.8) * mm, "IMPERIAL CHECK: MUST MEASURE EXACTLY 4.000 in (101.6 mm)")
    c.restoreState()


def _draw_crosshair_hole(c: canvas.Canvas, cx_mm: float, cy_mm: float, dia_mm: float, label: str, dashed_od: float | None = None) -> None:
    r = dia_mm / 2.0
    c.setStrokeColorRGB(0.05, 0.05, 0.05)
    c.setLineWidth(0.6)
    c.circle(cx_mm * mm, cy_mm * mm, r * mm, stroke=1, fill=0)
    # Center crosshair
    c.setLineWidth(0.35)
    c.line((cx_mm - r - 3.0) * mm, cy_mm * mm, (cx_mm + r + 3.0) * mm, cy_mm * mm)
    c.line(cx_mm * mm, (cy_mm - r - 3.0) * mm, cx_mm * mm, (cy_mm + r + 3.0) * mm)
    if dashed_od:
        c.saveState()
        c.setDash(2, 2)
        c.setStrokeColorRGB(0.7, 0.25, 0.05)
        c.circle(cx_mm * mm, cy_mm * mm, (dashed_od / 2.0) * mm, stroke=1, fill=0)
        c.restoreState()
    c.setFont("Helvetica", 6.5)
    c.setFillColorRGB(0.05, 0.1, 0.2)
    c.drawCentredString(cx_mm * mm, (cy_mm - r - 3.5) * mm, label)


def generate_sheet_04_pelican_drilling_template_1to1(out_dir: Path = DRAWINGS_DIR) -> Path:
    """Sheet 04: True 1:1 Scale Printable Pelican 1050 Drilling Templates (Bottom + Rear)."""
    pdf_path = out_dir / "04_template_pelican_drilling_1to1.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=landscape(letter))
    _draw_title_block(c, "4 of 5", "PELICAN 1050 DRILLING TEMPLATES (BOTTOM & REAR WALLS)", "TRUE 1:1 (ACTUAL SIZE)")
    _draw_scale_verification_bar(c, 16.0, 195.0)

    # Template A: Bottom Short Wall Exterior (1:1 exact mm)
    ox, oy = 75.0, 82.0  # Center of bottom wall X=0, Y_from_floor=0 at oy
    c.setStrokeColorRGB(0.05, 0.25, 0.65)
    c.setLineWidth(1.0)
    c.rect((ox - ENCLOSURE.int_w / 2.0) * mm, oy * mm, ENCLOSURE.int_w * mm, ENCLOSURE.int_d_base * mm)
    # Dashed red line indicating top TPE lid seal zone (DO NOT DRILL ABOVE Y=41 mm)
    c.saveState()
    c.setStrokeColorRGB(0.85, 0.1, 0.1)
    c.setDash(3, 2)
    c.line((ox - ENCLOSURE.int_w / 2.0) * mm, (oy + ENCLOSURE.int_d_base) * mm, (ox + ENCLOSURE.int_w / 2.0) * mm, (oy + ENCLOSURE.int_d_base) * mm)
    c.restoreState()
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString((ox - ENCLOSURE.int_w / 2.0) * mm, (oy + ENCLOSURE.int_d_base + 5.0) * mm, "TEMPLATE A: PELICAN 1050 BOTTOM SHORT WALL (1:1)")
    c.setFont("Helvetica", 7)
    c.drawString((ox - ENCLOSURE.int_w / 2.0) * mm, (oy - 7.0) * mm, "Dashed orange circles = TPE rubber liner inner relief cutouts so locknuts clamp bare PC")

    ports = [
        (ENCLOSURE.port_eth_m16[0], ENCLOSURE.port_eth_m16[1], 16.3, 24.0, "P1 ETH Ø16.3"),
        (ENCLOSURE.port_wind_sp13[0], ENCLOSURE.port_wind_sp13[1], 13.2, 20.0, "P2 WIND Ø13.2"),
        (ENCLOSURE.port_rain_sp13[0], ENCLOSURE.port_rain_sp13[1], 13.2, 20.0, "P3 RAIN Ø13.2"),
        (ENCLOSURE.port_shield_sp13[0], ENCLOSURE.port_shield_sp13[1], 13.2, 20.0, "P4 SHLD Ø13.2"),
    ]
    for px, py, dia, relief, lbl in ports:
        _draw_crosshair_hole(c, ox + px, oy + py, dia, lbl, dashed_od=relief)

    # Template B: Rear Wall 4x M5 Mounting Holes (1:1 exact mm, rotated landscape or portrait right side)
    rx, ry = 205.0, 112.0
    c.setStrokeColorRGB(0.05, 0.25, 0.65)
    c.setLineWidth(1.0)
    c.roundRect(
        (rx - ENCLOSURE.int_w / 2.0) * mm,
        (ry - ENCLOSURE.int_l / 2.0) * mm,
        ENCLOSURE.int_w * mm,
        ENCLOSURE.int_l * mm,
        10.0 * mm,
    )
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString((rx - ENCLOSURE.int_w / 2.0) * mm, (ry + ENCLOSURE.int_l / 2.0 + 3.0) * mm, "TEMPLATE B: REAR WALL 4x M5 (1:1, 62x122 mm)")
    for idx, (sx, sz) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)], start=1):
        _draw_crosshair_hole(
            c,
            rx + sx * ENCLOSURE.rear_bolt_dx,
            ry + sz * ENCLOSURE.rear_bolt_dz,
            5.3,
            f"M5-{idx} Ø5.3",
            dashed_od=14.0,
        )

    c.showPage()
    c.save()
    return pdf_path


def generate_sheet_05_abs_plate_template_1to1(out_dir: Path = DRAWINGS_DIR) -> Path:
    """Sheet 05: True 1:1 Scale Printable Fabrication Template for Black ABS Mounting Plate."""
    pdf_path = out_dir / "05_template_abs_plate_1to1.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=landscape(letter))
    _draw_title_block(c, "5 of 5", "FAB-01 BLACK ABS MOUNTING PLATE (84.0 x 146.0 mm) — 1:1 TEMPLATE", "TRUE 1:1 (ACTUAL SIZE)")
    _draw_scale_verification_bar(c, 16.0, 195.0)

    # Place 84 x 146 mm plate horizontally rotated 90 deg or portrait cleanly centered on sheet
    cx, cy = 110.0, 108.0
    # Draw in portrait orientation (84 W x 146 H mm fits cleanly inside 215.9 mm Letter height!)
    c.setStrokeColorRGB(0.05, 0.05, 0.05)
    c.setLineWidth(1.0)
    c.roundRect(
        (cx - ENCLOSURE.abs_plate_w / 2.0) * mm,
        (cy - ENCLOSURE.abs_plate_l / 2.0) * mm,
        ENCLOSURE.abs_plate_w * mm,
        ENCLOSURE.abs_plate_l * mm,
        ENCLOSURE.abs_plate_r * mm,
    )
    # 4x M5 plate retention holes
    for idx, (sx, sz) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)], start=1):
        _draw_crosshair_hole(
            c,
            cx + sx * ENCLOSURE.rear_bolt_dx,
            cy + sz * ENCLOSURE.rear_bolt_dz,
            5.3,
            f"M5 Ø5.3",
        )
    # 4x M3 Carrier PCB standoff holes
    for idx, (sx, sz) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)], start=1):
        _draw_crosshair_hole(
            c,
            cx + ENCLOSURE.carrier_cx + sx * ENCLOSURE.carrier_hole_dx,
            cy + ENCLOSURE.carrier_cz + sz * ENCLOSURE.carrier_hole_dz,
            3.2,
            f"M3 Ø3.2",
        )
    # 2x zip-tie strain-relief slots on left wiring channel
    for sz in (-22.0, 28.0):
        c.roundRect((cx - 30.0 - 1.75) * mm, (cy + sz - 6.0) * mm, 3.5 * mm, 12.0 * mm, 1.75 * mm)

    # Right-side fabrication notes
    c.setFont("Helvetica-Bold", 9.0)
    c.drawString(160 * mm, 165 * mm, "FABRICATION NOTES — FAB-01 (BLACK ABS PLATE)")
    notes = [
        "1. Material: 3.175 mm (1/8 in) Matte Black ABS Sheet (McMaster 8586K161).",
        "2. Verify 100.0 mm & 4.000 in scale bars BEFORE cutting or center-punching.",
        "3. Outer dims: 84.0 x 146.0 mm (3.307 x 5.748 in), R11.0 mm corners.",
        "4. Drill 4x Ø5.3 mm (7/32 in) M5 retention holes on 62.0 x 122.0 mm.",
        "5. Drill 4x Ø3.2 mm (1/8 in) M3 Carrier PCB holes on 44.0 x 80.0 mm,",
        "   centered at (+10.0 mm, +10.0 mm) -> >=11.1 mm clear of M5 bolts.",
        "6. Cut 2x 3.5 x 12.0 mm cable-tie slots at X = -30.0, Z = -22 & +28 mm.",
        "7. Deburr all holes and edges cleanly before trial-fitting in Pelican 1050.",
    ]
    c.setFont("Helvetica", 7.4)
    for i, line in enumerate(notes):
        c.drawString(160 * mm, (157 - i * 5.8) * mm, line)

    c.showPage()
    c.save()
    return pdf_path


def generate_bom(out_dir: Path = DRAWINGS_DIR) -> tuple[Path, Path]:
    """Generate complete CSV & Markdown Bill of Materials directly from components.toml."""
    comps = load_components_spec()
    # Active BOM items matching approved DEC-01..DEC-05 recommendations
    excluded_optional = {
        "bondable_bosses_option_b",
        "breather_vent_optional",
        "sensor_bme280_baseline",
    }
    rows = []
    item_no = 1
    total_usd = 0.0
    for cid, c in comps.items():
        if cid in excluded_optional:
            continue
        qty = int(c["quantity"])
        unit = float(c["approx_price_usd"])
        ext = qty * unit
        total_usd += ext
        rows.append(
            {
                "item": item_no,
                "id": cid,
                "class": c["part_class"].upper(),
                "category": c["category"],
                "manufacturer": c["manufacturer"],
                "model": c["model"],
                "mpn": c["mpn"],
                "qty": qty,
                "unit_usd": f"{unit:.2f}",
                "ext_usd": f"{ext:.2f}",
                "verification": c["verification_status"],
                "link": c["purchase_links"][0] if c["purchase_links"] else "",
            }
        )
        item_no += 1

    csv_path = out_dir / "bill_of_materials.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    md_path = out_dir / "bill_of_materials.md"
    lines = [
        "# Complete Bill of Materials — Sentinel Modular PoE Weather Station",
        "",
        f"**Active Configuration:** Approved Recommendations (`DEC-01`–`DEC-05`: `SHT45 + BMP390 + LTC4311`, Sealed M5 Rear Pass-Through, `1.25\"` White Aluminum J-Pipe, Pelican 1050 Portrait)  ",
        f"**Estimated Total Build Cost:** **\\${total_usd:,.2f} USD** (excluding shipping/tax and optional tools)",
        "",
        "| Item | Class | Manufacturer | Model | MPN | Qty | Unit (USD) | Ext (USD) | Status |",
        "| :---: | :---: | :--- | :--- | :--- | :---: | :---: | :---: | :--- |",
    ]
    for r in rows:
        lines.append(
            f"| {r['item']} | {r['class']} | {r['manufacturer']} | {r['model']} | `{r['mpn']}` | {r['qty']} | \\${r['unit_usd']} | \\${r['ext_usd']} | `{r['verification']}` |"
        )
    lines.extend(
        [
            "",
            "## Optional / Alternate Components (Documented in [components.toml](../specifications/components.toml))",
            "- `sensor_bme280_baseline`: Adafruit BME280 (PID `2652`, \\$14.95) — drop-in STEMMA QT alternative if single-board T/H/P is preferred.",
            "- `breather_vent_optional`: Amphenol LTW M12 ePTFE Breather (`VENT-PS1NBK-N8001`, \\$3.25) — optional bottom breather redundant to Pelican 1050 factory purge valve.",
            "- `bondable_bosses_option_b`: Click Bond `CB3001` adhesive standoffs (\\$24.00) — optional zero-rear-hole retention alternative.",
        ]
    )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return csv_path, md_path


def generate_all_drawings() -> dict[str, Path]:
    DRAWINGS_DIR.mkdir(parents=True, exist_ok=True)
    out = {
        "sheet_01": generate_sheet_01_elevations_and_iso(),
        "sheet_02": generate_sheet_02_exploded_and_section(),
        "sheet_03": generate_sheet_03_fabricated_parts(),
        "template_pelican_1to1": generate_sheet_04_pelican_drilling_template_1to1(),
        "template_abs_1to1": generate_sheet_05_abs_plate_template_1to1(),
    }
    csv_p, md_p = generate_bom()
    out["bom_csv"] = csv_p
    out["bom_md"] = md_p
    return out


if __name__ == "__main__":
    res = generate_all_drawings()
    for k, v in res.items():
        print(f"Generated {k:24s}: {v} ({v.stat().st_size / 1024:.1f} KB)")

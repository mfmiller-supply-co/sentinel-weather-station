r"""Phase 6 Illustrated Step-by-Step Assembly Manual Generator.

Generates isolated CAD-projected vector/PNG illustrations directly from the staged
build123d assemblies (zero AI-generated illustrations) and compiles the complete
17-section industrial assembly manual in Markdown and print-ready HTML/PDF:
  - documentation/figures/fig_step_*.png  (projected from actual OpenCascade CAD geometry)
  - documentation/assembly_manual.md      (complete 17-step lifecycle manual)

Run from repository root:
  .venv/Scripts/python.exe -m documentation.generate_manual
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cad.assemblies.enclosure_subassembly import build_enclosure_subassembly
from cad.assemblies.weather_station import (
    build_radiation_shield_subassembly,
    build_weather_station,
)
from cad.parts.enclosure_mast_bracket import build_enclosure_mast_bracket
from cad.parts.mounting_plate import build_mounting_plate
from cad.projection import project_shape_hlr
from cad.specs import ROOT

DOC_DIR = ROOT / "documentation"
FIG_DIR = DOC_DIR / "figures"


def _render_cad_figure(
    shape,
    out_png: Path,
    title: str,
    origin: tuple[float, float, float],
    look_at: tuple[float, float, float],
    up: tuple[float, float, float] = (0.0, 0.0, 1.0),
    accent_color: str = "#0f172a",
) -> Path:
    """Project real OpenCascade geometry via native HLR into a crisp industrial manual illustration."""
    vis, _ = project_shape_hlr(shape, origin=origin, look_at=look_at, up=up, include_hidden=False)
    fig, ax = plt.subplots(figsize=(7.5, 5.2), dpi=180)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#f8fafc")

    for poly in vis:
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        ax.plot(xs, ys, color=accent_color, linewidth=0.75, solid_capstyle="round")

    ax.set_aspect("equal", adjustable="datalim")
    ax.margins(0.10)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_edgecolor("#cbd5e1")
        spine.set_linewidth(1.0)
    ax.set_title(title, fontsize=10, fontweight="bold", color="#0f172a", pad=10)
    fig.tight_layout()
    fig.savefig(out_png, dpi=180)
    plt.close(fig)
    return out_png


def generate_manual_figures() -> dict[str, Path]:
    """Generate isolated CAD illustrations from staged assembly configurations."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    figs: dict[str, Path] = {}

    jobs = [
        (
            "fig_04_abs_plate",
            build_mounting_plate(),
            "Step 4 — Fabricated Matte Black ABS Mounting Plate (84.0 x 146.0 x 3.18 mm)",
            (180.0, 320.0, 120.0),
            (0.0, 1.6, 0.0),
        ),
        (
            "fig_06_enclosure_exploded",
            build_enclosure_subassembly(explode=0.85),
            "Steps 5–8 — Pelican 1050 Internal Stack-Up, Hardware, Electronics & Bottom Bulkhead",
            (280.0, 340.0, 180.0),
            (0.0, 45.0, 0.0),
        ),
        (
            "fig_09_shield_cutaway",
            build_radiation_shield_subassembly(cutaway=True),
            "Step 9 — Davis 7714 Radiation Shield Cutaway with SHT45 + BMP390 Vertical Mount",
            (280.0, -380.0, 180.0),
            (-25.0, 0.0, 0.0),
        ),
        (
            "fig_11_mast_and_surge",
            build_weather_station(max_stage=3, include_cables=False),
            "Step 11 — White Aluminum J-Pipe Mast, ETH-SP-G2 Surge Protector & Enclosure Saddle",
            (820.0, 1050.0, 620.0),
            (0.0, 220.0, 350.0),
        ),
        (
            "fig_12_sensors_mounted",
            build_weather_station(max_stage=7, include_cables=False),
            "Step 12 — Enclosure, Davis 7714 Shield, Hydreon RG-15 & Davis 6410 Mounted on Mast",
            (920.0, 1150.0, 820.0),
            (0.0, 260.0, 490.0),
        ),
        (
            "fig_13_cabled_complete",
            build_weather_station(max_stage=8, include_cables=True),
            "Steps 13–15 — Complete Station with Outdoor Drip-Looped Cabling & Ground Bond",
            (920.0, 1150.0, 820.0),
            (0.0, 260.0, 490.0),
        ),
        (
            "fig_17_maintenance",
            build_weather_station(
                lid_open_deg=115.0, unmate_plugs_mm=35.0, unseat_esp32_mm=24.0, include_cables=False
            ),
            "Step 17 — Field Maintenance Mode (115° Open Lid, Unmated SP13 Plugs & Unseated ESP32)",
            (850.0, 1100.0, 760.0),
            (0.0, 280.0, 500.0),
        ),
    ]

    for key, shape, title, orig, look in jobs:
        out_p = FIG_DIR / f"{key}.png"
        _render_cad_figure(shape, out_p, title, origin=orig, look_at=look)
        figs[key] = out_p
    return figs


def write_assembly_manual() -> Path:
    """Compile the complete 17-step illustrated assembly manual."""
    manual_path = DOC_DIR / "assembly_manual.md"
    content = r"""# Sentinel Modular PoE Weather Station — Illustrated Assembly, Installation & Maintenance Manual

**Document Revision:** 1.0  
**Target Platform:** Sentinel Self-Hosted Home Automation (Local Ethernet, Single-Cable IEEE 802.3af PoE)  
**Design Climate:** Pennsylvania Four-Season Outdoor Operation (`-25 °C` to `+42 °C` ambient)  
**Synchronized References:**  
- [Complete Bill of Materials](../drawings/bill_of_materials.md)  
- [Physical Measurement Checklist](measurement_checklist.md)  
- [Engineering Drawings & 1:1 Printable Templates](../drawings/)  
- [Electrical Wiring Specification & KiCad Package](../electrical/wiring_specification.md)

> **CRITICAL SAFETY & RELIABILITY NOTICES**
> - **Do NOT claim an IP67/IP68 rating** for the modified Pelican 1050 after drilling cable entries without formal water-ingress testing.
> - **Preserve the factory TPE rubber liner perimeter lip 100%** — it is the sole watertight lid gasket.
> - **Ground the Ubiquiti `ETH-SP-G2` surge protector** to building earth ground (`<=14 AWG` copper, `<=40 cm`) per NEC 800.100 before connecting to indoor PoE switches.
> - **Conformal Coating Masking:** NEVER allow silicone conformal coating to enter the MEMS sensor ports on the SHT45 or BMP390.

---

## Lifecycle Step 1: Purchasing & Receiving Components

- **Required Components:** All active line items listed in [bill_of_materials.md](../drawings/bill_of_materials.md) (Items `1–20`, approx. `\$802.30 USD` complete with professional-grade Davis 6410, Davis 7714, and Hydreon RG-15).
- **Required Tools:** Packing list, ESD-safe workbench mat, digital scale.
- **Orientation / Dimensions:** Verify the Olimex board silkscreen reads **`ESP32-POE-ISO-IND`** (`-IND` industrial `-40 °C to +85 °C` variant, Rev. O preferred). Verify outdoor Ethernet cable is **100% solid bare copper 23 AWG** (NEVER copper-clad aluminum / CCA).
- **Instructions:**
  1. Unbox all purchased items onto an ESD-safe mat and reconcile quantities and MPNs against [bill_of_materials.md](../drawings/bill_of_materials.md).
  2. Order custom fabricated metal brackets (`FAB-03` mast saddle, `FAB-04` RG-15 standoff arm) from `exports/fab_*.step` (laser-cut 6061-T6 aluminum, optional white/clear anodize), order `FAB-02` Carrier PCB from `electrical/sentinel_weather_station.kicad_pcb`, and 3D-print `FAB-05` radiation shield mount (`exports/fab_shield_sensor_mount.stl`) in UV-resistant white ASA or PETG.
  3. Inspect the Pelican `1050-025-100` polycarbonate body and clear lid for shipping cracks and confirm the factory black TPE liner seats smoothly around the perimeter rim.
- **Warnings:** Do not discard the Davis 6410 U-bolt clamp or Davis 7714 mounting bracket — both are used natively on the `1.25 in (31.75 mm)` OD mast.
- **Inspection Criteria:** 100% BOM reconciliation; zero cracked polycarbonate housings; confirmed `-IND` industrial-temp controller.

---

## Lifecycle Step 2: Measuring & Verifying Components

- **Required Components:** Pelican 1050 (`Item 1`), ESP32-POE-ISO (`Item 3`), ETH-SP-G2 (`Item 6`), RG-15 (`Item 9`), Davis 6410 (`Item 10`), Davis 7714 (`Item 11`), J-Pipe Mast (`Item 12`).
- **Required Tools:** Digital vernier calipers (`±0.02 mm`), metric ruler, radius gauge set, thread pitch gauge.
- **Instructions:**
  1. Complete all 13 measurements (`MEAS-001` through `MEAS-013`) in [measurement_checklist.md](measurement_checklist.md).
  2. Confirm Pelican 1050 bottom polycarbonate wall thickness is `<= 3.2 mm` (must remain under Weipu SP13's `3.5 mm` max panel thickness once the rubber liner is relieved).
  3. Confirm J-pipe outer diameter is `31.75 mm ± 0.5 mm (1.25 in)` matching Davis 7714 (`1.00–1.25 in`) and Davis 6410 (`1.25–1.90 in`).
  4. If any measured dimension differs from `specifications/components.toml` by more than its listed tolerance, update `cad/specs.py` and re-run `.\.venv\Scripts\pytest.exe` and `drawings/generate_drawings.py` before cutting or drilling.
- **Inspection Criteria:** All 13 checkboxes in `measurement_checklist.md` recorded and within tolerance.

---

## Lifecycle Step 3: Bench-Testing Electronics

- **Required Components:** Olimex `ESP32-POE-ISO-IND`, Sentinel Carrier PCB (`FAB-02`), Adafruit `LTC4311` (`4756`), Adafruit `SHT45` (`5665`), Adafruit `BMP390` (`4816`), Hydreon `RG-15`, Davis `6410`, IEEE 802.3af PoE switch/injector, short patch cable, Micro-USB cable.
- **Required Tools:** Digital multimeter, ESD strap, soldering iron, flux, lead-free solder, workstation with serial terminal.
- **Instructions:**
  1. Solder all SMD/THT passives, `100 µF` polymer cap, `100 mA` PTC fuses (`F1`, `F2`), TVS diodes, `2× 1×10` female headers (`25.40 mm` pitch), and `3× 4-pin` JST-XH headers onto the Sentinel Carrier PCB (`FAB-02`).
  2. Continuity-check `+5V_ISO`, `+3V3_ISO`, and `GND` for zero shorts BEFORE plugging in the ESP32-POE-ISO.
  3. Plug the `ESP32-POE-ISO-IND` onto the Carrier PCB, apply IEEE 802.3af PoE, and verify `+5.0 V ± 0.2 V` on `EXT1 Pin 1` and `+3.30 V ± 0.05 V` on `EXT1 Pin 2`.
  4. Connect Micro-USB (safe simultaneously thanks to `3000 VDC` galvanic isolation) and verify:
     - Ethernet 100Base-TX link up & DHCP/static IP reachability;
     - I2C scan on `GPIO13/GPIO16` detects **`0x44` (`SHT45`)** and **`0x77` (`BMP390`)**;
     - UART1 (`9600 8N1` on `GPIO4/GPIO36`) receives valid response from `RG-15` when sending `R\n`;
     - Spinning Davis 6410 cups toggles `GPIO32` cleanly and rotating wind vane sweeps `GPIO33 (ADC1_CH5)` smoothly from `~0 V` to `~3.14 V`.
- **Warnings:** Never power the Hydreon RG-15 via `J2 Pin 8 (3.3 V)`; always feed `+5V_ISO` into `J2 Pin 2 (V+)`.
- **Inspection Criteria:** Total steady-state draw `< 200 mA` (`< 1.0 W`); all 4 sensor channels verified live on bench before enclosure assembly.

---

## Lifecycle Step 4: Fabricating the Black ABS Mounting Plate (`FAB-01`)

![Step 4 — Fabricated Matte Black ABS Mounting Plate](figures/fig_04_abs_plate.png)

- **Required Components:** `1/8 in (3.175 mm)` Matte Black ABS Sheet (`McMaster 8586K161`, `1 pc`).
- **Required Tools:** Printer, digital calipers, center punch, `3.2 mm (1/8 in)` & `5.3 mm (7/32 in)` plastic-point drill bits, scroll saw / coping saw / CNC router, deburring tool, 220-grit sandpaper.
- **Dimensions:** **`84.0 × 146.0 × 3.175 mm`** (`3.307 × 5.748 × 0.125 in`), `R11.0 mm` rounded corners; `4× Ø5.3 mm` M5 holes (`62.0 × 122.0 mm`); `4× Ø3.2 mm` M3 holes (`44.0 × 80.0 mm`, centered at `+10.0, +10.0 mm`, `>=11.1 mm` clear of M5 bolts); `2× 3.5 × 12.0 mm` cable-tie slots at `X = -30.0 mm`.
- **Instructions:**
  1. Print [05_template_abs_plate_1to1.pdf](../drawings/05_template_abs_plate_1to1.pdf) at **100% / Actual Size** (disable Fit-to-Page).
  2. Measure BOTH calibration bars with calipers — confirm **`100.0 ± 0.2 mm`** and **`4.000 ± 0.010 in`**.
  3. Spray-adhere or tape the verified template onto the matte side of the ABS sheet, center-punch all 8 holes and slot endpoints, drill holes cleanly at moderate RPM, cut outer contour & `R11` corners, and deburr all edges.
  4. Test-drop the finished plate into the Pelican 1050 base to verify `~4.5 mm` side clearance all around with the black TPE liner installed.
- **Inspection Criteria:** Scale bars verified before cutting; plate drops smoothly into Pelican 1050 without bowing the TPE rubber liner walls.

---

## Lifecycle Step 5: Preparing the Pelican 1050 Enclosure

- **Required Components:** Pelican `1050-025-100` (`Item 1`).
- **Required Tools:** Printed 1:1 template [04_template_pelican_drilling_1to1.pdf](../drawings/04_template_pelican_drilling_1to1.pdf), painter's tape, brad-point / step drill bit (`Ø5.3`, `Ø13.2`, `Ø16.3 mm`), hollow leather/gasket punches (`Ø14`, `Ø20`, `Ø24 mm`), deburring tool, IPA wipes.
- **Orientation:** Portrait — **hinge on LEFT (`-X`)**, **latch & factory ePTFE purge valve on RIGHT (`+X`)**, **cable entries on BOTTOM short wall (`-Z`)**.
- **Instructions:**
  1. Pull out the removable black TPE rubber liner completely and set it aside.
  2. Verify the `100.0 mm` calibration bar on [04_template_pelican_drilling_1to1.pdf](../drawings/04_template_pelican_drilling_1to1.pdf). Tape **Template A** onto the **bottom short exterior wall** and **Template B** onto the **rear exterior base wall**.
  3. Drill `1× Ø16.3 mm` (`P1 ETH`) and `3× Ø13.2 mm` (`P2 WIND`, `P3 RAIN`, `P4 SHIELD`) slowly using a step drill bit backed with scrap wood inside to prevent polycarbonate cracking.
  4. Drill `4× Ø5.3 mm` rear mounting holes (`62.0 × 122.0 mm`) on the rear flat base face.
  5. Reinsert the TPE rubber liner temporarily, mark the hole centers onto the rubber liner from the outside, remove the liner, and punch clean circular clearance reliefs: **`Ø24 mm`** at `P1`, **`Ø20 mm`** at `P2–P4`, and **`Ø14 mm`** at the 4 rear M5 floor holes.
- **Warnings:** NEVER cut within `8.5 mm` of the upper TPE liner perimeter O-ring sealing lip! Never use acetone or aggressive solvents on polycarbonate (causes stress crazing); clean only with isopropyl alcohol (IPA) or mild soap.
- **Inspection Criteria:** All 8 polycarbonate holes burr-free with zero stress whitening; rubber liner upper perimeter lip 100% unbroken; every internal locknut and M5 standoff seats squarely against bare polycarbonate.

---

## Lifecycle Step 6: Installing Internal Mounting Hardware

![Steps 5–8 — Pelican 1050 Internal Stack-Up](figures/fig_06_enclosure_exploded.png)

- **Required Components:** Machined Pelican 1050, Fabricated `FAB-03` Aluminum Mast Saddle + `1.5 mm` EPDM Pad, Fabricated `FAB-01` Black ABS Plate.
- **Relevant Fasteners:** `4× M5×16 mm` 316 SS button-head screws, `4× M5` bonded EPDM/316 SS sealing washers (`McMaster 94709A315`), `4× M5×10 mm` SS hex standoffs, `4× M5×8 mm` SS pan-head screws, `4× M3×8 mm` SS hex standoffs.
- **Required Tools:** `3 mm` & `2.5 mm` hex keys, `8 mm` & `5.5 mm` nut drivers, marine anti-seize.
- **Instructions:**
  1. Reinstall the relieved black TPE rubber liner into the Pelican 1050 base.
  2. Insert the `4× M5×16 mm` screws from the rear through the aluminum mast saddle (`FAB-03`), `1.5 mm` EPDM pad, **bonded EPDM sealing washers (EPDM face against Pelican rear polycarbonate)**, and rear PC wall.
  3. Thread the `4× M5×10 mm` internal hex standoffs onto the protruding M5 shanks inside the liner cutouts; tighten snugly until EPDM sealing washers compress `~25%` (`~1.8 N·m`, do not over-crush polycarbonate).
  4. Fasten the `4× M3×8 mm` standoffs onto the Black ABS mounting plate (`FAB-01`), then bolt the ABS plate onto the `4× M5` internal standoffs using `4× M5×8 mm` screws.
- **Inspection Criteria:** ABS plate rigid with zero play; EPDM sealing washers evenly compressed around all 4 rear bolts; factory top rubber lip lies completely flat in its channel.

---

## Lifecycle Step 7: Installing Electronics Inside Enclosure

- **Required Components:** Sentinel Carrier PCB (`FAB-02`), Adafruit `LTC4311` (`4756`), Olimex `ESP32-POE-ISO-IND` Rev. O.
- **Relevant Fasteners:** `4× M3×6 mm` SS screws, `3× M2×8.5 mm` nylon/SS support standoffs + `3× M2×4 mm` screws.
- **Instructions:**
  1. Apply thin silicone conformal coating (`MG Chemicals 422C`) to exposed copper/solder areas of the Carrier PCB (masking all female headers, JST-XH sockets, and mounting pads) and allow full cure.
  2. Mount the Carrier PCB onto the `4× M3×8 mm` standoffs on the ABS plate, oriented so the `ESP32` socket sits on the **RIGHT half** (`X_local = +22 mm`) and the 3 JST-XH sensor headers face the **LEFT/BOTTOM wiring channel**.
  3. Install the `3× M2` support standoffs at Rev. O coordinates `MH1–MH3`, plug the `ESP32-POE-ISO-IND` squarely into `J_EXT1`/`J_EXT2` with the **RJ45 MagJack pointing DOWN** (`-Z`) and **Micro-USB pointing LEFT** (`-X`), and secure lightly with the 3× M2 screws.
  4. Verify `>=35 mm` unobstructed straight-in Micro-USB plug clearance on the left side and `>=20 mm` clearance below the closed clear lid.
- **Inspection Criteria:** All 20 header pins fully seated; RJ45 jack aligned vertically within `±2 mm` above bottom `P1 ETH` hole; lid latches cleanly with zero contact.

---

## Lifecycle Step 8: Installing Cable Glands & Detachable Connectors

- **Required Components:** `1× LAPP SKINTOP ST-M M16` black gland (`53111210`) + M16 black locknut (`53119110`), `3× Weipu SP1312/S4` 4-pin panel receptacles with O-rings & rear nuts, pre-wired internal 4-pin JST-XH pigtails (`120 mm`, `22 AWG` stranded).
- **Required Tools:** `19 mm` & `16 mm` open-end wrenches, soldering iron, adhesive-lined heatshrink (`3.2 mm`), heat gun, weatherproof label maker (`WIND`, `RAIN`, `SHIELD`).
- **Instructions:**
  1. Solder color-coded `120 mm` JST-XH 4-pin pigtails onto the solder cups of the 3× `Weipu SP1312/S4` panel receptacles strictly following [wiring_specification.md](../electrical/wiring_specification.md), insulating every individual pin with adhesive-lined heatshrink.
  2. Install `LAPP SKINTOP M16` into `P1` (`X=+28, Y=22 mm`) with its exterior EPDM O-ring seated against bare PC; torque internal M16 locknut snugly against bare PC (`~2.5 N·m`).
  3. Install `Weipu SP1312/S4` receptacles into `P2` (`WIND`), `P3` (`RAIN`), and `P4` (`SHIELD`), seating each O-ring flat on the exterior bottom wall and tightening internal M13 nuts directly onto bare PC.
  4. Plug the 3 internal JST-XH pigtails into `J_WIND`, `J_RAIN`, and `J_SHIELD` on the Carrier PCB and dress excess slack cleanly along the left wiring channel using UV cable ties through the ABS plate slots.
- **Warnings:** Double-check pin numbering embossed on the Weipu SP13 inserts before soldering — Port 3 carries `+5V`!
- **Inspection Criteria:** Zero rotation of any gland/connector body by hand; continuity & polarity verified from Carrier PCB test points to external SP13 socket pins.

---

## Lifecycle Step 9: Assembling Modular Sensor Sub-Assemblies

![Step 9 — Davis 7714 Radiation Shield Cutaway](figures/fig_09_shield_cutaway.png)

- **Required Components:** Davis `7714` Radiation Shield, Fabricated `FAB-05` Shield Sensor Mount, Adafruit `SHT45` (`5665`) + `BMP390` (`4816`), Hydreon `RG-15`, Davis `6410`, `3× Weipu SP1310/P4I` cable plugs, `Alpha Wire 45224` 22/4 outdoor TPE cable (`0.80 m` + `0.90 m`).
- **Relevant Fasteners:** `4× M2.5×10 mm` nylon standoffs & screws, `2× M6×20 mm` 316 SS bolts/locknuts.
- **Instructions:**
  1. **Atmospheric Module (Davis 7714):** Mount `SHT45` (upper) and `BMP390` (lower) onto `FAB-05` using M2.5 nylon standoffs, interconnect with a short STEMMA QT cable, solder the `0.80 m` Alpha Wire `45224` cable to the lower breakout (`Red=+3V3, Blk=GND, Grn=SDA, Wht=SCL`), mask MEMS ports with Kapton tape, apply thin silicone conformal coat to exposed solder joints, remove tape, install `FAB-05` centered inside the Davis 7714 chamber, and terminate the free cable end in a labeled **`SHIELD`** `Weipu SP1310/P4I` plug (leave shield foil floating at sensor end).
  2. **Rain Module (Hydreon RG-15):** Open RG-15 bottom cover, pass `0.90 m` Alpha Wire `45224` through the integrated gland, crimp Molex KK 254 (`WM2004-ND`) onto `J2` (`Pin1=Blk/GND, Pin2=Red/+5V, Pin4=Wht/TX->ESP_RX, Pin5=Grn/RX<-ESP_TX`), seal cover tightly, and terminate the free end in a labeled **`RAIN`** `Weipu SP1310/P4I` plug.
  3. **Wind Module (Davis 6410):** Trim the factory 40 ft cable to **`1.20 m`** (unless deploying remotely per Configuration C), sleeve the gland entry zone with `6 mm` adhesive heatshrink to achieve `~5.0 mm` clamping OD, and terminate into a labeled **`WIND`** `Weipu SP1310/P4I` plug (`P1=Yel, P2=Red, P3=Blk, P4=Grn`).
- **Inspection Criteria:** Every Weipu SP1310 cable gland compression nut tightened smoothly around the outer jacket; pin-for-pin continuity verified against `wiring_specification.md`; MEMS vents completely clean and unblocked.

---

## Lifecycle Step 10: Integrated System Wiring & Pre-Deployment Bench Test

- **Required Components:** Assembled Pelican 1050 Hub + all 3 pre-terminated sensor modules + `1.0 m` outdoor Cat6 test lead + Ubiquiti `ETH-SP-G2`.
- **Instructions:**
  1. Mate all 3 labeled `Weipu SP13` plugs onto their matching bottom receptacles (`WIND` -> `P2`, `RAIN` -> `P3`, `SHIELD` -> `P4`) and screw coupling rings hand-tight until O-rings compress.
  2. Connect PoE via `ETH-SP-G2` -> Pelican 1050 and run a 30-minute continuous burn-in test logging temperature, relative humidity, barometric pressure, rain pulses (simulate with water spray bottle on RG-15 dome), wind speed (spin cups), and 8-compass-point wind vane readings.
  3. Verify `SHT45` temperature tracks a reference thermometer within `±0.3 °C` (confirming zero self-heating bias).
- **Inspection Criteria:** Zero I2C NACKs, zero UART framing errors, stable Ethernet link over 30-minute burn-in, enclosure internal temperature rise `< 3 °C` above ambient.

---

## Lifecycle Step 11: Assembling & Mounting the J-Pipe Mast & Surge Protector

![Step 11 — White Aluminum J-Pipe Mast & Surge Protector](figures/fig_11_mast_and_surge.png)

- **Required Components:** White `1.25 in (31.75 mm)` OD Aluminum J-Pipe Mast (`Item 12`), Ubiquiti `ETH-SP-G2` (`Item 6`), Fabricated `FAB-03` Mast Saddle (`Item 13`, attached to enclosure or pre-fitted), `3× 316 SS` `1.25 in` U-bolts (`Item 19`).
- **Relevant Fasteners:** `4× 5/16" × 3"` 316 SS lag screws + EPDM washers (for wood framing; use `3/8"` 316 SS masonry anchors for brick/concrete), exterior neutral-cure silicone sealant, `14 AWG` green copper grounding wire (`<=40 cm`).
- **Required Tools:** Stud finder, `7/32 in` pilot drill bit, `1/2 in` socket wrench, torpedo bubble level, caulk gun.
- **Instructions:**
  1. Select a **north- or east-facing** upper exterior wall location clear of dryer vents, HVAC exhausts, and roof overhangs (see siting notes in `compatibility_analysis.md`).
  2. Locate structural wall framing/studs, apply exterior silicone around each pilot hole, and lag-bolt the J-pipe wall base plate (`120 × 178 mm`) plumb using `4× 5/16" × 3"` 316 SS lag screws + EPDM washers.
  3. Level the vertical mast section (`Z = 70..985 mm`) strictly plumb in BOTH X and Y axes using a torpedo level and torque the J-pipe pivot lock bolt & locking pin firmly.
  4. Clamp the **Ubiquiti `ETH-SP-G2`** at `Z = 160 mm` (lower mast) with RJ45 ports facing **DOWN** and bond its `M5` ground lug via `<=14 AWG` copper wire (`<=40 cm`) directly to the building earth ground / grounded mast electrode.
- **Warnings:** Apply marine anti-seize on all stainless-to-stainless and stainless-to-aluminum threads to prevent galling and galvanic corrosion.
- **Inspection Criteria:** Mast plumb within `±0.5°`; zero wall movement under 25 lbf lateral tug test; `ETH-SP-G2` earth ground continuity verified (`< 1 Ω` to ground rod/bar).

---

## Lifecycle Step 12: Mounting the Enclosure & Sensor Modules

![Step 12 — Enclosure & All Sensors Mounted on Mast](figures/fig_12_sensors_mounted.png)

- **Required Components:** Assembled Pelican 1050 Hub, Davis `7714` Shield Module, Hydreon `RG-15` + `FAB-04` Standoff Arm, Davis `6410` Wind Assembly.
- **Required Tools:** `10 mm` deep socket wrench, torpedo level, compass / smartphone True-North app, marine anti-seize.
- **Vertical Placement Along Vertical Mast (`X = 0, Y = 320 mm`):**
  1. **Davis `7714` Radiation Shield (`Z = 305 mm`, Right offset `X = +135 mm`):** Clamp onto mast using its included `1.25 in` stainless U-bolts, positioning the plate stack to the **RIGHT (`+X`)** so it sits completely clear of the Pelican 1050's left-opening lid swing and below the enclosure thermal plume.
  2. **Pelican `1050` Hub (`Z = 520 mm`, Front of mast):** Attach the rear `FAB-03` aluminum saddle to the vertical mast using `2× 316 SS` `1.25 in` U-bolts at `Z = 464 mm` and `Z = 576 mm`. Swing the clear lid open `115°` to the left to verify completely unobstructed clearance.
  3. **Hydreon `RG-15` Rain Gauge (`Z = 735 mm`, Left offset `X = -125 mm`):** Clamp `FAB-04` standoff arm at `Z = 735 mm` extending LEFT (`-X`), bolt the `RG-15` level onto the `19.0 mm` strap end with `2× M6×20 mm` 316 SS bolts/locknuts, and confirm the optical dome is horizontal (`±2°`).
  4. **Davis `6410` Wind Assembly (`Z = 955 mm`, Mast top):** Slide the Davis 6410 clamp onto the top of the mast (`>=80 mm` clear above RG-15 dome), align the arm parallel to the wall (or True North — record exact compass azimuth offset for Sentinel firmware calibration), and tighten the stainless U-bolt evenly.
- **Inspection Criteria:** Pelican lid swings `>=115°` unobstructed; Davis 6410 cups spin freely with `>=70 mm` wall clearance in any orientation; RG-15 dome level and clear of overhead drip paths.

---

## Lifecycle Step 13: Routing External Cables & Drip Loops

![Steps 13–15 — Complete Cabled Station](figures/fig_13_cabled_complete.png)

- **Required Components:** Outdoor Shielded Cat6 CMX cable (`trueCABLE 6ES-OSP-BLK`), shielded RJ45 field plugs, `20×` UV-black Nylon 6/6 cable ties (`Panduit PLT2S-M0`).
- **Required Tools:** RJ45 shielded crimp tool, cable tester, flush-cut diagonal pliers, `19 mm` wrench.
- **Instructions:**
  1. Run outdoor shielded Cat6 from the indoor PoE switch through a sealed wall drip-loop into the `ETH-SP-G2` **IN** port.
  2. Route a second outdoor shielded Cat6 jumper from `ETH-SP-G2` **OUT** downward into a smooth **`>=55 mm` radius gravity drip loop**, then straight up through the Pelican 1050 bottom `LAPP SKINTOP M16` gland.
  3. Inside the open Pelican 1050, crimp a low-profile **shielded RJ45 T568B** plug onto the Cat6 cable (`~41 mm` vertical run), plug it straight into the downward-facing ESP32 RJ45 MagJack, and tighten the `M16` dome compression nut firmly around the `7.5 mm` LLDPE jacket.
  4. Route the 3 sensor cables (`WIND`, `RAIN`, `SHIELD`) neatly along the rear of the mast with `>=45 mm` radius gravity drip loops below the Pelican 1050 before mating each `Weipu SP13` plug.
  5. Secure cables to the mast every `150–200 mm` with UV-black cable ties (snug, never pinching Cat6 twisted pairs) and trim tie tails flush.
- **Inspection Criteria:** Every cable drops below its connector/gland entry before curving upward (true gravity drip loop); minimum bend radii respected (`>=55 mm` Cat6, `>=45 mm` 22/4 sensor cable).

---

## Lifecycle Step 14: Weather-Resistance Verification Testing

- **Required Tools:** Clean dry paper towel / moisture indicator strip, garden spray nozzle (gentle rain simulation — NOT high-pressure washer).
- **Instructions:**
  1. Visually inspect the Pelican 1050 perimeter TPE rubber liner for stray hairs, grit, or pinched wires, then snap the Xylex latch firmly closed.
  2. Place a dry tissue/moisture strip along the inside bottom floor below the `M16` gland and `Weipu SP13` nuts (visible right through the clear lid!).
  3. Perform a 10-minute downward & 45°-angled water spray test simulating wind-driven Pennsylvania rain across the enclosure, cable glands, connectors, and radiation shield.
  4. Wipe the exterior dry, unlatch the clear lid, and inspect the interior tissue, rear M5 standoff bases, and bottom gland locknuts for any trace of moisture.
- **Warnings:** Do NOT aim a pressure washer at the factory ePTFE purge valve or cable glands; do NOT claim an IP67/IP68 certification based on a spray check.
- **Inspection Criteria:** 100% bone-dry interior tissue; zero fogging or droplets on internal electronics; RG-15 reports active rain detection during spray test.

---

## Lifecycle Step 15: Final Installation & Mechanical Sign-Off

- **Instructions:**
  1. Perform a final torque check on all wall lag screws, mast pivot bolt, U-bolt locknuts (`enclosure`, `Davis 7714`, `RG-15`, `Davis 6410`, `ETH-SP-G2`), and cable gland dome nuts.
  2. Record the exact magnetic/true compass heading of the Davis 6410 arm (`azimuth_offset_deg`) and station elevation above sea level (`elevation_m` for sea-level pressure reduction in Sentinel).
  3. Snap the Pelican 1050 latch shut and optionally thread a small stainless padlock or UV zip-tie through the Pelican latch loop for tamper deterrence.
- **Inspection Criteria:** All exterior fasteners tight with anti-seize; compass offset & station elevation documented.

---

## Lifecycle Step 16: Commissioning with Sentinel

- **Instructions:**
  1. Enable IEEE 802.3af PoE on the indoor switch port and verify steady-state PoE power draw reported by the switch (`~1.0–1.5 W` at PSE including cable & DC-DC efficiency).
  2. Confirm the station acquires its static/DHCP local Ethernet address on the Sentinel VLAN (zero Wi-Fi, zero cloud dependencies).
  3. Verify live telemetry ingestion in Sentinel across all channels:
     - Air Temperature (`SHT45`, `°C` / `°F`) & Relative Humidity (`% RH`)
     - Station & Sea-Level Barometric Pressure (`BMP390`, `hPa` / `inHg`)
     - Precipitation Intensity & Accumulation (`RG-15`, `mm/h` & `mm`)
     - Wind Speed & Gust (`Davis 6410`, `m/s` / `mph`) & Wind Direction (`0–359°` True North calibrated)
  4. Verify SHT45 condensation-heater routine triggers safely without resetting the ESP32.
- **Inspection Criteria:** 24 hours of uninterrupted local Ethernet telemetry with plausible diurnal curves matching nearby NWS/ASOS station within siting expectations.

---

## Lifecycle Step 17: Maintenance & Independent Subsystem Replacement

![Step 17 — Field Maintenance Configuration](figures/fig_17_maintenance.png)

Every major subsystem is independently replaceable without permanent adhesives or soldering on the ladder:

| Subsystem | Service Interval | Field Replacement Procedure |
| :--- | :--- | :--- |
| **Olimex `ESP32-POE-ISO-IND`** | As needed | Disconnect PoE indoors; swing Pelican lid open `115°` left; unplug RJ45; remove 3× M2 screws; lift ESP32 straight out of `J_EXT1/J_EXT2` sockets; plug in pre-flashed spare. |
| **Davis `6410` Wind Assembly** | Annual bearing/cup check | Unscrew `WIND` (`P2`) Weipu SP13 plug, cut mast cable ties, loosen 1× U-bolt, swap assembly (or replace Davis `7345.067` anemometer cartridge). |
| **Hydreon `RG-15` Optical Lens** | Semi-annual lens wipe | Wipe optical dome gently with soft microfiber + distilled water (no abrasives). To replace, unscrew `RAIN` (`P3`) SP13 plug and remove 2× M6 bolts. |
| **Davis `7714` Shield & `SHT45`/`BMP390`** | Annual wash / wasp check | Unscrew `SHIELD` (`P4`) SP13 plug; wash white plates with mild soap to preserve solar reflectivity; slide `FAB-05` mount down to swap STEMMA QT sensor breakouts in seconds. |
| **Pelican `1050` TPE Liner Seal** | Annual inspection | Inspect upper perimeter rubber rim for compression set, cracking, or debris; wipe clean with damp cloth (never petroleum grease on TPE). Replace Pelican `1052` liner if worn. |
| **Ubiquiti `ETH-SP-G2` Surge** | After nearby lightning | Inspect ground bond and swap `ETH-SP-G2` inline if Ethernet link degrades after a storm event. |
"""
    manual_path.write_text(content, encoding="utf-8")
    return manual_path


if __name__ == "__main__":
    figs = generate_manual_figures()
    manual = write_assembly_manual()
    print(f"Generated {len(figs)} CAD manual figures in {FIG_DIR}")
    print(f"Generated assembly manual: {manual} ({manual.stat().st_size / 1024:.1f} KB)")

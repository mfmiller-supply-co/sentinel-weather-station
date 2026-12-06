# Hardware Receiving & Physical Measurement Checklist

> **Engineering Rule:** Never drill the Pelican 1050, cut the Black ABS mounting plate, or fabricate mast brackets until every item below is measured with calibrated calipers on the received parts and recorded back into [measurement_checklist.toml](file:///c:/Users/mattm/Projects/sentinel/specifications/measurement_checklist.toml) and [components.toml](file:///c:/Users/mattm/Projects/sentinel/specifications/components.toml).

## Required Inspection Tools
- Digital vernier calipers (`0–150 mm`, `±0.02 mm`)
- Metric steel rule / tape (`0–500 mm`)
- Fillet / radius gauge set (`R2–R20 mm`)
- Metric & imperial thread pitch gauge
- Digital scale (`0–2000 g`)

## Checklist

| ID | Component | Feature to Measure | Preliminary Value (mm) | Critical Downstream Impact | Measured (mm) | Pass |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `MEAS-001` | Pelican 1050 | Bottom short wall PC thickness | `2.8` | Weipu SP13 max panel thickness (`3.5 mm`) & M16 nut engagement | | [ ] |
| `MEAS-002` | Pelican 1050 | Rear wall thickness & molded rib layout | `2.8` | Rear mast saddle seating & EPDM sealing washer contact | | [ ] |
| `MEAS-003` | Pelican 1050 | Removable TPE liner floor & wall thickness | `2.5` | Usable interior clearance & liner relief cutout size | | [ ] |
| `MEAS-004` | Pelican 1050 | Usable interior `L × W` (liner in) & corner radius | `160.3 × 93.5, R10` | Fabricated Black ABS plate outer contour | | [ ] |
| `MEAS-005` | Pelican 1050 | Bottom short wall exterior flat area (`W × H`) | `90.0 × 38.0` | Gland + 3× SP13 drilling template clearance from lid seam | | [ ] |
| `MEAS-006` | Pelican 1050 | Factory purge valve position & interior protrusion | Under latch | Zero obstruction to ePTFE membrane | | [ ] |
| `MEAS-007` | ESP32-POE-ISO-IND | Exact rev, PCB `L × W`, header pitch, max Z height | `98.0 × 28.0 × 19.0` | Carrier PCB socket layout & clear lid Z clearance | | [ ] |
| `MEAS-008` | ESP32-POE-ISO-IND | RJ45 overhang + inserted shielded RJ45 plug length | `35.0` | Portrait vertical fit above bottom M16 gland | | [ ] |
| `MEAS-009` | Hydreon RG-15 | Housing envelope, lens radius, arm thickness, gland pos | `121 × 71 × 56` | Custom RG-15 aluminum standoff bracket | | [ ] |
| `MEAS-010` | Davis 6410 | Cup swept diameter, vane length, mast clamp details | `381 × 457`, sweep `~165` | Rotational clearance from mast/sensors/wall | | [ ] |
| `MEAS-011` | Davis 7714 | Outer plate OD, total height, chamber & bracket offset | `OD ~203, H ~330` | Internal T/H/P sensor bracket & vertical mast spacing | | [ ] |
| `MEAS-012` | J-Pipe Mast | Tube OD, wall thickness, bend radius, wall base holes | `OD 31.75` (or `38.1`) | U-bolt fit across all brackets & wall lag template | | [ ] |
| `MEAS-013` | Ubiquiti ETH-SP-G2 | Mounting slot, M5 ground boss, bottom RJ45 clearance | `91 × 61 × 32.5` | External mast/wall placement & Cat6 bend radius | | [ ] |

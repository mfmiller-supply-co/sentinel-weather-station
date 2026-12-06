# Phase 1 Engineering Feasibility & Compatibility Analysis

**Project:** Sentinel Modular PoE Weather Station  
**Revision:** 0.1.0 (Phase 1 — Pre-Geometry Gate)  
**Target Climate:** Pennsylvania, USA (`-25 °C` to `+42 °C` ambient, freeze-thaw, snow/ice, summer UV, 100% RH)

This document establishes electrical, mechanical, environmental, and meteorological compatibility across every preliminary component before committing to Phase 2 final geometry.

---

## 1. Executive Summary of Compatibility Findings

| Area | Preliminary Component | Compatibility Result | Engineering Action / Decision |
| :--- | :--- | :--- | :--- |
| **Power & PoE** | Olimex `ESP32-POE-ISO-IND` + RG-15 + BME280/SHT45 + Davis 6410 | **PASS** (~0.8 W steady-state vs 2.0 W isolated rail limit) | Disable Wi-Fi/BLE in firmware; add 100 mA PTC polyfuse & 100 µF bulk cap on carrier PCB |
| **Controller Mounting** | Olimex `ESP32-POE-ISO-IND` (Rev. O) | **VERIFIED FROM KICAD** (`28.00 × 98.15 mm`, 3× `Ø2.20 mm` M2 holes + `EXT1/EXT2` `25.40 mm` pitch; Micro-USB on **left long edge**) | Socket into custom **Sentinel Carrier PCB** (`112 × 54 mm`, 4× M3 standoffs) with 3× M2 support standoffs & `>=35 mm` left-edge USB plug clearance |
| **GPIO Allocation** | ESP32-WROOM-32 + LAN8710A PHY | **PASS** (zero boot/strapping/PHY/SD conflicts) | I2C (`GPIO13/16`), UART1 (`GPIO4/36`), Wind Speed (`GPIO32`), Wind Dir (`GPIO33 / ADC1_CH5`) |
| **Rain Gauge Interface** | Hydreon `RG-15` | **PASS** (5 V power, native 3.3 V UART on J2 Pins 4 & 5) | No level shifter needed; add 470 Ω series resistors + 3.3 V TVS ESD protection; document no-snow limitation |
| **Atmospheric Sensor** | Adafruit `BME280` (PID 2652) | **CONDITIONAL PASS** (electrically OK; outdoor RH drift risk) | **DEC-01:** Keep BME280 compatible footprint (`25.4 × 17.8 mm` STEMMA QT) but strongly recommend **SHT45 (PID 5665) + BMP390 (PID 4816)** + **LTC4311** I2C active terminator |
| **Wind Sensor** | Unspecified preliminary | **RESOLVED** -> **Davis Instruments `6410`** | Selected over hobbyist SparkFun SEN-15901 for sealed SS bearings, 200 mph rating, UV-ABS/aluminum durability |
| **Enclosure Layout** | Pelican `1050-025-100` (`160.3 × 93.5 × 69.9 mm` interior) | **TIGHT PASS** (portrait orientation required) | Hinge/latch occupy long sides; bottom short wall (`93.5 mm`) holds 1× M16 + 3× Weipu SP13 (`80.5 mm` sum -> stagger in Z or evaluate Pelican 1060 in **DEC-05**) |
| **Enclosure Seal & Liner** | Pelican 1050 TPE Liner | **CRITICAL CONSTRAINT** (liner rim IS the lid O-ring) | Never disturb top perimeter lip; relieve rubber liner around inner gland/connector locknuts so nuts seat against bare `~2.8 mm` PC wall (`<= 3.5 mm` max for Weipu SP13) |
| **Internal Plate & Mast Attachment** | Bondable bosses vs mechanical retention | **DEC-02** | Recommend 4× M5 316 SS rear bolts with bonded EPDM sealing washers clamping external aluminum mast bracket + internal plate (eliminates adhesive freeze-thaw risk) |
| **Hydrophobic Vent** | Extra vent vs Pelican built-in valve | **DEC-04** | Pelican 1050 already includes a factory oleophobic ePTFE purge valve under the latch; optional bottom M12 `Amphenol LTW VENT-PS1NBK-N8001` adds downward-facing breathing |
| **Mast Compatibility** | White Aluminum J-Pipe | **CRITICAL CONSTRAINT (DEC-03)** | **1.25 in (31.75 mm) OD** is the exact intersection fitting BOTH Davis 7714 (`1.00–1.25"`) and Davis 6410 (`1.25–1.90"`). Proxicast aluminum J-Max (`ANT-800-JP2`) is `1.50"` silver (needs white powder coat + 1.5" U-bolts for 7714 or SRS100LX shield) |
| **Ethernet Surge Protection** | Outdoor PoE Surge | **RESOLVED** -> **Ubiquiti `ETH-SP-G2`** | Must mount **externally** (not inside Pelican 1050) with `<=16 AWG` copper ground bond `<=40 cm` to earth/mast ground |

---

## 2. Electrical Compatibility & Power Budget

### 2.1 PoE Isolation & Power Rail Architecture
The **Olimex ESP32-POE-ISO-IND** implements IEEE 802.3af Power over Ethernet (37–57 VDC input) through a **3000 VDC galvanic isolation barrier** (isolated 2 W 5 V DC-DC converter).

- **Available Isolated `+5V` Rail (`EXT1 Pin 1`):** `400 mA max` (`2.0 W` total shared across the entire board and peripherals).
- **Available Regulated `+3.3V` Rail (`EXT1 Pin 2` / `UEXT Pin 1`):** `330 mA max` (fed from the isolated `+5V` rail via onboard LDO).

### 2.2 Component Power Budget (Wired Ethernet Active, Wi-Fi/BLE Disabled)

| Subsystem | Rail | Idle Current (mA) | Active / Peak Current (mA) | Typical Power (mW) |
| :--- | :---: | :---: | :---: | :---: |
| ESP32-WROOM-32 (160/240 MHz, Wi-Fi/BLE OFF) | 3.3 V | 65.0 | 110.0 | 300 |
| LAN8710A 100Base-TX Ethernet PHY | 3.3 V | 45.0 | 60.0 | 180 |
| Hydreon RG-15 Optical Rain Gauge (`J2 Pin 2`) | 5.0 V | 0.11 | 4.0 | 20 |
| Atmospheric Sensor: BME280 *(or SHT45 + BMP390)* | 3.3 V | 0.01 *(0.5)* | 0.7 *(60.0 heater 0.1s pulse)* | 3 *(peak 200 mW transient)* |
| Adafruit LTC4311 I2C Active Terminator | 3.3 V | 0.3 | 3.0 | 10 |
| Davis 6410 Wind Speed (10 kΩ pull-up) + Vane (20 kΩ pot) | 3.3 V | 0.17 | 0.50 | 2 |
| Carrier PCB Misc / Status LED (optional, off in production) | 3.3 V | 0.0 | 2.0 | 0 |
| **Total Steady-State Load** | **5 V Equiv** | **~111 mA** | **~180 mA (~240 mA w/ SHT45 heater)** | **~0.55–0.90 W** |
| **Isolated 5 V DC-DC Capacity** | **5.0 V** | **400 mA** | **400 mA** | **2.00 W** |
| **Power Headroom** | — | **72%** | **55% (40% during 0.1s SHT45 heater)** | **>50% continuous margin** |

**Conclusion:** No external PoE splitter or secondary DC-DC converter is required. A `100 µF` low-ESR bulk capacitor and `100 mA` PTC resettable polyfuses on the external `+5V` (RG-15) and `+3.3V` (Shield/Wind) sensor feeds prevent an outdoor cable short from browning out the ESP32 controller.

### 2.3 GPIO Allocation & Conflict Verification (`ESP32-POE-ISO-IND` WROOM-32)

| ESP32 Pin | Header Pin | Assignment | Direction | Conflict Check |
| :--- | :--- | :--- | :---: | :--- |
| `GPIO12, 17, 18, 19, 21, 22, 23, 25, 26, 27` | Hardwired | LAN8710A RMII / SMI / PHY Power | System | Reserved exclusively for Ethernet |
| `GPIO0, GPIO1, GPIO3` | `EXT1 5, 6, 8` | Boot strap + USB-UART0 (CH340) | System | Reserved for flashing & debug console |
| `GPIO34, GPIO35, GPIO39` | `EXT2 4, 3, 1` | Onboard User Button, Bat Sense, 5V Sense | System | Reserved (do not connect external sensors) |
| **`GPIO13`** | `EXT2 10 / UEXT 6` | **I2C SDA** (Radiation Shield Sensor + LTC4311) | Bidir | Clean (not used by PHY/SD/boot) |
| **`GPIO16`** | `EXT2 7 / UEXT 5` | **I2C SCL** (Radiation Shield Sensor + LTC4311) | Bidir | Clean on WROOM-32 (`ESP32-POE-ISO-IND`) |
| **`GPIO4`** | `EXT1 9 / UEXT 3` | **UART1 TX** -> Hydreon RG-15 `J2 Pin 5 (RX)` | Output | Clean (470 Ω series + 3.3 V TVS) |
| **`GPIO36`** | `EXT2 2 / UEXT 4` | **UART1 RX** <- Hydreon RG-15 `J2 Pin 4 (TX)` | Input-only | Ideal match (input-only pin for UART RX) |
| **`GPIO32`** | `EXT2 6` | **Wind Speed Pulse** <- Davis 6410 Black (Reed) | Input | Clean (10 kΩ pull-up + 10 kΩ/100 nF RC debounce, τ = 1 ms) |
| **`GPIO33`** | `EXT2 5` | **Wind Direction** <- Davis 6410 Green (Wiper, `ADC1_CH5`) | Analog In | Clean `ADC1` channel (1 kΩ top protection + 100 nF LPF) |
| `GPIO5` | `EXT1 10 / UEXT 10` | Spare / Optional RG-15 `J2 Pin 3` Pulse Backup | Spare | Free |
| `GPIO2, GPIO14, GPIO15` | `EXT1/2` | Unassigned (microSD shared / strapping) | Unused | Keep microSD slot unpopulated |

### 2.4 Sensor Signal Conditioning & Outdoor Cable Integrity
1. **I2C to Radiation Shield (~0.7–1.0 m shielded 22/4 cable):**
   - Standard I2C limit is `400 pF`. Shielded 4-conductor 22 AWG cable adds ~80–120 pF/m, plus ESD diode capacitance (~15 pF) and connector capacitance.
   - Adding an **Adafruit LTC4311** active rise-time accelerator (`4000 pF` capability) inside the enclosure + `4.7 kΩ` pull-ups + running I2C at `50–100 kHz` guarantees clean square edges and high noise immunity.
   - Twist or pair `SDA` with `GND` and `SCL` with `3.3V`, and terminate the cable foil drain wire to the enclosure ground/shield reference at the controller end only (single-ended shield grounding prevents ground loops).
2. **Hydreon RG-15 UART (~0.8–1.0 m shielded 22/4 cable):**
   - Powered from isolated `+5V` (RG-15 accepts `5–35 VDC` with onboard regulator & 50 V reverse-polarity/surge protection). **Do NOT power via J2 Pin 8 (3.3 V)** per Hydreon warning against supply ripple causing false triggers.
   - `J2 Pin 4 (TX)` and `J2 Pin 5 (RX)` operate at native **3.3 V TTL logic** at `9600 bps`. At 9600 bps over 1 m shielded cable, signal integrity is rock-solid with `470 Ω` series resistors + bidirectional 3.3 V TVS diodes.
3. **Davis 6410 Anemometer & Wind Vane (~1.0–1.2 m trimmed factory 26/4 cable):**
   - **Reed switch debounce:** Maximum wind speed `200 mph` produces `200 / 2.25 = 88.9 Hz` (`11.25 ms` period). A `10 kΩ` pull-up + `10 kΩ` series + `100 nF` filter gives `τ = 1.0 ms` (cleanly suppresses mechanical reed bounce while passing >200 mph gusts without attenuation).
   - **Potentiometer ADC1 accuracy:** Supply `3.3 V` to the Yellow wire through a `1 kΩ` current-limiting resistor (limits short-circuit fault current to `3.3 mA`, introducing a fixed, linear `4.8%` full-scale voltage drop easily calibrated in Rust firmware). Note that ESP32's internal 12-bit ADC has nonlinearity near 0 V and 3.3 V; firmware should apply factory eFuse two-point calibration (`esp_adc_cal`) or an optional I2C `ADS1115` 16-bit ADC can be added on the carrier PCB if `<1°` accuracy is desired.

---

## 3. Mechanical Compatibility & Spatial Packaging

### 3.1 Pelican 1050 Orientation & Envelope Stack-Up
- **Interior Dimensions:** `160.3 mm (L) × 93.5 mm (W) × 69.9 mm (D)` (`49.3 mm` base + `17.5 mm` lid).
- **Structural Obstructions:** One `202.9 mm` long wall carries the hinge; the opposite `202.9 mm` long wall carries the latch, carabiner loop, and factory oleophobic ePTFE purge valve.
- **Required Mounting Orientation:** **Portrait** (hinge on left, latch/purge valve on right, unobstructed `93.5 mm` short wall facing **DOWN**). This puts all cable glands and connectors on the bottom face for natural gravity drip-loop protection and lets the clear lid swing open sideways like a NEMA cabinet door.
- **Vertical Length Stack-Up (Portrait `160.3 mm` axis):**
  - Bottom `Lapp SKINTOP M16` internal locknut height: `~10 mm`
  - Straight Cat6 transition + low-profile shielded RJ45 plug into downward-facing ESP32 `LPJ4112CNL` RJ45 jack: `~35 mm` (zero sharp bend required!)
  - `ESP32-POE-ISO-IND` Rev. O PCB length (verified from KiCad `Edge.Cuts`): `98.15 mm`
  - **Total occupied height:** `10 + 35 + 98.15 = 143.15 mm <= 160.3 mm` -> **`~17.15 mm` top clearance**!
  - **Micro-USB Side Clearance (Verified from Rev. O KiCad):** `USB-UART1` sits on the **left long edge** (`X=0`, `Y=62.65 mm`, facing left). Positioning the `28.00 mm` wide ESP32 slightly right-of-center inside the `93.5 mm` enclosure width provides `>=35 mm` of unobstructed straight-in Micro-USB cable access when the lid is swung open!
- **Bottom Wall Width Stack-Up (`93.5 mm` interior flat width):**
  - 1× `Lapp SKINTOP M16` locknut across corners: `22.0 mm`
  - 3× `Weipu SP1312/S4` panel receptacle flanges (`19.5 mm` OD each): `58.5 mm`
  - **Combined diameter sum:** `80.5 mm` inside `93.5 mm` width -> only `13.0 mm` total remaining across 5 clearances (`~2.6 mm` edge-to-edge if strictly inline!).
  - **Mitigation:** Slightly stagger connector centerlines along the `49.3 mm` base depth (e.g., `±6 mm` Z-stagger) to restore comfortable socket/wrench clearance, OR evaluate upgrading to a Pelican 1060 (`108 mm` width) under **DEC-05**.

### 3.2 Preserving the Pelican 1050 Sealing Mechanism
- The removable black TPE rubber liner folds over the entire top perimeter of the base and **acts as the lid O-ring gasket**.
- **Rule 1:** The upper perimeter lip of the rubber liner MUST remain 100% continuous and unmodified.
- **Rule 2:** At every bottom-wall penetration (`M16` gland and `3× Weipu SP13`), punch/cut a clean circular clearance relief in the removable TPE rubber liner (`~24 mm` for M16, `~20 mm` for SP13) so the internal locknut clamps **directly against bare rigid polycarbonate (~2.8 mm)**. This satisfies Weipu SP13's `3.5 mm` max panel thickness AND prevents rubber cold-flow nut loosening.
- **Rule 3:** Do NOT claim an IP67/IP68 rating for the modified enclosure unless validated by post-assembly ingress testing.

### 3.3 Mast Diameter Compatibility Matrix
| Component | Supported Mast OD | Notes |
| :--- | :---: | :--- |
| **Davis 7714 Radiation Shield** | `25.4 – 31.75 mm` (`1.00" – 1.25"`) | Included U-bolts max out at `1.25"` OD |
| **Ambient Weather SRS100LX Shield** | `25.4 – 38.10 mm` (`1.00" – 1.50"`) | Budget alternative; wider mast range |
| **Davis 6410 Wind Sensor** | `31.75 – 48.26 mm` (`1.25" – 1.90"`) | Included U-bolts start at `1.25"` OD |
| **Sentinel Custom Mast Brackets** | Parametric (`31.75 mm` or `38.1 mm`) | Matches selected mast OD via 316 SS U-bolts |
| **Compatibility Sweet Spot** | **`31.75 mm` (`1.25"` OD)** | **Exact single diameter fitting ALL components without adapters** |

---

## 4. Environmental & Reliability Analysis (Pennsylvania Climate)

1. **Thermal Management:**
   - Electronics dissipation is `<1.0 W` — negligible self-heating inside the enclosure, which is actually beneficial in winter (slightly lowers internal relative humidity above dew point) and negligible in summer.
   - **Solar Heating Risk:** The transparent polycarbonate lid creates a greenhouse effect in direct summer sun (`+15 to +25 °C` above ambient -> up to `~65 °C` inside on a `40 °C` day). All selected internal components (`ESP32-POE-ISO-IND`, `LTC4311`, `Weipu SP13`, `SKINTOP`) are rated to **`+85 °C`**.
   - **Cold Snap Risk:** All electronics, sensors, connectors, and cables are rated to **`-40 °C`**. The Pelican 1050 is rated to **`-24 °C (-10 °F)`** and standard ABS to **`-20 °C`** (polycarbonate and ABS retain static strength below `-24 °C` but have reduced impact toughness — avoid dropping or unlatching with force during sub-zero cold snaps).
2. **Condensation & Pressure Equalization:**
   - Diurnal temperature swings (`±20 °C`) create pressure differentials that pull moist air past cable seals if unvented.
   - Pelican 1050's integrated oleophobic ePTFE purge valve (and optional bottom `Amphenol LTW VENT-PS1NBK-N8001` breather) equalizes pressure continuously without letting liquid water enter.
   - Apply **silicone conformal coating** (e.g., MG Chemicals 422C) to the Carrier PCB and atmospheric sensor PCB traces/solder joints — **strictly masking** connectors, headers, and MEMS sensor ports!
3. **UV Exposure & Corrosion:**
   - All exterior cables (`trueCABLE LLDPE`, `Alpha Wire Xtra-Guard 4 TPE`), glands (`LAPP RAL 9005 black PA66`), connectors (`Weipu SP13`), radiation shield, wind sensor, and rain gauge are UV-stabilized.
   - **Galvanic Corrosion Prevention:** Use **316 stainless steel** exterior fasteners with **nickel/marine anti-seize** and nylon/EPDM isolation washers wherever stainless hardware touches the aluminum J-pipe or aluminum brackets.
4. **Wind Loading:**
   - Projected area of Pelican 1050 + Davis 7714 + RG-15 + Davis 6410 is `<0.10 m²`. At `85 mph (38 m/s)` gust (`q ≈ 885 Pa`, `Cd ≈ 1.2`), total horizontal wind drag is `~106 N (~24 lbf)`. With a `0.30 m` J-pipe wall standoff, bending moment at the wall base plate is `~32 N·m` — easily carried by a 4-bolt `5/16"` stainless lag screw mounting base into structural wood framing/studs.
5. **Freezing Precipitation:**
   - Cup anemometer and vane may temporarily freeze during ice storms; sealed stainless bearings recover upon thaw without permanent damage.
   - Hydreon RG-15 will not accurately measure snow/sleet accumulation while frozen (documented operational limitation of unheated IEEE 802.3af PoE stations).
6. **Electrical Isolation & Surge Protection:**
   - Two-stage protection: (1) External **Ubiquiti `ETH-SP-G2`** on grounded mast/building entry shunts induced surges to earth via `<=16 AWG` copper ground wire; (2) Onboard **3000 VDC galvanic isolation** on `ESP32-POE-ISO-IND` protects the controller logic and connected USB debugging laptop; (3) Carrier PCB **TVS diodes + PTC fuses** protect ESP32 GPIOs from ESD on external sensor leads.

---

## 5. Meteorological Siting Limitations & Optional Configurations

Mounting a weather station on a residential wall via a compact J-pipe prioritizes clean aesthetics, serviceability, and easy cable routing, with known meteorological trade-offs (per WMO / NOAA CWOP siting guidelines):

- **Wind Shadows & Turbulence:** Building walls and rooflines deflect wind and create eddies, under-reporting wind speeds and distorting wind direction when wind blows across the structure.
- **Thermal Radiation from Siding:** Sun-heated residential siding (especially south/west walls) radiates infrared heat and warm convective plumes into a nearby radiation shield, biasing afternoon temperatures high by `0.5–2.0 °C`.
- **Rain Shadowing:** Roof eaves/overhangs block angled wind-driven rain if the J-pipe does not clear the overhang.

### Recommended Siting & Optional Upgrades (Documented in Phase 2 & 6)
1. **Wall-Mount Best Practices (Baseline J-Pipe):** Mount on a **north- or east-facing** upper gable wall, extending clear of roof eaves/gutters (`>=300 mm` standoff), with the wind sensor positioned highest at the top of the mast and the radiation shield mounted below/clear of exhaust vents and dryer ducts.
2. **Optional Configuration B — Elevated Roofline Extension:** Add a `35 in` (`890 mm`) `1.25 in OD` swedged aluminum extension mast (`Ambient Weather EZ-125-35M` or equivalent) to lift the Davis 6410 wind sensor `>=1.5 m` above the roof ridge.
3. **Optional Configuration C — Detached Sensor Remote Mount:** Because all 3 sensor ports use standardized weatherproof **Weipu SP13** connectors, the anemometer (up to `12 m` factory cable) or radiation shield (up to `10 m` with LTC4311) can be relocated independently to a freestanding lawn pole while keeping the PoE Pelican 1050 hub on the wall.

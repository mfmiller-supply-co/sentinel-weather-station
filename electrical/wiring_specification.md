# Phase 4 Electrical Engineering & Wiring Specification

**Project:** Sentinel Modular PoE Weather Station  
**Revision:** 1.0  
**KiCad Design Package:** [sentinel_weather_station.kicad_pro](file:///c:/Users/mattm/Projects/sentinel/electrical/sentinel_weather_station.kicad_pro), [sentinel_weather_station.kicad_sch](file:///c:/Users/mattm/Projects/sentinel/electrical/sentinel_weather_station.kicad_sch), [sentinel_weather_station.kicad_pcb](file:///c:/Users/mattm/Projects/sentinel/electrical/sentinel_weather_station.kicad_pcb)  
**Wiring Diagrams:** [wiring_diagram.svg](file:///c:/Users/mattm/Projects/sentinel/electrical/wiring_diagram.svg) | [wiring_diagram.pdf](file:///c:/Users/mattm/Projects/sentinel/electrical/wiring_diagram.pdf)

---

## 1. Power & Isolation Architecture
- **Single-Cable Input:** IEEE 802.3af PoE (`48 VDC` nominal, `37–57 VDC` operating) over **trueCABLE Cat6 Outdoor Shielded (F/UTP) CMX** (`23 AWG` solid bare copper, UV LLDPE black jacket, `7.5 mm` OD).
- **Stage 1 Protection (External Mast):** **Ubiquiti `ETH-SP-G2`** mounted vertically below the Pelican 1050 (ports facing downward), bonded to building earth ground with `<=14 AWG` copper ground wire (`<=40 cm` lead length per NEC 800.100).
- **Stage 2 Isolation (Enclosure):** **Olimex `ESP32-POE-ISO-IND` Rev. O** provides `3000 VDC` galvanic isolation via TI `TPS2378DDAR` PoE PD + Mornsun `F0505S-2WR2` (`2.0 W`, `+5V @ 400 mA` max isolated output).
- **Steady-State Power Budget:** `~165 mA` (`~0.83 W`) with 100Base-TX Ethernet active and Wi-Fi/BLE disabled in firmware — **>55% continuous power headroom**.

---

## 2. Complete Connector Pinout Tables (Weipu SP13 4-Pin IP68)

All three external sensors attach via identical, weatherproof, field-detachable **Weipu `SP1312/S4` (panel female)** + **`SP1310/P4I` (cable male)** connectors so any sensor module can be replaced on the ladder in under 2 minutes without opening the Pelican 1050.

> **Keying Safety:** Label each exterior collar with weatherproof laser-etched/heatshrink tags (`WIND`, `RAIN`, `SHIELD`) and color-coded silicone bands so plugs are never cross-mated (Port 3 carries `+5V` while Ports 2 & 4 carry `+3.3V`).

### Port 1 — PoE Ethernet (`LAPP SKINTOP ST-M M16`, `53111210`)
- Pass raw `7.5 mm` outdoor shielded Cat6 through `M16` gland; crimp **shielded RJ45 T568B** plug inside enclosure (`~41 mm` straight entry into downward-facing `LPJ4112CNL` MagJack).
- Bond Cat6 foil drain wire to the **shielded RJ45 shell** at the `ETH-SP-G2` / switch end; insulate shield cleanly at the ESP32 end if earth potential differs, or follow Ubiquiti shielded ground-plane bonding guidelines.

### Port 2 — Wind Speed & Direction (`J_WIND` -> Davis Instruments `6410`)
- **Cable:** Factory Davis 6410 `26 AWG` 4-conductor black UV cable trimmed to **`1.20 m`** (sleeve cable with `6 mm` adhesive heatshrink inside Weipu SP1310 strain nut so clamping OD reaches `~5.0 mm`).

| SP13 Pin | Carrier Net | Davis 6410 Wire Color | ESP32 GPIO | Carrier Signal Conditioning |
| :---: | :--- | :--- | :--- | :--- |
| **1** | `WIND_3V3_REF` | **Yellow** (`+V` Pot Ref) | `+3V3` via `R3` | `1.0 kΩ` 1% series short-circuit limiter |
| **2** | `GND` | **Red** (Common) | `GND` | Common isolated ground |
| **3** | `WIND_SPD_IN` | **Black** (Reed Switch) | **`GPIO32`** (`EXT2-6`) | `10 kΩ` pull-up + `10 kΩ` / `100 nF` RC debounce (`τ = 1.0 ms`) + `PESD3V3S1UB` TVS |
| **4** | `WIND_DIR_ADC` | **Green** (Pot Wiper) | **`GPIO33`** (`EXT2-5`, `ADC1_CH5`) | `100 nF` C0G/X7R LPF to GND + `PESD3V3S1UB` TVS |

### Port 3 — Optical Rain Gauge (`J_RAIN` -> Hydreon `RG-15`)
- **Cable:** **Alpha Wire `45224`** (`22 AWG` 4-conductor foil-shielded UV black TPE, `5.6 mm` OD), length **`0.90 m`**. Terminate inside RG-15 using Molex KK 254 housing (`WM2004-ND`) on **`J2`**.

| SP13 Pin | Carrier Net | 22/4 Wire Color | RG-15 `J2` Pin | ESP32 GPIO | Carrier Signal Conditioning |
| :---: | :--- | :--- | :---: | :--- | :--- |
| **1** | `RAIN_5V_FUSED` | **Red** | `J2 Pin 2 (V+)` | `+5V_ISO` | `100 mA` PTC polyfuse (`F1`) + `SMBJ5.0A` TVS |
| **2** | `GND` | **Black** | `J2 Pin 1 (GND)` | `GND` | Shield drain tied to Carrier GND only |
| **3** | `UART1_TX` | **Green** | `J2 Pin 5 (RX IN)` | **`GPIO4`** (`EXT1-9`) | `470 Ω` series resistor + `PESD3V3S1UB` TVS |
| **4** | `UART1_RX` | **White** | `J2 Pin 4 (TX OUT)` | **`GPIO36`** (`EXT2-2`) | `470 Ω` series resistor + `PESD3V3S1UB` TVS |

### Port 4 — Atmospheric T/H/P (`J_SHIELD` -> Davis `7714` Shield: `SHT45` + `BMP390`)
- **Cable:** **Alpha Wire `45224`** (`22 AWG` 4-conductor foil-shielded UV black TPE, `5.6 mm` OD), length **`0.80 m`**. Solder pigtail to STEMMA QT JST-SH harness inside shield chamber, sealing solder joints with adhesive heatshrink & silicone conformal coating on PCB traces (masking MEMS ports!).

| SP13 Pin | Carrier Net | 22/4 Wire Color | Sensor Pin | ESP32 GPIO | Carrier Signal Conditioning |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | `SHIELD_3V3_FUSED` | **Red** | `VIN (3.3V)` | `+3V3_ISO` | `100 mA` PTC polyfuse (`F2`) + `10 µF` ceramic |
| **2** | `GND` | **Black** | `GND` | `GND` | Shield drain tied to Carrier GND only |
| **3** | `I2C_SDA` | **Green** | `SDA` | **`GPIO13`** (`EXT2-10`) | `4.7 kΩ` pull-up + **Adafruit `LTC4311`** active terminator + `PESD3V3S1UB` TVS |
| **4** | `I2C_SCL` | **White** | `SCL` | **`GPIO16`** (`EXT2-7`) | `4.7 kΩ` pull-up + **Adafruit `LTC4311`** active terminator + `PESD3V3S1UB` TVS |

---

## 3. Rust Firmware Hardware Interface Contract (For Sentinel Integration)
Firmware implementation is outside Phase 1–7 mechanical scope, but the electrical architecture is finalized for clean `esp-idf-hal` / `esp-hal` Rust development over local Ethernet:

- **Ethernet RMII (`LAN8710A`):** `PHY_POWER = GPIO12`, `CLK_OUT = GPIO17`, `MDIO = GPIO18`, `MDC = GPIO23`, `TXD0 = GPIO19`, `TX_EN = GPIO21`, `TXD1 = GPIO22`, `RXD0 = GPIO25`, `RXD1 = GPIO26`, `CRS_DV = GPIO27`, PHY addr `0`. Disable Wi-Fi/BLE radios at boot to minimize thermal dissipation and maximize PoE margin.
- **I2C0 (`50 kHz` or `100 kHz`):** `SDA = GPIO13`, `SCL = GPIO16`.
  - `SHT45` at `0x44` (trigger `200 mW / 0.1 s` internal heater pulse whenever `RH > 95%` for `>15 min` to prevent condensation latching, pausing temperature logging for `5 s` after pulse).
  - `BMP390` at `0x77` (or baseline `BME280` at `0x77`).
- **UART1 (`9600 bps, 8N1`):** `TX = GPIO4`, `RX = GPIO36`. Configure Hydreon `RG-15` in polling mode (`P\n`, high-resolution `H\n`, metric `M\n`) and read accumulation/intensity with `R\n`.
- **Wind Speed (`GPIO32`):** Hardware pulse counter (`PCNT`) or falling-edge interrupt; `speed_mph = pulses * (2.25 / window_sec)` (`1 Hz = 1.00584 m/s`).
- **Wind Direction (`GPIO33 / ADC1_CH5`):** Read 16-sample oversampled ADC with `11 dB` attenuation and ESP32 factory eFuse calibration; scale full-scale voltage by `(20 kΩ / 21 kΩ) = 0.9524` to compensate for `R3 = 1 kΩ` short-circuit resistor, add configured compass mount offset (`0–360°`), and flag readings in the `~4°` North potentiometer dead-band.

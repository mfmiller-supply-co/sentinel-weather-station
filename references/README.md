# External Manufacturer Reference Hardware Files

To pull the official Olimex `ESP32-POE-ISO` Rev. O KiCad project and 3D STEP packages locally (kept out of git history to avoid nested-repo bloat):

```powershell
git clone --depth 1 https://github.com/OLIMEX/ESP32-POE-ISO.git references/olimex-esp32-poe-iso
```

All verified Rev. O dimensions (`28.00 × 98.15 mm`, `3× Ø2.20 mm` NPTH holes `MH1–MH3`, `EXT1`/`EXT2` `25.40 mm` pitch, left-edge Micro-USB, and RJ45 MagJack coordinates) are already extracted and committed in [specifications/components.toml](../specifications/components.toml) and [cad/components/esp32_poe_iso.py](../cad/components/esp32_poe_iso.py).

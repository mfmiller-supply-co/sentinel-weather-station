# Sentinel Modular PoE Weather Station

Dimensionally accurate, reproducible, parametric mechanical and electrical engineering package for a compact, serviceable, single-cable IEEE 802.3af PoE outdoor weather station designed for Pennsylvania four-season operation and local Ethernet integration with **Sentinel**.

## Repository Structure

```text
sentinel/
├── specifications/       # Structured TOML specs, component registry, measurement checklist & feasibility analysis
├── references/           # Official Olimex ESP32-POE-ISO KiCad/STEP repo & manufacturer docs
├── cad/
│   ├── components/       # Parametric COTS models (Pelican 1050, ESP32-POE-ISO Rev.O, RG-15, Davis 6410/7714, J-Pipe, ETH-SP-G2, glands/connectors, fasteners)
│   ├── parts/            # Custom fabricated parts (ABS plate, Carrier PCB, aluminum mast saddle, RG-15 arm, radiation shield sensor mount)
│   ├── assemblies/       # Enclosure hub sub-assembly, routed outdoor cabling, master station assembly
│   └── configurations/   # Assembled, exploded, open_enclosure, maintenance, shield_cutaway & 8 staged build configs
├── electrical/           # KiCad project/schematic/PCB, SVG/PDF wiring diagrams & Rust firmware hardware contract
├── validation/           # Automated OpenCascade B-Rep interference, clearance, lid-swing, bend-radius & engagement checks
├── drawings/             # CAD-projected engineering drawings (Sheets 1-3), true 1:1 printable drilling templates (Sheets 4-5) & BOM
├── renders/              # Headless Blender 5.3 PBR rendering script & 8 photorealistic renders
├── exports/              # Reproducible STEP (FreeCAD-ready), STL (3D-print/CNC) & GLB (Blender) exports
├── documentation/        # 17-step illustrated assembly manual (CAD-projected figures) & receiving measurement checklist
├── tests/                # pytest specification + geometry validation test suite
└── build_all.py          # Single-command reproducible pipeline orchestrator
```

## Reproducible Commands

### 1. Environment Setup (`uv`)
```powershell
uv sync --python 3.12
```

### 2. Mechanical CAD Modeling & Exports (FreeCAD STEP / STL / Blender GLB)
```powershell
.\.venv\Scripts\python.exe -m cad.assemblies.weather_station
```

### 3. Automated Engineering Validation (`pytest` + Validation Report)
```powershell
.\.venv\Scripts\python.exe -m validation.checks
.\.venv\Scripts\pytest.exe
```

### 4. Electrical Engineering (KiCad Schematic, Carrier PCB & Wiring Diagrams)
```powershell
.\.venv\Scripts\python.exe -m electrical.generate_kicad
```

### 5. Technical Drawings, 1:1 Printable Templates & Bill of Materials
```powershell
.\.venv\Scripts\python.exe -m drawings.generate_drawings
```

### 6. Illustrated 17-Step Assembly Manual (CAD-Projected Figures)
```powershell
.\.venv\Scripts\python.exe -m documentation.generate_manual
```

### 7. Photorealistic Product Visualization (Blender 5.3)
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python renders\render_blender.py
```

### One-Command Full Rebuild
```powershell
.\.venv\Scripts\python.exe build_all.py --render
```

## Key Deliverables
- **Specifications & Compatibility:** [project.toml](specifications/project.toml), [components.toml](specifications/components.toml), [compatibility_analysis.md](specifications/compatibility_analysis.md), [measurement_checklist.md](documentation/measurement_checklist.md)
- **FreeCAD / CAD Assemblies:** [exports/sentinel_station_assembled.step](exports/sentinel_station_assembled.step), [exports/sentinel_station_exploded.step](exports/sentinel_station_exploded.step), [exports/sentinel_enclosure_assembled.step](exports/sentinel_enclosure_assembled.step)
- **KiCad Electrical Package:** [electrical/sentinel_weather_station.kicad_pro](electrical/sentinel_weather_station.kicad_pro), [electrical/sentinel_weather_station.kicad_sch](electrical/sentinel_weather_station.kicad_sch), [electrical/sentinel_weather_station.kicad_pcb](electrical/sentinel_weather_station.kicad_pcb), [electrical/wiring_specification.md](electrical/wiring_specification.md)
- **Engineering Drawings & 1:1 Templates:** [drawings/01_station_elevations_and_iso.pdf](drawings/01_station_elevations_and_iso.pdf), [drawings/02_exploded_section_cables.pdf](drawings/02_exploded_section_cables.pdf), [drawings/03_fabricated_parts_drawings.pdf](drawings/03_fabricated_parts_drawings.pdf), [drawings/04_template_pelican_drilling_1to1.pdf](drawings/04_template_pelican_drilling_1to1.pdf), [drawings/05_template_abs_plate_1to1.pdf](drawings/05_template_abs_plate_1to1.pdf), [drawings/bill_of_materials.md](drawings/bill_of_materials.md)
- **Assembly Manual:** [documentation/assembly_manual.md](documentation/assembly_manual.md)
- **Photorealistic Renders:** [renders/](renders/)

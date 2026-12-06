"""Master reproducible build orchestrator for the Sentinel Modular PoE Weather Station.

Runs every automated engineering stage in sequence:
  1. CAD solid modeling & STEP / STL / GLB exports (cad.assemblies.weather_station)
  2. Automated geometry & engineering validation (validation.checks + pytest)
  3. KiCad schematic, Carrier PCB & vector wiring diagram (electrical.generate_kicad)
  4. CAD-projected technical drawings, 1:1 templates & BOM (drawings.generate_drawings)
  5. Staged CAD figures & 17-step assembly manual (documentation.generate_manual)
  6. Optional Blender photorealistic rendering (--render)

Usage:
  .venv/Scripts/python.exe build_all.py [--render]
"""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PY = str(Path(sys.executable))


def _run(cmd: list[str], title: str) -> None:
    print(f"\n=== {title} ===")
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)


def _find_blender() -> str | None:
    found = shutil.which("blender")
    if found:
        return found
    bf = Path(r"C:\Program Files\Blender Foundation")
    if bf.exists():
        for exe in sorted(bf.glob("Blender */blender.exe"), reverse=True):
            return str(exe)
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild all Sentinel Weather Station artifacts.")
    parser.add_argument("--render", action="store_true", help="Also run Blender photorealistic renders.")
    args = parser.parse_args()

    _run([PY, "-m", "cad.assemblies.weather_station"], "Phase 2: Parametric CAD & STEP/STL/GLB Export")
    _run([PY, "-m", "validation.checks"], "Phase 3: Automated Engineering Validation Report")
    _run([PY, "-m", "pytest"], "Phase 3: Full Pytest Suite")
    _run([PY, "-m", "electrical.generate_kicad"], "Phase 4: KiCad Schematic, PCB & Wiring Diagrams")
    _run([PY, "-m", "drawings.generate_drawings"], "Phase 5: CAD-Projected Drawings, 1:1 Templates & BOM")
    _run([PY, "-m", "documentation.generate_manual"], "Phase 6: Illustrated 17-Step Assembly Manual")

    if args.render:
        blender = _find_blender()
        if not blender:
            raise RuntimeError("Blender executable not found on PATH or C:\\Program Files\\Blender Foundation")
        _run(
            [blender, "--background", "--python", str(ROOT / "renders" / "render_blender.py")],
            "Phase 7: Blender Photorealistic Product Renders",
        )

    print("\nALL REQUESTED ENGINEERING PHASES COMPLETED SUCCESSFULLY.")


if __name__ == "__main__":
    main()

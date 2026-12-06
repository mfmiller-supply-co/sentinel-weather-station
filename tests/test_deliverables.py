"""Acceptance-criteria audit tests verifying all Phase 1-7 deliverables exist and are non-empty."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _assert_non_empty(rel_paths: list[str], min_bytes: int = 100) -> None:
    for rp in rel_paths:
        p = ROOT / rp
        assert p.exists(), f"Missing required deliverable: {rp}"
        assert p.stat().st_size >= min_bytes, f"Deliverable too small ({p.stat().st_size} B): {rp}"


def test_phase1_specifications_and_checklist():
    _assert_non_empty(
        [
            "specifications/project.toml",
            "specifications/components.toml",
            "specifications/compatibility_analysis.md",
            "specifications/measurement_checklist.toml",
            "documentation/measurement_checklist.md",
        ],
        min_bytes=500,
    )


def test_phase2_cad_step_stl_glb_exports():
    _assert_non_empty(
        [
            "exports/sentinel_station_assembled.step",
            "exports/sentinel_station_assembled.glb",
            "exports/sentinel_station_open_enclosure.step",
            "exports/sentinel_station_exploded.step",
            "exports/sentinel_station_maintenance.step",
            "exports/sentinel_enclosure_assembled.step",
            "exports/fab_abs_mounting_plate.step",
            "exports/fab_abs_mounting_plate.stl",
            "exports/fab_sentinel_carrier_pcb.step",
            "exports/fab_enclosure_mast_bracket.step",
            "exports/fab_rg15_standoff_bracket.step",
            "exports/fab_shield_sensor_mount.step",
            "exports/fab_shield_sensor_mount.stl",
        ],
        min_bytes=10_000,
    )


def test_phase4_kicad_and_wiring_package():
    _assert_non_empty(
        [
            "electrical/sentinel_weather_station.kicad_pro",
            "electrical/sentinel_weather_station.kicad_sch",
            "electrical/sentinel_weather_station.kicad_pcb",
            "electrical/wiring_diagram.svg",
            "electrical/wiring_diagram.pdf",
            "electrical/wiring_specification.md",
        ],
        min_bytes=400,
    )


def test_phase5_drawings_templates_and_bom():
    _assert_non_empty(
        [
            "drawings/01_station_elevations_and_iso.pdf",
            "drawings/02_exploded_section_cables.pdf",
            "drawings/03_fabricated_parts_drawings.pdf",
            "drawings/04_template_pelican_drilling_1to1.pdf",
            "drawings/05_template_abs_plate_1to1.pdf",
            "drawings/bill_of_materials.csv",
            "drawings/bill_of_materials.md",
        ],
        min_bytes=3_000,
    )


def test_phase6_illustrated_assembly_manual():
    _assert_non_empty(
        [
            "documentation/assembly_manual.md",
            "documentation/figures/fig_04_abs_plate.png",
            "documentation/figures/fig_06_enclosure_exploded.png",
            "documentation/figures/fig_09_shield_cutaway.png",
            "documentation/figures/fig_11_mast_and_surge.png",
            "documentation/figures/fig_12_sensors_mounted.png",
            "documentation/figures/fig_13_cabled_complete.png",
            "documentation/figures/fig_17_maintenance.png",
        ],
        min_bytes=10_000,
    )


def test_phase7_photorealistic_blender_renders():
    _assert_non_empty(
        [
            "renders/01_assembled_siding.png",
            "renders/02_transparent_enclosure_closeup.png",
            "renders/03_open_enclosure.png",
            "renders/04_exploded_assembly.png",
            "renders/05_sensor_modules_shield_cutaway.png",
            "renders/06_rear_mounting_hardware.png",
            "renders/07_cable_routing.png",
            "renders/08_mechanical_details_maintenance.png",
        ],
        min_bytes=50_000,
    )

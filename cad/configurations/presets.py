"""Named mechanical configurations for inspection, validation, manual, and rendering."""

from __future__ import annotations

from build123d import Compound

from cad.assemblies.enclosure_subassembly import build_enclosure_subassembly
from cad.assemblies.weather_station import (
    build_radiation_shield_subassembly,
    build_weather_station,
)

CONFIGURATIONS: dict[str, dict] = {
    "assembled": {"lid_open_deg": 0.0, "explode": 0.0, "include_cables": True},
    "exploded": {"lid_open_deg": 0.0, "explode": 1.0, "include_cables": False},
    "open_enclosure": {"lid_open_deg": 115.0, "explode": 0.0, "include_cables": True},
    "maintenance": {
        "lid_open_deg": 115.0,
        "explode": 0.0,
        "unmate_plugs_mm": 35.0,
        "unseat_esp32_mm": 24.0,
        "include_cables": False,
    },
    "shield_cutaway": {"lid_open_deg": 0.0, "explode": 0.0, "shield_cutaway": True},
    # Staged build sequence for Phase 6 Assembly Manual illustrations
    "stage_1_mast": {"max_stage": 1, "include_cables": False},
    "stage_2_surge": {"max_stage": 2, "include_cables": False},
    "stage_3_saddle": {"max_stage": 3, "include_cables": False},
    "stage_4_enclosure": {"max_stage": 4, "include_cables": False},
    "stage_5_shield": {"max_stage": 5, "include_cables": False},
    "stage_6_rain_gauge": {"max_stage": 6, "include_cables": False},
    "stage_7_wind_sensor": {"max_stage": 7, "include_cables": False},
    "stage_8_complete_cabled": {"max_stage": 8, "include_cables": True},
}


def build_configuration(name: str) -> Compound:
    """Build a named configuration of the weather station or enclosure sub-assembly."""
    if name == "enclosure_only":
        return build_enclosure_subassembly()
    if name == "enclosure_open":
        return build_enclosure_subassembly(lid_open_deg=115.0)
    if name == "enclosure_exploded":
        return build_enclosure_subassembly(explode=1.0)
    if name == "shield_cutaway_only":
        return build_radiation_shield_subassembly(cutaway=True)
    if name not in CONFIGURATIONS:
        raise KeyError(f"Unknown configuration '{name}'. Available: {sorted(CONFIGURATIONS)}")
    return build_weather_station(**CONFIGURATIONS[name])

"""Phase 1 specification integrity and compatibility validation tests."""

from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parent.parent
SPECS_DIR = ROOT / "specifications"


def _load_toml(filename: str) -> dict:
    with (SPECS_DIR / filename).open("rb") as f:
        return tomllib.load(f)


def test_specification_files_parse_cleanly():
    project = _load_toml("project.toml")
    components = _load_toml("components.toml")
    checklist = _load_toml("measurement_checklist.toml")

    assert project["project"]["name"] == "sentinel-weather-station"
    assert len(components["components"]) >= 15
    assert len(checklist["checks"]) >= 12


def test_all_components_have_required_registry_fields():
    components = _load_toml("components.toml")["components"]
    required_fields = {
        "category",
        "part_class",
        "role",
        "manufacturer",
        "model",
        "revision",
        "mpn",
        "quantity",
        "approx_price_usd",
        "purchase_links",
        "documentation_urls",
        "material",
        "geometry_source",
        "verification_status",
    }
    valid_classes = {"purchased", "fabricated"}
    valid_statuses = {
        "verified",
        "derived",
        "estimated",
        "requires_physical_inspection",
    }

    for comp_id, comp in components.items():
        missing = required_fields - set(comp.keys())
        assert not missing, f"{comp_id} missing required registry fields: {missing}"
        assert comp["part_class"] in valid_classes, f"{comp_id} invalid part_class"
        assert comp["verification_status"] in valid_statuses, f"{comp_id} invalid status"
        assert comp["quantity"] >= 1, f"{comp_id} must have quantity >= 1"
        assert comp["approx_price_usd"] > 0, f"{comp_id} must have positive price"


def test_poe_power_budget_within_isolated_limit():
    components = _load_toml("components.toml")["components"]
    ctrl = components["controller_esp32_poe_iso"]["electrical"]
    rg15 = components["sensor_rain_rg15"]["electrical"]
    wind = components["sensor_wind_davis_6410"]["electrical"]
    ltc = components["i2c_terminator_ltc4311"]["electrical"]
    bmp = components["sensor_bmp390_recommended"]["electrical"]
    sht = components["sensor_sht45_recommended"]["electrical"]

    total_steady_ma = (
        ctrl["typical_draw_eth_only_ma"]
        + rg15["current_raining_ma"]
        + wind["current_draw_ma"]
        + ltc["quiescent_current_ma"]
        + bmp["current_max_ma"]
        + sht["current_avg_ma"]
    )
    # Require >= 40% continuous headroom below the 400 mA isolated 5V DC-DC limit
    assert total_steady_ma < ctrl["isolated_5v_rail_max_ma"] * 0.60


def test_mast_od_compatibility_intersection():
    components = _load_toml("components.toml")["components"]
    mast_od = components["mast_jpipe"]["dimensions_mm"]["tube_od"]["value"]
    wind = components["sensor_wind_davis_6410"]["dimensions_mm"]
    shield = components["radiation_shield_davis_7714"]["dimensions_mm"]

    assert wind["mast_od_min"]["value"] <= mast_od <= wind["mast_od_max"]["value"]
    assert shield["mast_od_min"]["value"] <= mast_od <= shield["mast_od_max"]["value"]


def test_cable_gland_and_connector_wall_thickness_compatibility():
    components = _load_toml("components.toml")["components"]
    pc_wall = components["enclosure_pelican_1050"]["dimensions_mm"]["wall_thickness_pc"]["value"]
    weipu = components["connector_sensor_weipu_sp13"]["dimensions_mm"]
    gland = components["gland_ethernet_m16"]["dimensions_mm"]
    cat6_od = components["cable_ethernet_cat6_outdoor"]["dimensions_mm"]["outer_diameter"]["value"]
    sensor_od = components["cable_sensor_outdoor_22_4"]["dimensions_mm"]["outer_diameter"]["value"]

    # PC wall (with liner relieved) must fit Weipu SP13 max panel thickness
    assert pc_wall <= weipu["max_panel_thickness"]["value"]
    # M16 gland thread must exceed PC wall + 4 mm locknut engagement
    assert gland["thread_length"]["value"] >= pc_wall + 4.0
    # Outdoor Cat6 OD must fall within M16 gland clamping range
    assert gland["clamping_cable_od_min"]["value"] <= cat6_od <= gland["clamping_cable_od_max"]["value"]
    # Outdoor sensor 22/4 cable OD must fall within Weipu SP13 Type I range
    assert weipu["cable_od_min"]["value"] <= sensor_od <= weipu["cable_od_max"]["value"]


def test_checklist_tracks_components_requiring_physical_inspection():
    components = _load_toml("components.toml")["components"]
    checklist = _load_toml("measurement_checklist.toml")["checks"]
    checked_components = {c["component"] for c in checklist}

    for comp_id, comp in components.items():
        if comp["verification_status"] == "requires_physical_inspection":
            if comp_id == "bondable_bosses_option_b":
                continue  # Optional alternative; only measured if Option B selected
            assert comp_id in checked_components, (
                f"{comp_id} requires physical inspection but is missing from measurement_checklist.toml"
            )

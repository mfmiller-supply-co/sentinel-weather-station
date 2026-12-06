"""Phase 3 pytest suite executing all automated CAD geometry & engineering checks."""

from validation.checks import (
    check_bottom_glands_and_tool_access,
    check_cable_bend_radii,
    check_connector_insertion_clearance,
    check_fastener_engagement_and_mast_fit,
    check_lid_opening_clearance,
    check_pcb_enclosure_clearance,
    check_serviceability_and_assembly_sequence,
    check_subsystem_interference,
)


def test_zero_subsystem_interference():
    res = check_subsystem_interference()
    assert res.passed, f"{res.metric} ({res.detail})"


def test_pcb_and_enclosure_clearance():
    res = check_pcb_enclosure_clearance()
    assert res.passed, f"{res.metric} (req: {res.requirement})"


def test_connector_insertion_and_removal_clearance():
    res = check_connector_insertion_clearance()
    assert res.passed, f"{res.metric} (req: {res.requirement})"


def test_bottom_glands_tool_access_and_seal_clearance():
    res = check_bottom_glands_and_tool_access()
    assert res.passed, f"{res.metric} (req: {res.requirement})"


def test_pelican_lid_opening_clearance():
    res = check_lid_opening_clearance()
    assert res.passed, f"{res.metric} ({res.detail})"


def test_outdoor_cable_bend_radii():
    res = check_cable_bend_radii()
    assert res.passed, f"{res.metric} ({res.detail})"


def test_fastener_engagement_and_mast_compatibility():
    res = check_fastener_engagement_and_mast_fit()
    assert res.passed, f"{res.metric} (req: {res.requirement})"


def test_serviceability_and_assembly_sequence():
    res = check_serviceability_and_assembly_sequence()
    assert res.passed, f"{res.metric} (req: {res.requirement})"

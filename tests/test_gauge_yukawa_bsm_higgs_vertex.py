import json
import math
from pathlib import Path

import pytest

from physics_lab.search.gauge_yukawa_bsm_higgs_vertex import (
    fermion_singlet_tadpole_terms,
    portal_higgs_fermion_shift,
    run_higgs_vertex_campaign,
)


def test_portal_interference_and_heavy_mass_limit():
    light = portal_higgs_fermion_shift(0.3, 200, 80, 120)
    heavy = portal_higgs_fermion_shift(0.3, 200, 80, 1e5)
    twice_heavy = portal_higgs_fermion_shift(0.3, 200, 80, 2e5)
    assert light["delta_partial_width_over_tree"] < 0
    assert light["delta_partial_width_over_tree"] == 2 * light["delta_amplitude_over_tree"]
    assert math.isclose(light["delta_partial_width_over_tree"], light["delta_width_analytic_reference"], rel_tol=1e-12)
    assert math.isclose(heavy["delta_partial_width_over_tree"], heavy["delta_width_heavy_mass_limit"], rel_tol=2e-7)
    assert math.isclose(twice_heavy["delta_partial_width_over_tree"] / heavy["delta_partial_width_over_tree"], 0.25, rel_tol=2e-7)
    assert portal_higgs_fermion_shift(0, 200, 80, 120)["delta_partial_width_over_tree"] == 0
    with pytest.raises(ValueError, match="m_h < 2 m_S"):
        portal_higgs_fermion_shift(0.3, 200, 80, 40)


def test_tadpole_distinguishes_isospin_and_accidental_zero():
    events = [{"multiplet": "Q", "mass_gev": 1000, "multiplicity_decoupled": 2}]
    y = 0.3
    value = fermion_singlet_tadpole_terms(y, 1000 / math.sqrt(math.e), events)[0]
    assert value["dirac_species_with_color_and_isospin"] == 12
    assert abs(value["tadpole_gev3"]) < 1e-7
    assert value["d_tadpole_d_log_scale_gev3"] > 0
    assert fermion_singlet_tadpole_terms(0, 1000, events)[0]["tadpole_gev3"] == 0


def test_archived_campaign_replays_and_detects_a_corrupted_counterterm():
    validation = Path(__file__).resolve().parents[1] / "docs" / "validation"
    w17 = json.loads((validation / "gauge_yukawa_bsm_threshold_matching_2026-11-16.json").read_text())
    w19 = json.loads((validation / "gauge_yukawa_bsm_on_shell_2026-11-23.json").read_text())
    report = run_higgs_vertex_campaign(w17, w19)
    assert report["status_counts"] == {"PORTAL_ONLY_COMPLETE": 12, "UPSTREAM_FAILURE": 3}
    complete = [case for case in report["candidate_results"] if case["status"] == "PORTAL_ONLY_COMPLETE"]
    assert all(case["singlet_vacuum"]["nonzero_linear_counterterm_required"] for case in complete)

    w19["candidate_results"][0]["counterterms"]["higgs"]["field_counterterm"] = 0
    assert run_higgs_vertex_campaign(w17, w19)["status_counts"]["RESIDUE_CROSSCHECK_FAILED"] == 1
    w17["candidate_results"][0]["matched_state"][7] = 0
    with pytest.raises(ValueError, match="source hash"):
        run_higgs_vertex_campaign(w17, w19)

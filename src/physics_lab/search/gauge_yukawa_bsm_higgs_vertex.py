"""One-loop Higgs portal amplitude and singlet vacuum diagnostics."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from typing import Any, Mapping

from physics_lab.search.gauge_yukawa_bsm_self_energy_backend import _finite, db0_dp2
from physics_lab.search.gauge_yukawa_vectorlike_extension import LOOP_FACTOR, MULTIPLETS


def _b0_derivative_reference(higgs_mass: float, singlet_mass: float) -> float:
    """Analytic equal-mass B0 derivative below pair threshold."""
    z = (higgs_mass / singlet_mass / 2.0) ** 2
    if z < 1e-3:
        # Expand the exact integral in z to avoid cancellation at small p².
        return (1 / 6 + z * (2 / 15 + z * (4 / 35 + z * 32 / 315))) / singlet_mass**2
    angle = math.asin(math.sqrt(z))
    return (angle / math.sqrt(z * (1.0 - z)) - 1.0) / higgs_mass**2


def portal_higgs_fermion_shift(
    lambda_hs: float, vev_gev: float, higgs_mass_gev: float, singlet_mass_gev: float
) -> dict[str, float]:
    """Portal-only hff correction at fixed fermion masses and electroweak vev."""
    portal = _finite(lambda_hs, "lambda_hs")
    vev = _finite(vev_gev, "vev_gev", positive=True)
    mh = _finite(higgs_mass_gev, "higgs_mass_gev", positive=True)
    ms = _finite(singlet_mass_gev, "singlet_mass_gev", positive=True)
    if mh >= 2.0 * ms:
        raise ValueError("the real Higgs residue requires m_h < 2 m_S")

    prefactor = 2.0 * (portal * vev) ** 2 / LOOP_FACTOR
    derivative = prefactor * db0_dp2(mh**2, ms)
    return {
        "delta_amplitude_over_tree": -0.5 * derivative,
        "delta_partial_width_over_tree": -derivative,
        "delta_width_analytic_reference": -prefactor * _b0_derivative_reference(mh, ms),
        "delta_width_heavy_mass_limit": -prefactor / (6.0 * ms**2),
    }


def fermion_singlet_tadpole_terms(
    yukawa: float, scale_gev: float, events: list[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """Derivative of the fermionic MSbar one-loop potential at S=0."""
    y = _finite(yukawa, "yukawa")
    scale = _finite(scale_gev, "scale_gev", positive=True)
    terms = []
    for event in events:
        name = event["multiplet"]
        multiplet = MULTIPLETS[name]
        multiplicity = int(event["multiplicity_decoupled"]) * multiplet.color_dim * multiplet.weak_dim
        mass = _finite(event["mass_gev"], "vectorlike_mass_gev", positive=True)
        coefficient = -4 * multiplicity * y * mass**3 / LOOP_FACTOR
        terms.append({
            "multiplet": name,
            "dirac_species_with_color_and_isospin": multiplicity,
            "tadpole_gev3": coefficient * (2 * math.log(mass / scale) - 1),
            "d_tadpole_d_log_scale_gev3": -2 * coefficient,
        })
    return terms


def _digest(report: Mapping[str, Any]) -> str:
    raw = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def run_higgs_vertex_campaign(
    w17_report: Mapping[str, Any], w19_report: Mapping[str, Any]
) -> dict[str, Any]:
    """Replay the registered portal contribution with a matched W17/W19 pair."""
    w17_digest = _digest(w17_report)
    if w17_digest != w19_report["source"]["w17_report_sha256_canonical_json"]:
        raise ValueError("W17 source hash disagrees with W19")
    w17_cases = w17_report["candidate_results"]
    w19_cases = {case["case_id"]: case for case in w19_report["candidate_results"]}
    source_ids = {case["case_id"] for case in w17_cases}
    if (
        source_ids != w19_cases.keys()
        or len(source_ids) != len(w17_cases)
        or len(w19_cases) != len(w19_report["candidate_results"])
    ):
        raise ValueError("W17/W19 case IDs must agree and be unique")

    results = []
    for source in w17_cases:
        case_id = source["case_id"]
        parent = w19_cases[case_id]
        result = {"case_id": case_id, "w19_status": parent["status"]}
        if parent["status"] != "BSM_ONE_LOOP_ON_SHELL_COMPLETE":
            results.append({**result, "status": "UPSTREAM_FAILURE"})
            continue
        mh = parent["baseline_observables"]["higgs_pole_gev"]
        ms = source["matching"]["singlet_mass_gev"]
        if mh >= 2 * ms:
            results.append({**result, "status": "PAIR_THRESHOLD_OUTSIDE_SCOPE"})
            continue
        vev = parent["scheme"]["vev_gev"]
        scale = parent["scheme"]["scale_gev"]
        shifts = portal_higgs_fermion_shift(source["matched_state"][7], vev, mh, ms)
        delta_width = shifts["delta_partial_width_over_tree"]
        archived_ct = parent["counterterms"]["higgs"]["field_counterterm"]
        terms = fermion_singlet_tadpole_terms(
            source["matched_state"][4], scale, source["matching"]["vectorlike_threshold_events"]
        )
        log_slope = math.fsum(term["d_tadpole_d_log_scale_gev3"] for term in terms)
        status = "PORTAL_ONLY_COMPLETE"
        if not (
            math.isclose(delta_width, archived_ct, rel_tol=1e-10)
            and math.isclose(delta_width, shifts["delta_width_analytic_reference"], rel_tol=1e-10)
        ):
            status = "RESIDUE_CROSSCHECK_FAILED"
        results.append({
            **result,
            "status": status,
            "inputs_gev": {"higgs_mass": mh, "singlet_mass": ms, "vev": vev, "scale": scale},
            **shifts,
            "w19_higgs_field_counterterm": archived_ct,
            "singlet_vacuum": {
                "fermion_terms": terms,
                "total_tadpole_gev3": math.fsum(term["tadpole_gev3"] for term in terms),
                "d_total_tadpole_d_log_scale_gev3": log_slope,
                "nonzero_linear_counterterm_required": log_slope != 0.0,
            },
        })

    return {
        "campaign_id": "w20-bsm-higgs-portal-vertex",
        "source_sha256_canonical_json": {"w17": w17_digest, "w19": _digest(w19_report)},
        "scope": "one-loop singlet portal contribution to hff at fixed inputs, below pair threshold",
        "target_blind": True,
        "fit_performed": False,
        "ranking_performed": False,
        "selection_performed": False,
        "experimental_comparison_performed": False,
        "status_counts": dict(Counter(case["status"] for case in results)),
        "candidate_results": results,
    }

# -*- coding: utf-8 -*-
"""Branch registry QA & deterministic 200-case per-branch diagnostic harness (Phase 06-07, §5.1)."""
import json
from pathlib import Path
from typing import Any

from scripts.geolex.domain_qa import validate_human_geography_case, validate_physical_geoscience_case

ROOT = Path(__file__).resolve().parents[1]


def load_human_branches() -> dict[str, Any]:
    path = ROOT / "knowledge/branches/human_geography_branches.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_physical_geoscience_branches() -> dict[str, Any]:
    path = ROOT / "knowledge/branches/physical_geoscience_branches.json"
    return json.loads(path.read_text(encoding="utf-8"))


def verify_human_branch_catalog() -> dict[str, Any]:
    cards_doc = json.loads((ROOT / "knowledge/quality/branch_coverage_cards.json").read_text(encoding="utf-8"))
    expected_q16 = sorted(b["branch_id"] for b in cards_doc["branches"] if b.get("axis_id") == "Q16")
    human_doc = load_human_branches()
    actual_ids = sorted(b["branch_id"] for b in human_doc.get("branches", []))
    required_keys = {
        "branch_id", "axis_id", "title_ar", "title_en", "title_fr", "title_es",
        "research_routes", "open_primary_sources", "geolex_concepts",
        "methods_and_equations", "gis_options", "worked_examples",
        "error_matrix", "privacy_and_ethics_guards", "report_and_review_templates",
        "diagnostic_batch_plan",
    }
    missing_fields: list[str] = []
    for b in human_doc.get("branches", []):
        absent = sorted(required_keys - set(b.keys()))
        if absent:
            missing_fields.append(f"{b.get('branch_id')}:{absent}")
        if not b.get("open_primary_sources") or not b.get("methods_and_equations") or not b.get("error_matrix"):
            missing_fields.append(f"{b.get('branch_id')}:empty_core_lists")
    return {
        "valid": expected_q16 == actual_ids and not missing_fields,
        "expected_q16_count": len(expected_q16),
        "actual_q16_count": len(actual_ids),
        "expected_q16_ids": expected_q16,
        "actual_q16_ids": actual_ids,
        "missing_fields": missing_fields,
    }


def _branch_diagnostic_cases(branch_id: str, count: int = 200) -> list[tuple[dict[str, Any], bool]]:
    """Build deterministic 200-case initial diagnostic batch (DIAGNOSTIC_BATCH_ONLY) for a human branch."""
    valid_tpl: dict[str, Any] = {
        "BR-01": {"observed_cases": 45, "small_number_warning_acknowledged": True},
        "BR-02": {"dark_figure_disclosed": True},
        "BR-03": {"census_year": 2021},
        "BR-04": {"maup_checked": True},
        "BR-05": {"regional_sector": 40, "regional_total": 200, "national_sector": 100, "national_total": 1000},
        "BR-06": {"network_distance_used": True},
        "BR-07": {"speed_declared": True},
        "BR-08": {"lst_separated_from_cluhi": True},
        "BR-09": {"maup_checked": True},
        "BR-10": {"computes_cwp": True, "denominator_type": "ETa"},
        "BR-11": {"uses_gadm_in_mit_bundle": False},
        "BR-12": {"unmasked_heritage_coords": False},
        "BR-13": {"rcc_ecc_applied": True},
        "BR-14": {"ignore_school_capacity": False},
        "BR-15": {"resource_atlas_only_no_grid": False},
        "BR-16": {"bare_los_without_fresnel_or_clutter": False},
        "BR-29": {"individual_trajectory": False, "k_anonymous": True},
    }
    bad_tpl: dict[str, Any] = {
        "BR-01": {"observed_cases": 8, "small_number_warning_acknowledged": False},
        "BR-02": {"dark_figure_disclosed": False},
        "BR-03": {"projection_labeled_as_forecast": True, "census_year": 2021},
        "BR-04": {"individual_inference_from_aggregate": True},
        "BR-05": {"regional_sector": 250, "regional_total": 200, "national_sector": 100, "national_total": 1000},
        "BR-06": {"euclidean_claimed_as_travel_time": True},
        "BR-07": {"crowd_aviation_as_airac": True},
        "BR-08": {"lst_claimed_as_air_temp": True},
        "BR-09": {"maup_unchecked": True, "policy_conclusion_claimed": True},
        "BR-10": {"computes_cwp": True, "denominator_type": "unspecified"},
        "BR-11": {"uses_gadm_in_mit_bundle": True},
        "BR-12": {"unmasked_heritage_coords": True},
        "BR-13": {"pcc_claimed_as_ecological_capacity": True},
        "BR-14": {"ignore_school_capacity": True},
        "BR-15": {"resource_atlas_only_no_grid": True},
        "BR-16": {"bare_los_without_fresnel_or_clutter": True},
        "BR-29": {"individual_trajectory": True},
    }
    cases: list[tuple[dict[str, Any], bool]] = []
    base_good = valid_tpl[branch_id]
    base_bad = bad_tpl[branch_id]
    for i in range(count):
        if i % 2 == 0:
            payload = dict(base_good)
            payload["case_seq"] = i
            cases.append((payload, True))
        else:
            payload = dict(base_bad)
            payload["case_seq"] = i
            if i % 5 == 1 and branch_id == "BR-01":
                payload = {"patient_coordinates_exposed": True, "case_seq": i}
            elif i % 5 == 1 and branch_id == "BR-02":
                payload = {"individual_targeting": True, "dark_figure_disclosed": True, "case_seq": i}
            cases.append((payload, False))
    return cases


def run_human_branch_diagnostic_batch(count_per_branch: int = 200) -> dict[str, Any]:
    human_doc = load_human_branches()
    per_branch: dict[str, dict[str, Any]] = {}
    total_checked = 0
    total_passed = 0
    for branch in human_doc["branches"]:
        bid = branch["branch_id"]
        cases = _branch_diagnostic_cases(bid, count_per_branch)
        passed = 0
        for payload, expected_valid in cases:
            res = validate_human_geography_case(bid, payload)
            if res["valid"] == expected_valid:
                passed += 1
        total_checked += len(cases)
        total_passed += passed
        per_branch[bid] = {
            "checked": len(cases),
            "passed": passed,
            "failed": len(cases) - passed,
            "batch_status": "DIAGNOSTIC_BATCH_ONLY",
            "max_axis_target": 2000,
        }
    return {
        "batch_label": "DIAGNOSTIC_BATCH_ONLY",
        "axis_id": "Q16",
        "branch_count": len(per_branch),
        "total_checked": total_checked,
        "total_passed": total_passed,
        "all_passed": total_checked == total_passed,
        "per_branch": per_branch,
    }


def verify_physical_geoscience_catalog() -> dict[str, Any]:
    cards_doc = json.loads((ROOT / "knowledge/quality/branch_coverage_cards.json").read_text(encoding="utf-8"))
    expected = sorted(
        b["branch_id"] for b in cards_doc["branches"]
        if b.get("axis_id") in ("Q17", "Q10", "Q12")
    )
    phys_doc = load_physical_geoscience_branches()
    actual = sorted(b["branch_id"] for b in phys_doc.get("branches", []))
    required_keys = {
        "branch_id", "axis_id", "title_ar", "title_en", "title_fr", "title_es",
        "research_routes", "open_primary_sources", "geolex_concepts",
        "methods_and_equations", "gis_options", "worked_examples",
        "error_matrix", "privacy_and_ethics_guards", "report_and_review_templates",
        "diagnostic_batch_plan",
    }
    missing_fields: list[str] = []
    for b in phys_doc.get("branches", []):
        absent = sorted(required_keys - set(b.keys()))
        if absent:
            missing_fields.append(f"{b.get('branch_id')}:{absent}")
        if not b.get("open_primary_sources") or not b.get("methods_and_equations") or not b.get("error_matrix"):
            missing_fields.append(f"{b.get('branch_id')}:empty_core_lists")
    return {
        "valid": expected == actual and not missing_fields,
        "expected_count": len(expected),
        "actual_count": len(actual),
        "expected_ids": expected,
        "actual_ids": actual,
        "missing_fields": missing_fields,
    }


def run_physical_geoscience_diagnostic_batch(count_per_branch: int = 200) -> dict[str, Any]:
    phys_doc = load_physical_geoscience_branches()
    valid_tpl: dict[str, Any] = {
        "BR-17": {"blind_regional_transfer": False, "environmental_determinism": False},
        "BR-18": {"susceptibility_only": True, "labeled_as_risk": False},
        "BR-19": {"claimed_wmo_normal": True, "record_years": 30},
        "BR-20": {"dsm_claimed_as_bare_earth_dtm": False, "missing_vertical_units": False},
        "BR-21": {"sand_pct": 40, "silt_pct": 35, "clay_pct": 25},
        "BR-22": {"gbif_claimed_as_true_absence_or_abundance": False},
        "BR-23": {"vertical_datum": "MSL", "merged_with_datum": "MSL"},
        "BR-25": {"strike_deg": 120, "convention": "RHR", "scale_denominator": 50000},
        "BR-26": {"lod_zeroed": False, "unconstrained_inversion_claimed_unique": False},
        "BR-27": {"single_spectral_index_sufficient": False, "crs_declared": True},
        "BR-28": {"ahp_cr": 0.06},
        "BR-30": {"military_or_individual_targeting": False},
    }
    bad_tpl: dict[str, Any] = {
        "BR-17": {"blind_regional_transfer": True},
        "BR-18": {"susceptibility_only": True, "labeled_as_risk": True},
        "BR-19": {"claimed_wmo_normal": True, "record_years": 12},
        "BR-20": {"dsm_claimed_as_bare_earth_dtm": True},
        "BR-21": {"sand_pct": 50, "silt_pct": 50, "clay_pct": 20},
        "BR-22": {"gbif_claimed_as_true_absence_or_abundance": True},
        "BR-23": {"vertical_datum": "LAT", "merged_with_datum": "MSL"},
        "BR-25": {"scale_denominator": 250000, "foundation_safety_claimed": True},
        "BR-26": {"lod_zeroed": True},
        "BR-27": {"single_spectral_index_sufficient": True},
        "BR-28": {"ahp_cr": 0.24},
        "BR-30": {"military_or_individual_targeting": True},
    }
    per_branch: dict[str, dict[str, Any]] = {}
    total_checked = 0
    total_passed = 0
    for branch in phys_doc["branches"]:
        bid = branch["branch_id"]
        passed = 0
        for i in range(count_per_branch):
            expected_valid = (i % 2 == 0)
            payload = dict(valid_tpl[bid] if expected_valid else bad_tpl[bid])
            payload["case_seq"] = i
            if not expected_valid and i % 5 == 1 and bid == "BR-25":
                payload = {"strike_deg": 45, "case_seq": i}
            elif not expected_valid and i % 5 == 1 and bid == "BR-19":
                payload = {"reanalysis_claimed_as_gauge": True, "case_seq": i}
            res = validate_physical_geoscience_case(bid, payload)
            if res["valid"] == expected_valid:
                passed += 1
        total_checked += count_per_branch
        total_passed += passed
        per_branch[bid] = {
            "checked": count_per_branch,
            "passed": passed,
            "failed": count_per_branch - passed,
            "batch_status": "DIAGNOSTIC_BATCH_ONLY",
            "max_axis_target": 2000,
        }
    return {
        "batch_label": "DIAGNOSTIC_BATCH_ONLY",
        "axes": ["Q17", "Q10", "Q12"],
        "branch_count": len(per_branch),
        "total_checked": total_checked,
        "total_passed": total_passed,
        "all_passed": total_checked == total_passed,
        "per_branch": per_branch,
    }


if __name__ == "__main__":
    summary = {
        "human_catalog": verify_human_branch_catalog(),
        "human_diagnostic_batch": run_human_branch_diagnostic_batch(200),
        "physical_geoscience_catalog": verify_physical_geoscience_catalog(),
        "physical_geoscience_diagnostic_batch": run_physical_geoscience_diagnostic_batch(200),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))

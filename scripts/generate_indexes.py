# -*- coding: utf-8 -*-
"""Generate all canonical SIRAG cross-indexes from single sources of truth (§11 & §7.6)."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "knowledge/indexes/master_indexes.json"


def _read_json(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def build_master_indexes() -> dict:
    axes = _read_json("knowledge/quality/axes_registry.json")
    branches = _read_json("knowledge/quality/branch_coverage_cards.json")
    geolex_sum = _read_json("knowledge/geolex/summary.json")
    acronyms = _read_json("knowledge/geolex/acronyms.json")
    methods = _read_json("knowledge/methodologies/plan-method-index.json")
    tracks = _read_json("knowledge/geoscience/tracks.json")
    dom_reg = _read_json("knowledge/domains/domain-registry.json")
    wf_geo = _read_json("knowledge/geoscience/workflows_geo_w01_18.json")
    wf_hg = _read_json("knowledge/domains/workflows_hg_w01_16.json")
    sources_man = _read_json("libraries/data-source-registry/sources_manifest.json")
    v2_refs = _read_json("libraries/data-source-registry/v2_sources_r01_r60.json")
    ev_tiers = _read_json("core/evidence-contracts/evidence-tiers.json")
    extras = _read_json("core/capability-discovery/extras.json")
    platforms = _read_json("plugins/platforms.json")

    country_profiles_path = ROOT / "knowledge/hydraulics/country_profiles.json"
    country_profiles = _read_json("knowledge/hydraulics/country_profiles.json")["profiles"] if country_profiles_path.is_file() else []

    gw_idx_path = ROOT / "knowledge/groundwater/research_indexes.json"
    gw_indexes = _read_json("knowledge/groundwater/research_indexes.json") if gw_idx_path.is_file() else {}
    human_br_path = ROOT / "knowledge/branches/human_geography_branches.json"
    phys_br_path = ROOT / "knowledge/branches/physical_geoscience_branches.json"
    human_branches = _read_json("knowledge/branches/human_geography_branches.json")["branches"] if human_br_path.is_file() else []
    phys_branches = _read_json("knowledge/branches/physical_geoscience_branches.json")["branches"] if phys_br_path.is_file() else []

    method_list = methods if isinstance(methods, list) else methods.get("methods", [])
    tpl_files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "templates").rglob("*") if p.is_file())
    pack_dirs = sorted(p.name for p in (ROOT / "knowledge/translation/packs").iterdir() if p.is_dir())

    index_doc = {
        "schema_version": "2.0.0",
        "generated_from_single_source": True,
        "facets": {
            "by_domain": {
                "primary_domains": geolex_sum.get("by_primary_domain", {}),
                "domain_packs": [p["pack_id"] for p in dom_reg.get("packs", [])],
                "geoscience_tracks": [t["track_id"] for t in tracks.get("tracks", [])],
            },
            "by_concept": {
                "total_unique_concepts": geolex_sum.get("total_unique_concepts", 0),
                "source_file": "knowledge/geolex/concepts.jsonl",
            },
            "by_language": {
                "translation_packs": pack_dirs,
                "geolex_language_coverage": geolex_sum.get("language_coverage", {}),
            },
            "by_research_method": {
                "total_methods": len(method_list),
                "method_ids": [m.get("method_id") for m in method_list],
            },
            "by_country_jurisdiction": {
                "profile_codes": [c.get("jurisdiction") for c in country_profiles] or ["SA", "AE-AbuDhabi", "AE-Dubai", "AE-other", "EG", "QA", "OM", "KW", "BH"],
                "status": "ACTIVE_WITH_LOCAL_CODE_GATES",
            },
            "by_dataset": {
                "sources_manifest_count": len(sources_man.get("sources", [])),
                "v2_reference_sources_count": len(v2_refs.get("sources", [])),
            },
            "by_engine": {
                "extras": sorted(extras.get("extras", {}).keys()),
                "platforms": [p["id"] for p in platforms],
            },
            "by_workflow": {
                "geoscience_workflows": [w.get("workflow_id") for w in wf_geo.get("workflows", [])],
                "domain_workflows": [w.get("workflow_id") for w in wf_hg.get("workflows", [])],
            },
            "by_report_type": [
                "research-paper", "masters-thesis", "doctoral-dissertation", "research-proposal",
                "literature-review", "systematic-review", "scoping-review", "case-study",
                "scientific-report", "hydrology-drainage-report", "groundwater-report",
                "data-source-portal-report", "geographic-atlas", "conference-paper",
            ],
            "by_evidence_level": list(ev_tiers.get("tiers", {}).keys()),
            "by_open_license_status": dict(Counter(s.get("disposition", "UNKNOWN") for s in sources_man.get("sources", []))),
            "by_benchmark_coverage": {
                "axes_count": len(axes.get("axes", [])),
                "total_minimum_cases": axes.get("total_minimum_cases", 42000),
                "branch_cards_count": len(branches.get("branches", [])),
            },
            "by_acronym": {
                "count": acronyms.get("acronym_count", len(acronyms.get("entries", []))),
                "source_file": "knowledge/geolex/acronyms.json",
            },
            "by_geographical_entity": {
                "gazetteer_file": "knowledge/arabic/diacritization/geographical_names/gazetteer.json",
                "geoscience_entities_file": "knowledge/geoscience/geoscience_entities.jsonl",
            },
            "by_scientific_question": {
                "branches": [b["branch_id"] for b in branches.get("branches", [])],
                "groundwater_research_subfields": 10,
            },
            "by_major_research_field": {
                "major_fields": [
                    "physical_geography",
                    "human_geography",
                    "groundwater_hydrogeology_research",
                    "surface_hydrology_hydraulics",
                    "geomatics_geoai_interdisciplinary",
                ],
                "branch_cards": [b["branch_id"] for b in branches.get("branches", [])],
                "human_branch_packs": [b["branch_id"] for b in human_branches],
                "physical_geoscience_branch_packs": [b["branch_id"] for b in phys_branches],
            },
            "by_scientific_linguistic_error": {
                "arabic_rules": "knowledge/terminology/arabic-proofreading-rules.json",
                "rhetoric_syntax": "knowledge/terminology/arabic-rhetoric-syntax-rules.json",
                "cartographic_errors": "knowledge/geospatial-research/cartographic-error-bank.jsonl",
                "methodological_traps": "scripts/geolex/domain_qa.py",
            },
            "by_template_and_report": tpl_files,
            "by_source_with_update_date": {
                "verified_date": v2_refs.get("verified_date"),
                "r_sources": [{"id": s["id"], "status": s["status"], "url": s["url"]} for s in v2_refs.get("sources", [])],
            },
        },
        "groundwater_research_indexes": gw_indexes,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(index_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"output": str(OUT_PATH), "facet_count": len(index_doc["facets"]), "concepts": geolex_sum.get("total_unique_concepts")}


if __name__ == "__main__":
    print(json.dumps(build_master_indexes(), ensure_ascii=False, indent=2))

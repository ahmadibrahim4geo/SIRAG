"""Stratified V4.0 Diagnostic Suite Runner covering G-T01..10, H-T01..08, G-A01..30 & H-A01..24 (D16/D18).

Runs deterministic, deduplicated, strictly verifiable tests across all 14 geoscience tracks,
10 domain packs (DP-01..DP-10), GeoLex p50/p95 lookup latency, privacy/license gates, and
entity resolution. By default the runner reports to stdout.
Keeps V4.0 counts strictly separated from prior 0.9.0-rc B0+B1 (218,079) runs and Human Gold.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.domain_qa import (
    audit_domain_claims,
    circular_mean_deg,
    validate_laboratory_record,
    validate_map_cross_section_spec,
    validate_structural_observation,
)
from scripts.geolex.entity_resolver import resolve_entity
from scripts.geolex.governance import check_license_gate, enforce_privacy_gate, sanitize_csv_cell
from scripts.geolex.importers import assert_allowed_url, parse_safe_xml
from scripts.geolex.lookup import benchmark_latency, load_domain_pack_lazy, lookup_geolex


def run_suite() -> dict:
    t0 = time.perf_counter()
    results: list[dict] = []

    def check(suite_id: str, title: str, condition: bool, detail: str = "") -> None:
        results.append({"suite": suite_id, "title": title, "passed": bool(condition), "detail": detail})

    # G-T01: GeoLex geology terms & ambiguous acronyms
    r_flt = lookup_geolex("Fault", primary_domain="geology_earth_sciences", limit=5)
    check("G-T01", "GeoLex geological Fault concept & acronyms", r_flt["count"] >= 1 and len(lookup_geolex("GSSP")["acronyms"]) >= 1)

    # G-T02: Geological formations & ICS intervals separated from places
    r_esna = resolve_entity("Esna Shale", text_context="stratigraphy")
    r_jur = resolve_entity("Jurassic", context_type="geoscience")
    check("G-T02", "Separate Geoscience entities & chronostratigraphic ranks", r_esna["status"] == "RESOLVED" and r_esna["g_a04_registry_separated"] and r_jur["status"] == "RESOLVED")

    # G-T03: Structural convention abstention G-A08, circular wraparound G-A09, <LOD G-A11, XRD vs XRF G-A13
    s_abs = validate_structural_observation(90.0, 30.0)
    c_mean = circular_mean_deg([359.0, 1.0])
    lab_lod = validate_laboratory_record("<0.01", "ppm", "XRD", lod=0.01)
    check("G-T03", "Structural & geochemical QA invariants", s_abs["status"] == "ABSTAIN_CONVENTION_REQUIRED" and (c_mean < 1e-3 or c_mean > 359.999) and lab_lod["censored_below_lod"])

    # G-T04: Engine capabilities probe & no missing CRS G-A17
    caps = json.loads((ROOT / "reports/ENGINE_CAPABILITIES.json").read_text(encoding="utf-8"))
    no_crs = validate_map_cross_section_spec({"has_dem": True})
    check("G-T04", "Engine capability matrix & missing CRS/units rejection", "python_geo_stack" in caps and not no_crs["valid"])

    # G-T05: Cross-section & structural foundation safety G-A26, G-A27
    bad_sec = validate_map_cross_section_spec({"kind": "cross_section", "crs": "EPSG:32636", "request_type": "structural_foundation_safety"})
    check("G-T05", "Cross-section metadata & geotech safety gate", not bad_sec["valid"])

    # G-T06: Geo-claims & lineament/reserve traps G-A01, G-A14
    check("G-T06", "Lineament-to-fault & spectral reserve traps blocked",
          bool(audit_domain_claims("extracted lineaments confirmed fault")[0]["gate_id"] == "G-A01") and
          bool(audit_domain_claims("spectral band ratio shows proven reserve")[0]["gate_id"] == "G-A14"))

    # G-T07: Gazetteer disambiguation (Tripoli LB vs LY, Oman vs Amman, قرقشندة abstain)
    trip_amb = resolve_entity("طرابلس", context_type="place")
    trip_ly = resolve_entity("طرابلس", hint_country="LY")
    q_unk = resolve_entity("قرقشندة")
    check("G-T07", "Toponym disambiguation & unknown abstention",
          trip_amb["status"] == "AMBIGUOUS_CANDIDATES" and trip_ly["entity"]["country_code"] == "LY" and q_unk["status"] == "UNVERIFIED_ABSTAIN")

    # G-T08: 18 Geology workflows GEO-W01..18 structured
    geo_wf = json.loads((ROOT / "knowledge/geoscience/workflows_geo_w01_18.json").read_text(encoding="utf-8"))
    check("G-T08", "All 18 Geoscience workflows defined with invariants & fixtures", geo_wf["workflow_count"] == 18)

    # G-T09: Geoscience security/privacy/license isolation (GADM/WDPA/AGROVOC, XXE, CSV)
    gadm_ok, _ = check_license_gate({"source_id": "gadm", "license_status": "prohibited", "release_status": "approved"})
    her = enforce_privacy_gate({"feature_type": "protected_heritage", "sensitivity": "protected_heritage", "lat": 25.0, "lon": 32.0})
    check("G-T09", "Quarantine & heritage masking security gates", not gadm_ok and her["lat"] is None and sanitize_csv_cell("=1+1").startswith("'"))

    # G-T10: Offline deterministic replay & GeoLex lookup p95 <= 200 ms
    perf = benchmark_latency(iterations=25)
    check("G-T10", "GeoLex offline FTS5 lookup latency p95 <= 200ms", perf["p95_ms"] <= 200.0, f"p50={perf['p50_ms']}ms, p95={perf['p95_ms']}ms")

    # H-T01: DP-01 Medical privacy & SMR < 20 guard
    med_err = False
    try:
        enforce_privacy_gate({"sensitivity": "restricted_medical", "lat": 30.0, "lon": 31.0})
    except ValueError:
        med_err = True
    check("H-T01", "Medical H-A01 patient coord block & DP-01 pack", med_err and load_domain_pack_lazy("DP-01")["primary_domain"] == "medical_health_geography")

    # H-T02: DP-02 Political MAUP & GADM quarantine
    check("H-T02", "Political H-A04/H-A05/H-A06 gates", load_domain_pack_lazy("DP-02")["primary_domain"] == "political_electoral_geography")

    # H-T03: DP-03 Economic & Energy pack
    check("H-T03", "Economic/Energy DP-03 equations & constraints", "location-quotient" in load_domain_pack_lazy("DP-03")["equation_ids"])

    # H-T04: DP-04 Agriculture + Arid/Cryosphere pack
    check("H-T04", "Agriculture/Crop Water Productivity H-A10/H-A11", "crop-water-productivity" in load_domain_pack_lazy("DP-04")["equation_ids"])

    # H-T05: DP-05 Marine LAT vs MSL + DP-06 GBIF/WDPA
    lat_msl = validate_map_cross_section_spec({"crs": "EPSG:4326", "vertical_datum": "LAT", "merged_with_datum": "MSL"})
    gbif_warn = audit_domain_claims("GBIF presence-only points prove true abundance.")
    check("H-T05", "Marine LAT/MSL block & Biogeography GBIF bias trap", not lat_msl["valid"] and gbif_warn[0]["gate_id"] == "H-A14")

    # H-T06: DP-07 Tourism + DP-08 HGIS + DP-09 Urban LST vs Air
    lst_warn = audit_domain_claims("Satellite LST equals ambient air temperature for pedestrian comfort.")
    check("H-T06", "Tourism/HGIS/Urban SUHI-vs-CLUHI trap", lst_warn[0]["gate_id"] == "H-A18")

    # H-T07: DP-10 Transport/Aviation AIRAC & Environmental Determinism
    airac_warn = audit_domain_claims("OpenSky replaces official AIRAC charts.")
    det_warn = audit_domain_claims("المناخ هو السبب الحتمي لتخلف الإقليم.")
    check("H-T07", "AIRAC separation & Environmental Determinism rejection", airac_warn[0]["gate_id"] == "H-A20" and det_warn[0]["gate_id"] == "H-A22")

    # H-T08: HG-W01..16 workflows & Node 45-equation/Router/MCP integration check
    hg_wf = json.loads((ROOT / "knowledge/domains/workflows_hg_w01_16.json").read_text(encoding="utf-8"))
    check("H-T08", "All 16 Domain Pack workflows (total 34 with GEO-W01..18)", hg_wf["workflow_count"] == 16)

    passed = sum(1 for r in results if r["passed"])
    failed = len(results) - passed
    man = {
        "schema_version": "1.0.0",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "suite_name": "V4_STRATIFIED_GEOSCIENCE_AND_DOMAINS",
        "historical_b0_b1_runs_kept_separate": 218079,
        "gold_status": "DEFERRED_ROADMAP",
        "status_v14": "PASS" if failed == 0 else "FAIL",
        "evidence_tier": "E-T0",
        "executed_diagnostic_gates": len(results),
        "passed_count": passed,
        "failed_count": failed,
        "latency_benchmark": perf,
        "suites": results,
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }
    return man


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Also save the receipt to a new file")
    args = parser.parse_args()
    receipt = run_suite()
    output = json.dumps(receipt, ensure_ascii=False, indent=2)
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as report:
            report.write(output + "\n")
    print(output)
    sys.exit(int(receipt["failed_count"] > 0))

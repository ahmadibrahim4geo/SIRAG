"""AUD-04 regression tests: strict Arabic equivalent attestation, hard negatives, polysemy preservation, and schema parsing."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import p13_wp18_core_and_pairs_attestation as wp18  # type: ignore


class Aud04GeoLexAttestationTests(unittest.TestCase):
    def test_english_only_source_never_grants_arabic_attestation(self) -> None:
        rec = {
            "concept_id": "test:en-only",
            "primary_domain": "gis_spatial_analysis",
            "terms": {
                "en": {"preferred": "Hydrologic unit"},
                "ar": {"preferred": "وحدة هيدرولوجية", "term_status": "proposed"},
            },
            "sources": [
                {"source_id": "openalex", "locator": "T99999"},
                {"source_id": "macrostrat", "locator": "M123"},
                {"source_id": "sirag-original", "locator": "internal"},
            ],
        }
        res = wp18.classify_concept_attestation(rec, {}, {})
        self.assertEqual(res["attestation_tier"], "CONCEPT_SOURCE_PRESENT")
        self.assertEqual(res["independent_ar_origins"], [])

    def test_duplicate_origin_never_grants_source_corroborated(self) -> None:
        rec = {
            "concept_id": "test:dup-origin",
            "primary_domain": "gis_spatial_analysis",
            "terms": {
                "en": {"preferred": "Aquifer"},
                "ar": {"preferred": "خزان جوفي", "term_status": "source_imported"},
            },
            "sources": [
                {"source_id": "wikidata", "locator": "Q208791"},
                {"source_id": "wikidata", "locator": "Q208791-alt"},
            ],
        }
        res = wp18.classify_concept_attestation(rec, {}, {})
        self.assertEqual(res["attestation_tier"], "AR_EQUIVALENT_ATTESTED")
        self.assertEqual(res["independent_ar_origins"], ["WIKIDATA"])

    def test_two_independent_agreeing_arabic_sources_grant_corroborated(self) -> None:
        rec = {
            "concept_id": "test:corrob",
            "primary_domain": "remote_sensing",
            "terms": {
                "en": {"preferred": "Remote sensing"},
                "ar": {"preferred": "الاستشعار عن بُعد", "term_status": "source_imported"},
            },
            "sources": [{"source_id": "wikidata", "locator": "Q199687"}],
        }
        iso = {"remote sensing": {"iso_id": "379", "en": "Remote sensing", "ar": "استشعار عن بعد"}}
        res = wp18.classify_concept_attestation(rec, iso, {})
        self.assertEqual(res["attestation_tier"], "SOURCE_CORROBORATED")
        self.assertEqual(res["independent_ar_origins"], ["ISO_TC211_MLGT", "WIKIDATA"])

    def test_divergent_arabic_triggers_conflict_and_preserves_polysemy(self) -> None:
        rec = {
            "concept_id": "sirag:geolex:population-2",
            "primary_domain": "urban_population_services",
            "terms": {
                "en": {"preferred": "population"},
                "ar": {"preferred": "السكان", "term_status": "proposed"},
            },
            "sources": [{"source_id": "sirag-original", "locator": "seed"}],
        }
        iso = {"population": {"iso_id": "341", "en": "population", "ar": "مجموع"}}
        res = wp18.classify_concept_attestation(rec, iso, {})
        self.assertEqual(res["attestation_tier"], "CONFLICT")
        rev = wp18.classify_iso_conflict(res)
        self.assertEqual(rev["classification"], "DOMAIN_POLYSEMY_PRESERVED")
        self.assertTrue(rev["preserve_geolex_preferred"])
        self.assertFalse(rev["add_iso_as_alt_variant"])

    def test_canonical_receipt_has_real_term_statuses_not_unknown(self) -> None:
        receipt = json.loads((ROOT / "execution/P13/receipt_WP-18.json").read_text(encoding="utf-8"))
        dist = receipt["corpus_wide_20263_honest_audit"]["canonical_ar_term_status_distribution"]
        self.assertNotIn("UNKNOWN", dist)
        self.assertGreater(dist.get("unresolved", 0), 0)
        self.assertLessEqual(dist.get("unresolved", 0), 17954)
        self.assertGreaterEqual(dist.get("source_imported", 0), 1252)
        self.assertEqual(sum(dist.values()), 20263)
        self.assertEqual(receipt["expert_reviewed_count"], 0)


if __name__ == "__main__":
    unittest.main()

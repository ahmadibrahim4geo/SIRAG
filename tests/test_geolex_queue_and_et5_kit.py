"""Regression tests for GeoLex human-review queue exporter (R1) and E-T5 human Gold kit (R4/R7)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "geolex"))

import e_t5_adjudication_kit as et5  # type: ignore
import export_translation_queue as geolex_q  # type: ignore


class GeoLexQueueAndET5KitTests(unittest.TestCase):
    def test_geolex_queue_preserves_honest_canonical_counts(self) -> None:
        audit = geolex_q.audit_geolex_queue()
        self.assertEqual(audit["total_concepts"], 23261)
        self.assertEqual(audit["arabic_equivalents_present"], 23261)
        self.assertEqual(audit["unresolved_english_placeholders"], 0)
        self.assertEqual(audit["human_adjudicated_count"], 0)
        self.assertGreater(len(audit["total_by_domain"]), 20)

    def test_geolex_priority_batch_export_and_human_validation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            jpath = Path(td) / "batch.jsonl"
            cpath = Path(td) / "batch.csv"
            fixture = Path(td) / "unresolved_fixture.jsonl"
            sample_rows = [
                f'{{"concept_id":"sirag:geolex:fx-{i}","primary_domain":"gis_spatial_analysis","terms":{{"en":{{"preferred":"term {i}"}},"ar":{{"preferred":"term {i}","term_status":"unresolved","needs_arabic_translation":true}}}}}}'
                for i in range(20)
            ]
            fixture.write_text("\n".join(sample_rows) + "\n", encoding="utf-8")
            res = geolex_q.export_priority_batch(concepts_path=fixture, limit=15, out_jsonl=jpath, out_csv=cpath)
            self.assertEqual(res["exported_count"], 15)
            self.assertTrue(jpath.is_file() and cpath.is_file())
            self.assertEqual(len(jpath.read_text(encoding="utf-8").splitlines()), 15)

        # AI/machine rater must be rejected
        bad = geolex_q.validate_human_adjudication_record({
            "concept_id": "sirag:geolex:test-1",
            "proposed_ar_preferred": "مستجمع مائي",
            "attestation_source": "ISO",
            "reviewer_id": "ai",
            "review_decision": "APPROVED",
        })
        self.assertFalse(bad["valid"])

        good = geolex_q.validate_human_adjudication_record({
            "concept_id": "sirag:geolex:test-1",
            "proposed_ar_preferred": "مستجمع مائي",
            "attestation_source": "ISO TC211 MLGT + Arab Geographers Glossary",
            "reviewer_id": "dr_geographer_01",
            "review_decision": "APPROVED",
        })
        self.assertTrue(good["valid"])

    def test_et5_adjudication_kit_rejects_ai_and_computes_kappa(self) -> None:
        empty = et5.evaluate_adjudication_batch([])
        self.assertEqual(empty["verified_human_gold_records"], 0)

        ai_batch = et5.evaluate_adjudication_batch([
            {"item_id": "1", "rater_a_id": "llm_judge", "rater_a_label": "PASS", "rater_b_id": "human_02", "rater_b_label": "PASS"}
        ])
        self.assertEqual(ai_batch["verified_human_gold_records"], 0)

        human_batch = et5.evaluate_adjudication_batch([
            {"item_id": "1", "rater_a_id": "prof_a", "rater_a_label": "PASS", "rater_b_id": "prof_b", "rater_b_label": "PASS"},
            {"item_id": "2", "rater_a_id": "prof_a", "rater_a_label": "FAIL", "rater_b_id": "prof_b", "rater_b_label": "FAIL"},
            {"item_id": "3", "rater_a_id": "prof_a", "rater_a_label": "PASS", "rater_b_id": "prof_b", "rater_b_label": "FAIL", "adjudicator_id": "prof_c"},
            {"item_id": "4", "rater_a_id": "prof_a", "rater_a_label": "PASS", "rater_b_id": "prof_b", "rater_b_label": "PASS"},
        ])
        self.assertEqual(human_batch["status"], "PASS")
        self.assertEqual(human_batch["verified_human_gold_records"], 4)
        self.assertEqual(human_batch["observed_agreement"], 0.75)
        self.assertEqual(human_batch["pabak"], 0.5)


if __name__ == "__main__":
    unittest.main()

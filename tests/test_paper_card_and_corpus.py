# -*- coding: utf-8 -*-
"""Tests for S2 Paper Card Deterministic Verifier & Local Page-Marked FTS5 Corpus."""
import tempfile
import unittest
from pathlib import Path

from scripts.paper_card_verifier import (
    build_review_packet,
    entailment_gate,
    safe_eval,
    verify_paper_card,
)
from scripts.local_paper_corpus import (
    convert_to_page_marked_markdown,
    grade_pages,
    index_documents,
    query_corpus,
    reciprocal_rank_fusion,
)


SAMPLE_MD = """<!-- page: 1 -->
# Cairo Urban Heat Island Study

Mean summer air temperature increased from 26.1 to 27.4 degC across 12 stations.
Table 1 summarizes station anomalies.

<!-- page: 2 -->
NDVI median dropped from 0.48 to 0.41 in the eastern Nile Delta during 2023.
دراسة الجزر الحرارية في القاهرة الكبرى باستخدام ERA5.
"""


class TestPaperCardAndLocalCorpus(unittest.TestCase):
    def test_verified_claim_and_derived_arithmetic(self):
        card = {
            "paper": "cairo_uhi.md",
            "title": "Cairo UHI",
            "claims": [
                {
                    "id": "c1",
                    "kind": "result",
                    "claim": "Temperature rose from 26.1 to 27.4 degC (a delta of 1.3 degC).",
                    "evidence": [{"page": 1, "quote": "increased from 26.1 to 27.4 degC", "numbers": ["26.1", "27.4"]}],
                    "derived_numbers": [{"value": "1.3", "from": "27.4 - 26.1"}],
                }
            ],
        }
        res = verify_paper_card(card, SAMPLE_MD)
        self.assertEqual(res["status"], "VERIFIED_AWAITING_REVIEW")
        self.assertEqual(res["results"][0]["status"], "verified")
        self.assertFalse(res["results"][0]["accepted"])

        # Merge independent reviewer verdict -> accepted
        merged = verify_paper_card(
            card,
            SAMPLE_MD,
            reviewer_verdicts={"c1": {"verdict": "supported", "reason": "Matches page 1 table and text"}},
        )
        self.assertEqual(merged["status"], "ACCEPTED")
        self.assertTrue(merged["results"][0]["accepted"])

        pkt = build_review_packet(card, SAMPLE_MD)
        self.assertIn("Claim `c1`", pkt)

    def test_catches_bad_number_bad_derivation_and_missing_page(self):
        card = {
            "paper": "cairo_uhi.md",
            "claims": [
                {
                    "id": "bad_num",
                    "claim": "Temperature rose from 26.1 to 29.9 degC.",
                    "evidence": [{"page": 1, "quote": "increased from 26.1 to 27.4 degC", "numbers": ["26.1", "29.9"]}],
                },
                {
                    "id": "bad_deriv",
                    "claim": "Temperature delta was 5.0 degC.",
                    "evidence": [{"page": 1, "quote": "increased from 26.1 to 27.4 degC", "numbers": ["26.1", "27.4"]}],
                    "derived_numbers": [{"value": "5.0", "from": "27.4 - 26.1"}],
                },
                {
                    "id": "missing_pg",
                    "claim": "Page 9 claims zero change.",
                    "evidence": [{"page": 9, "quote": "zero change", "numbers": []}],
                },
            ],
        }
        res = verify_paper_card(card, SAMPLE_MD)
        statuses = {r["id"]: r["status"] for r in res["results"]}
        self.assertEqual(statuses["bad_num"], "number-not-found")
        self.assertEqual(statuses["bad_deriv"], "bad-derivation")
        self.assertEqual(statuses["missing_pg"], "page-missing")
        self.assertEqual(res["accepted_count"], 0)

    def test_safe_eval_blocks_code_execution(self):
        self.assertAlmostEqual(safe_eval("27.4 - 26.1"), 1.3, places=6)
        with self.assertRaises(ValueError):
            safe_eval("__import__('os').system('echo hacked')")

    def test_local_fts5_corpus_and_ocr_quality_grading(self):
        q_scan = grade_pages(["", "short"])
        self.assertEqual(q_scan["grade"], "scan-poor")
        self.assertTrue(q_scan["ocr_recommended"])
        self.assertEqual(q_scan["ocr_route"], "adapters/ocr/ocr_router.py")

        with tempfile.TemporaryDirectory() as td:
            md_file = Path(td) / "cairo.md"
            md_file.write_text(SAMPLE_MD, encoding="utf-8")
            conv = convert_to_page_marked_markdown(md_file)
            self.assertEqual(conv["engine"], "passthrough_text")
            db = Path(td) / "corpus.sqlite"
            idx = index_documents(db, [{"doc_id": "cairo", "source_path": str(md_file)}])
            self.assertEqual(idx["documents_indexed"], 1)

            hits_en = query_corpus(db, "Nile Delta NDVI")
            self.assertGreaterEqual(hits_en["hits_count"], 1)
            self.assertEqual(hits_en["hits"][0]["page"], 2)

            hits_ar = query_corpus(db, "الجزر الحرارية القاهرة")
            self.assertGreaterEqual(hits_ar["hits_count"], 1)

        fused = reciprocal_rank_fusion([["d1", "d2"], ["d2", "d3"]])
        self.assertEqual(fused[0]["id"], "d2")

    def test_entailment_gate_provenance_fields_and_scaling(self):
        gate_skip = entailment_gate([
            {"id": "c1", "directly_verifiable": False, "unambiguously_attributed": True},
            {"id": "c2", "directly_verifiable": True, "unambiguously_attributed": False},
        ])
        self.assertFalse(gate_skip["run_fulltext_check"])
        self.assertEqual(gate_skip["checkable_ids"], [])

        card = {
            "paper": "cairo_uhi.md",
            "claims": [
                {
                    "id": "ok_bool_false",
                    "claim": "Temperature rose from 26.1 to 27.4 degC.",
                    "evidence": [{"page": 1, "quote": "increased from 26.1 to 27.4 degC", "numbers": ["26.1", "27.4"]}],
                    "provenance_fields": {
                        "mean_temp": {"target_text": "26.1 to 27.4", "row_anchor": "Mean summer air temperature"},
                        "has_bias_adjustment": {"boolean_value": False},
                    },
                },
                {
                    "id": "bad_prov",
                    "claim": "NDVI dropped from 0.48 to 0.41.",
                    "evidence": [{"page": 2, "quote": "NDVI median dropped from 0.48 to 0.41", "numbers": ["0.48", "0.41"]}],
                    "provenance_fields": {
                        "has_control": {"boolean_value": True},
                        "ndvi_cell": {"target_text": "0.48", "row_anchor": "Unrelated line"},
                    },
                },
            ],
        }
        res = verify_paper_card(card, SAMPLE_MD, doc_count=12)
        self.assertEqual(res["scaling_note"], "LIGHTWEIGHT_PASS_RECOMMENDED")
        self.assertEqual(res["rejected_records"], 1)
        self.assertEqual(res["ungrounded_field_counts"], {"has_control": 1, "ndvi_cell": 1})
        by_id = {r["id"]: r for r in res["results"]}
        self.assertEqual(by_id["ok_bool_false"]["status"], "verified")
        self.assertEqual(by_id["bad_prov"]["status"], "ungrounded-field")


if __name__ == "__main__":
    unittest.main()

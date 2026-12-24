import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from v10_geolex_audit_and_benchmark import run_p05_audit_benchmark_and_ablation


class P05GeoLexAuditAndRagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bench, cls.ablation = run_p05_audit_benchmark_and_ablation(write_reports=False)

    def test_p05_r01_lexical_audit_and_missing_arabic_recalculated_from_source(self):
        audit = self.bench["audit"]
        self.assertEqual(audit["unique_concepts"], 23261)
        self.assertEqual(audit["duplicate_concept_ids"], 0)
        ar = audit["arabic_coverage_recalculated"]
        self.assertEqual(ar["real_arabic_equivalents"] + ar["missing_arabic_unresolved"], 23261)
        self.assertEqual(ar["missing_arabic_unresolved"], 0)
        self.assertEqual(ar["missing_arabic_pct"], 0.0)
        self.assertEqual(ar["human_expert_reviewed_count"], 0)
        self.assertGreater(audit["unicode_preservation_in_source"]["records_preserving_original_hamzas"], 100)

    def test_p05_r06_v10_t052_fts5_rebuild_fallback_and_fresh_latency(self):
        fts = self.bench["fts5_rebuild_verification"]
        self.assertEqual(fts["concepts_indexed"], 23261)
        self.assertTrue(fts["matches_concepts_jsonl_total"])

        u = self.bench["unicode_and_fallback_verification"]
        self.assertGreaterEqual(u["hydraulic_head_hits"], 1)
        self.assertGreaterEqual(u["groundwater_hits"], 1)
        self.assertGreaterEqual(u["arabic_query_hits"], 1)
        self.assertEqual(u["fts5_absent_fallback_status"], "PASS")

        lat = self.bench["measured_latency_fresh"]
        self.assertFalse(lat["reused_historical_26ms"])
        self.assertGreater(lat["queries_executed"], 50)
        self.assertLess(lat["p95_ms"], 500.0)

    def test_v10_r19_t055_t056_t057_conditional_hybrid_rag_ablation_and_adr(self):
        strat = self.ablation["strategies"]
        # V10-T055: Measurable improvement over exact-only retrieval
        self.assertTrue(self.ablation["measurable_improvement_over_exact"])
        self.assertGreater(
            strat["hybrid_local_tfidf_metadata_rerank"]["recall_at_5"],
            strat["exact_only"]["recall_at_5"],
        )
        # V10-T056: Embeddings unavailable falls back cleanly to SQLite FTS5 with zero false claim
        fb = strat["embeddings_unavailable_fallback"]
        self.assertFalse(fb["embeddings_model_available"])
        self.assertFalse(fb["false_semantic_claim"])
        self.assertEqual(fb["fallback_engine"], "sqlite_fts5_local")
        # V10-T057: Zero degradation on Arabic terminology
        self.assertTrue(self.ablation["zero_arabic_regression"])
        # ADR defers external embeddings & Graph RAG
        adr = self.ablation["adr_decision"]
        self.assertFalse(adr["external_embeddings_enabled_by_default"])
        self.assertEqual(adr["graph_rag_status"], "DEFERRED_EXPERIMENTAL_P3")

    def test_p05_generated_json_artifacts_valid(self):
        for rel in (
            "execution/P05/geolex_lexical_audit_and_benchmark.json",
            "execution/P05/hybrid_rag_ablation_and_adr.json",
            "execution/P05/knowledge_manifest_and_crosswalk.json",
        ):
            p = ROOT / rel
            self.assertTrue(p.exists(), f"Missing P05 artifact: {rel}")
            self.assertIsInstance(json.loads(p.read_text(encoding="utf-8")), dict)


if __name__ == "__main__":
    unittest.main()

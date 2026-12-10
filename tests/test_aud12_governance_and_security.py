"""AUD-12 regression tests: critical overclaim gate, forbidden AI->Human-Gold promotion, missing denominator/locator rejection, and zero path leaks."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import overclaim_lint as ol  # type: ignore


class Aud12GovernanceAndSecurityTests(unittest.TestCase):
    def test_rejects_ai_critic_promotion_to_human_gold(self) -> None:
        bad = {
            "tier": "HUMAN_GOLD",
            "actor": {"kind": "ai"},
            "human_reviewed": False,
        }
        errs = ol.validate_claim_evidence_record(bad)
        self.assertTrue(any("FORBIDDEN_HUMAN_GOLD_PROMOTION" in e for e in errs))

    def test_rejects_citation_without_locator_and_claim_without_evidence(self) -> None:
        bad_cite = {"claim_id": "C-01", "claim_supported": True}
        errs = ol.validate_claim_evidence_record(bad_cite)
        self.assertTrue(any("MISSING_CITATION_LOCATOR" in e for e in errs))
        self.assertTrue(any("UNSUPPORTED_CLAIM_WITHOUT_EVIDENCE" in e for e in errs))

    def test_rejects_score_without_denominator(self) -> None:
        self.assertTrue(ol.validate_score_record({"precision": 0.99}))
        self.assertEqual(ol.validate_score_record({"precision": 0.99, "denominator": 100}), [])

    def test_zero_critical_violations_and_zero_user_path_leaks_in_p13_receipts(self) -> None:
        criticals = ol.scan_critical_receipts([ROOT / "execution", ROOT / "reports"])
        self.assertEqual(criticals, [], f"Found critical receipt/path violations: {criticals}")


if __name__ == "__main__":
    unittest.main()

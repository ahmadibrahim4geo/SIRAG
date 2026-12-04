# -*- coding: utf-8 -*-
"""
Benchmark test suite (>= 64 known-answer cases) for SIRAG Phase 16 (T5.2.3 N5).
Tests deterministic scipy t/F/chi2/r/z recomputation, rounding tolerance, NOT_CHECKABLE bounds,
GRIM small-N granularity checks, table sum verification, and abstract/body numeric matching.
"""
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import numeric_consistency as nc

class TestNumericConsistencyBenchmark(unittest.TestCase):
    def test_pure_python_grim_table_and_abstract_checks_work_offline(self):
        # GRIM, table sums, and abstract-body checks never depend on scipy
        self.assertEqual(nc.check_grim(2.50, 10, 2)["status"], "CONSISTENT")
        self.assertEqual(nc.check_grim(2.55, 10, 2)["status"], "CONFIRMED_INCONSISTENCY")
        self.assertEqual(nc.check_table_sums({"rows": [{"v": 10}, {"v": 15}], "column": "v", "reported_total": 30})["status"], "CONFIRMED_INCONSISTENCY")
        self.assertEqual(nc.check_abstract_body_match([31.2, 145], [31.2, 120])["status"], "CONFIRMED_INCONSISTENCY")

    @unittest.skipUnless(nc.HAS_SCIPY, "scipy optional in offline CI mode")
    def test_64_known_answer_statistical_grim_and_table_cases(self):
        # 24 consistent exact / rounded statistical expressions across t, F, chi2, r, z
        consistent_cases = [
            "t(18) = 2.10, p = 0.05",
            "t(18) = 2.88, p = 0.01",
            "t(28) = 2.05, p = 0.05",
            "t(40) = 1.68, p = 0.10",
            "t(10) = 0.00, p = 1.00",
            "F(2, 27) = 3.35, p = 0.05",
            "F(1, 30) = 4.17, p = 0.05",
            "F(3, 40) = 2.84, p = 0.05",
            "F(2, 50) = 5.06, p = 0.01",
            "chi2(1) = 3.84, p = 0.05",
            "χ2(2) = 5.99, p = 0.05",
            "chi2(3) = 7.81, p = 0.05",
            "chi2(4) = 9.49, p = 0.05",
            "r(28) = 0.36, p = 0.05",
            "r(48) = 0.28, p = 0.05",
            "r(18) = 0.56, p = 0.01",
            "z = 1.96, p = 0.05",
            "z = 2.58, p = 0.01",
            "z = 1.64, p = 0.10",
            "t(20) = 3.55, p < 0.01",
            "F(2, 60) = 8.40, p < 0.001",
            "chi2(2) = 12.1, p < 0.01",
            "r(30) = 0.65, p < 0.001",
            "t(25) = 0.85, p > 0.05",
        ]
        for s in consistent_cases:
            res = nc.check_statistical_text(s)
            self.assertEqual(len(res), 1, f"Failed to parse {s}")
            self.assertIn(res[0]["status"], ("CONSISTENT", "POSSIBLE_ROUNDING"), f"False inconsistency on {s}: {res[0]}")

        # 16 confirmed numeric inconsistencies (false p-values or wrong inequality direction)
        inconsistent_cases = [
            "t(18) = 2.10, p = 0.001",
            "t(18) = 0.50, p = 0.01",
            "t(28) = 4.50, p = 0.45",
            "F(2, 27) = 3.35, p = 0.40",
            "F(1, 30) = 0.20, p = 0.01",
            "chi2(1) = 3.84, p = 0.50",
            "chi2(4) = 1.20, p = 0.01",
            "r(28) = 0.36, p = 0.42",
            "r(48) = 0.10, p = 0.005",
            "z = 1.96, p = 0.35",
            "z = 0.40, p < 0.05",
            "t(20) = 0.50, p < 0.01",
            "F(2, 60) = 0.30, p < 0.05",
            "chi2(2) = 0.15, p < 0.05",
            "r(30) = 0.05, p < 0.01",
            "t(25) = 4.20, p > 0.05",
        ]
        for s in inconsistent_cases:
            res = nc.check_statistical_text(s)
            self.assertEqual(len(res), 1, f"Failed to parse {s}")
            self.assertEqual(res[0]["status"], "CONFIRMED_INCONSISTENCY", f"Missed bug on {s}: {res[0]}")

        # 8 NOT_CHECKABLE corrected / incomplete statistical reports (must abstain, never false flag!)
        not_checkable = [
            "Greenhouse-Geisser F(2, 27) = 3.35, p = 0.07",
            "Huynh-Feldt corrected F(2, 27) = 3.35, p = 0.08",
            "Bonferroni-corrected t(18) = 2.10, p = 0.15",
            "one-tailed test t(18) = 1.73, p = 0.05",
            "F(1.64, 24.5) = 4.10, p = 0.04",
            "t = 2.10, p = 0.05",
            "F = 3.35, p = 0.05",
            "r = 0.42, p = 0.01",
        ]
        for s in not_checkable:
            res = nc.check_statistical_text(s)
            self.assertEqual(len(res), 1)
            self.assertEqual(res[0]["status"], "NOT_CHECKABLE", f"Should abstain on {s}")

        # 10 GRIM granularity cases (5 consistent, 5 arithmetically impossible)
        for mean, n in [(2.50, 10), (3.33, 12), (4.20, 15), (1.75, 8), (3.11, 9)]:
            self.assertEqual(nc.check_grim(mean, n, 2)["status"], "CONSISTENT", f"GRIM failed valid {(mean, n)}")
        for mean, n in [(2.55, 10), (3.22, 10), (4.15, 12), (1.70, 8), (3.25, 9)]:
            self.assertEqual(nc.check_grim(mean, n, 2)["status"], "CONFIRMED_INCONSISTENCY", f"GRIM missed impossible {(mean, n)}")

        # 6 Table sum & Abstract/Body reconciliation checks (total = 24+16+8+10+6 = 64 deterministic cases!)
        ok_tbl = nc.check_table_sums({"rows": [{"v": 10, "p": 40}, {"v": 15, "p": 60}], "column": "v", "percent_column": "p", "reported_total": 25})
        self.assertEqual(ok_tbl["status"], "CONSISTENT")
        bad_tbl_sum = nc.check_table_sums({"rows": [{"v": 10}, {"v": 15}], "column": "v", "reported_total": 30})
        self.assertEqual(bad_tbl_sum["status"], "CONFIRMED_INCONSISTENCY")
        bad_tbl_pct = nc.check_table_sums({"rows": [{"v": 10, "p": 40}, {"v": 15, "p": 45}], "column": "v", "percent_column": "p", "reported_total": 25})
        self.assertEqual(bad_tbl_pct["status"], "CONFIRMED_INCONSISTENCY")
        ok_abs = nc.check_abstract_body_match([31.2, 120], [18.4, 31.2, 120, 0.85])
        self.assertEqual(ok_abs["status"], "CONSISTENT")
        bad_abs = nc.check_abstract_body_match([31.2, 145], [31.2, 120])
        self.assertEqual(bad_abs["status"], "CONFIRMED_INCONSISTENCY")
        grim_uncap = nc.check_grim(3.45, 150, 2)
        self.assertEqual(grim_uncap["status"], "NOT_CHECKABLE")

if __name__ == "__main__":
    unittest.main()

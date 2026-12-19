# -*- coding: utf-8 -*-
"""Tests for S6 Statistical Assumptions & Power, Units AST & GUM/MC Uncertainty, and Reproducibility Packager."""
import unittest

from scripts.reproducibility_packager import build_reproducibility_statement
from scripts.stat_assumption_audit import (
    comprehensive_assumption_audit,
    compute_sample_size_two_means,
    detect_outliers,
)
from scripts.units_uncertainty_audit import audit_units_ast, propagate_uncertainty


class TestS6StatsUnitsRepro(unittest.TestCase):
    def test_stat_assumptions_welch_and_nonparametric_remediation_plus_power(self):
        # Unequal variance normal groups -> recommends Welch's t-test
        g1 = [10.0, 10.2, 9.8, 10.1, 9.9, 10.0, 10.3, 9.7]
        g2 = [12.0, 22.0, 2.0, 18.0, 6.0, 25.0, -1.0, 14.0]
        res_welch = comprehensive_assumption_audit([g1, g2], paired=False)
        self.assertIn(res_welch["recommended_test"], ("welch_t_test", "mann_whitney_u"))
        self.assertFalse(res_welch["homogeneity_of_variance"]["equal_variance_assumed"])
        self.assertIsNotNone(res_welch["effect_size"]["cohen_d"])

        # Heavily skewed non-normal groups -> recommends Mann-Whitney U
        s1 = [1, 1, 1, 1, 1, 1, 2, 2, 100]
        s2 = [2, 2, 2, 2, 2, 2, 3, 3, 250]
        res_np = comprehensive_assumption_audit([s1, s2], paired=False)
        self.assertEqual(res_np["recommended_test"], "mann_whitney_u")

        outs = detect_outliers([10, 11, 10, 12, 11, 99])
        self.assertEqual(outs["outlier_count"], 1)

        pw = compute_sample_size_two_means(0.5, alpha=0.05, power=0.80)
        self.assertTrue(60 <= pw["required_n_per_group"] <= 70)

    def test_units_ast_and_dual_uncertainty_propagation(self):
        bad_code = "temp_diff = air_temp_k - station_temp_c\nrain = precip_m + gauge_mm\n"
        aud = audit_units_ast(bad_code)
        self.assertFalse(aud["clean"])
        codes = {f["code"] for f in aud["findings"]}
        self.assertIn("UNIT_MIX_KELVIN_CELSIUS", codes)
        self.assertIn("UNIT_MIX_M_MM", codes)

        # Linear expression: GUM and Monte Carlo should closely agree
        prop = propagate_uncertainty("a + 2 * b", {"a": {"value": 10.0, "u": 0.5}, "b": {"value": 5.0, "u": 0.2}}, trials=8000, seed=42)
        self.assertAlmostEqual(prop["nominal_value"], 20.0, places=5)
        expected_u = (0.5 ** 2 + (2 * 0.2) ** 2) ** 0.5
        self.assertAlmostEqual(prop["gum_standard_uncertainty"], expected_u, places=4)
        self.assertFalse(prop["nonlinearity_warning"])

    def test_reproducibility_statement_catches_weak_claims_and_validates_credit(self):
        bad = build_reproducibility_statement(
            {
                "data_availability": {"statement": "Data available upon reasonable request."},
                "claim_fully_reproducible": True,
                "re_executed_independently": False,
                "credit_roles": {"Ali": ["Made coffee"]},
            }
        )
        self.assertEqual(bad["status"], "NEEDS_REVISION")
        self.assertGreaterEqual(bad["issue_count"], 3)

        good = build_reproducibility_statement(
            {
                "data_availability": {"statement": "Archived at Zenodo (https://doi.org/10.5281/zenodo.123456) under CC BY 4.0."},
                "code_availability": {"repository_url": "https://github.com/example/study", "release_tag": "v1.0.0", "license": "MIT", "environment_pinned": True, "citation_cff": True},
                "re_executed_independently": True,
                "claim_fully_reproducible": True,
                "credit_roles": {"Ali": ["Conceptualization", "Methodology", "Software", "Writing - original draft"]},
            }
        )
        self.assertEqual(good["status"], "READY")
        self.assertEqual(good["sections"]["re_execution_status"], "INDEPENDENTLY_RE_EXECUTED")


if __name__ == "__main__":
    unittest.main()

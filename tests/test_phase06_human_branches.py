# -*- coding: utf-8 -*-
import unittest

from scripts.branches_qa import (
    load_human_branches,
    run_human_branch_diagnostic_batch,
    verify_human_branch_catalog,
)
from scripts.geolex.domain_qa import audit_domain_claims, validate_human_geography_case


class Phase06HumanBranchesTest(unittest.TestCase):
    def test_catalog_covers_all_17_q16_human_branches(self):
        res = verify_human_branch_catalog()
        self.assertTrue(res["valid"], res)
        self.assertEqual(res["actual_q16_count"], 17)
        self.assertIn("BR-02", res["actual_q16_ids"])
        self.assertIn("BR-14", res["actual_q16_ids"])
        self.assertIn("BR-16", res["actual_q16_ids"])
        self.assertIn("BR-29", res["actual_q16_ids"])
        doc = load_human_branches()
        for branch in doc["branches"]:
            self.assertEqual(branch["diagnostic_batch_plan"]["status_label"], "DIAGNOSTIC_BATCH_ONLY")
            self.assertEqual(branch["diagnostic_batch_plan"]["batch_size"], 200)

    def test_privacy_maup_and_method_guards(self):
        # BR-01 patient coords blocked
        self.assertFalse(validate_human_geography_case("BR-01", {"patient_coordinates_exposed": True})["valid"])
        # BR-02 dark figure missing & individual targeting blocked
        self.assertFalse(validate_human_geography_case("BR-02", {"dark_figure_disclosed": False})["valid"])
        self.assertTrue(validate_human_geography_case("BR-02", {"dark_figure_disclosed": True})["valid"])
        # BR-12 unmasked heritage coords blocked
        self.assertFalse(validate_human_geography_case("BR-12", {"unmasked_heritage_coords": True})["valid"])
        # BR-29 individual GPS trajectory blocked
        self.assertFalse(validate_human_geography_case("BR-29", {"individual_trajectory": True})["valid"])
        # Audit text triggers
        findings = audit_domain_claims("police crime counts represent true incidence everywhere", {"dark_figure_disclosed": False})
        self.assertTrue(any(f["gate_id"] == "BR02-BIAS" for f in findings))

    def test_200_case_initial_diagnostic_batch_across_all_17_branches(self):
        summary = run_human_branch_diagnostic_batch(200)
        self.assertEqual(summary["batch_label"], "DIAGNOSTIC_BATCH_ONLY")
        self.assertEqual(summary["branch_count"], 17)
        self.assertEqual(summary["total_checked"], 3400)
        self.assertEqual(summary["total_passed"], 3400)
        self.assertTrue(summary["all_passed"])


if __name__ == "__main__":
    unittest.main()

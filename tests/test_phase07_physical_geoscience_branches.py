# -*- coding: utf-8 -*-
import unittest

from scripts.branches_qa import (
    load_physical_geoscience_branches,
    run_physical_geoscience_diagnostic_batch,
    verify_physical_geoscience_catalog,
)
from scripts.geolex.domain_qa import audit_domain_claims, validate_physical_geoscience_case


class Phase07PhysicalGeoscienceBranchesTest(unittest.TestCase):
    def test_catalog_covers_all_12_physical_geoscience_branches(self):
        res = verify_physical_geoscience_catalog()
        self.assertTrue(res["valid"], res)
        self.assertEqual(res["actual_count"], 12)
        for bid in ("BR-17", "BR-18", "BR-19", "BR-20", "BR-21", "BR-22", "BR-23", "BR-25", "BR-26", "BR-27", "BR-28", "BR-30"):
            self.assertIn(bid, res["actual_ids"])
        doc = load_physical_geoscience_branches()
        for branch in doc["branches"]:
            self.assertEqual(branch["diagnostic_batch_plan"]["status_label"], "DIAGNOSTIC_BATCH_ONLY")
            self.assertEqual(branch["diagnostic_batch_plan"]["batch_size"], 200)

    def test_single_spectral_index_regional_transfer_and_civil_guards(self):
        self.assertFalse(validate_physical_geoscience_case("BR-27", {"single_spectral_index_sufficient": True})["valid"])
        self.assertFalse(validate_physical_geoscience_case("BR-17", {"blind_regional_transfer": True})["valid"])
        self.assertFalse(validate_physical_geoscience_case("BR-23", {"vertical_datum": "LAT", "merged_with_datum": "MSL"})["valid"])
        self.assertFalse(validate_physical_geoscience_case("BR-28", {"ahp_cr": 0.18})["valid"])
        self.assertTrue(validate_physical_geoscience_case("BR-28", {"ahp_cr": 0.05})["valid"])
        self.assertFalse(validate_physical_geoscience_case("BR-30", {"military_or_individual_targeting": True})["valid"])

        findings = audit_domain_claims("NDVI alone proves harvested biomass and apply temperate coefficients to hyper-arid dunes")
        gates = {f["gate_id"] for f in findings}
        self.assertIn("BR27-SPEC", gates)
        self.assertIn("BR17-XFER", gates)

    def test_200_case_initial_diagnostic_batch_across_all_12_branches(self):
        summary = run_physical_geoscience_diagnostic_batch(200)
        self.assertEqual(summary["batch_label"], "DIAGNOSTIC_BATCH_ONLY")
        self.assertEqual(summary["branch_count"], 12)
        self.assertEqual(summary["total_checked"], 2400)
        self.assertEqual(summary["total_passed"], 2400)
        self.assertTrue(summary["all_passed"])


if __name__ == "__main__":
    unittest.main()

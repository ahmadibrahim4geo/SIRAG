# -*- coding: utf-8 -*-
import unittest

from scripts.groundwater_research_qa import (
    load_groundwater_research_indexes,
    load_groundwater_research_pack,
    run_phase08_groundwater_research_suite,
    validate_groundwater_research_case,
)


class Phase08GroundwaterResearchTest(unittest.TestCase):
    def test_10_subfields_regional_profiles_books_and_9_indexes(self):
        pack = load_groundwater_research_pack()
        idx = load_groundwater_research_indexes()
        self.assertEqual(len(pack["subfields"]), 10)
        self.assertFalse(pack["independent_research_contract"]["requires_gis"])
        self.assertFalse(pack["independent_research_contract"]["requires_modflow"])
        self.assertGreaterEqual(len(pack["regional_profiles"]), 4)
        self.assertGreaterEqual(len(pack["canonical_learning_registry"]), 6)
        self.assertEqual(len(idx["indexes"]), 9)
        self.assertEqual(len(idx["indexes"]["by_subfield"]), 10)

    def test_examiner_critique_guards_block_classic_traps(self):
        self.assertFalse(validate_groundwater_research_case({"recharge_equated_to_safe_yield": True})["valid"])
        self.assertFalse(validate_groundwater_research_case({"mixed_aquifer_screens_contoured": True})["valid"])
        self.assertFalse(validate_groundwater_research_case({"grace_claimed_as_local_well_level": True})["valid"])
        self.assertFalse(validate_groundwater_research_case({"fossil_claimed_modern_recharge_no_isotopes": True})["valid"])
        self.assertFalse(validate_groundwater_research_case({"cbe_percent": 11.2})["valid"])
        self.assertTrue(validate_groundwater_research_case({"requires_gis": False, "requires_modflow": False, "cbe_percent": 2.5})["valid"])

    def test_2000_case_groundwater_research_suite(self):
        report = run_phase08_groundwater_research_suite()
        self.assertEqual(report["total_cases"], 2000)
        self.assertEqual(report["total_passed"], 2000)
        self.assertTrue(report["all_passed"])


if __name__ == "__main__":
    unittest.main()

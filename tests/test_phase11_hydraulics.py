# -*- coding: utf-8 -*-
import os
import unittest

from scripts.hydraulics_pipeline import (
    audit_drainage_engineering_report,
    audit_stormwater_network_hydraulics,
    build_synthetic_swmm_inp,
    evaluate_culvert_hydraulics,
    load_country_profiles,
    probe_hydraulics_engines,
    run_phase11_hydraulics_suite,
    run_swmm_isolated,
    solve_manning_open_channel,
)


class Phase11HydraulicsTest(unittest.TestCase):
    def test_9_country_profiles_manning_culvert_and_report_review(self):
        profiles = load_country_profiles()
        expected = {"SA", "AE-AbuDhabi", "AE-Dubai", "AE-other", "EG", "QA", "OM", "KW", "BH"}
        self.assertEqual(set(profiles.keys()), expected)
        for p in profiles.values():
            self.assertEqual(p["authoritative_edition_status"], "REQUIRES_PROJECT_ISSUED_CODE_VERSION")

        man = solve_manning_open_channel(2.0, 4.0, 0.004, 0.015, hydraulic_depth_m=0.8)
        self.assertAlmostEqual(man["velocity_m_s"], 2.6584, delta=0.01)
        self.assertEqual(man["flow_regime"], "SUBCRITICAL")

        culv_ok = evaluate_culvert_hydraulics(2.5, 1.2, 2.0, 30.0, 0.005)
        self.assertTrue(culv_ok["hw_d_within_limit"])

        net_bad = audit_stormwater_network_hydraulics({"continuity_error_pct": 0.5, "assumed_silent_default_code": True}, jurisdiction_code="SA")
        self.assertFalse(net_bad["valid"])

        rep_ok = audit_drainage_engineering_report({
            "project_code_edition_declared": True,
            "crs_and_vertical_datum_declared": True,
            "hydraulic_continuity_checked": True,
            "pe_safety_disclaimer_included": True,
        }, jurisdiction_code="AE-Dubai")
        self.assertEqual(rep_ok["status"], "PASS_AUDIT")
        self.assertEqual(rep_ok["steps_audited"], 9)

    def test_real_swmm_execution_when_installed_or_honest_absent(self):
        probe = probe_hydraulics_engines()
        self.assertFalse(probe["auto_install_attempted"])
        res = run_swmm_isolated(build_synthetic_swmm_inp("Phase11_Live_Check"))
        if os.name == "nt" and probe["runswmm_path"]:
            self.assertEqual(res["status"], "EXECUTED_REAL_SWMM", res)
            self.assertTrue(res["report_excerpt_ok"])
            self.assertIsNotNone(res["c1_max_flow_cms"])
            self.assertGreater(res["c1_max_flow_cms"], 0.0)
            self.assertLessEqual(abs(res["flow_routing_continuity_error_pct"]), 2.0)
        else:
            self.assertEqual(res["status"], "NOT_EXECUTED_SWMM_ABSENT")

    def test_2000_case_hydraulics_suite(self):
        rep = run_phase11_hydraulics_suite()
        self.assertEqual(rep["total_cases"], 2000)
        self.assertEqual(rep["total_passed"], 2000)
        self.assertTrue(rep["all_passed"])


if __name__ == "__main__":
    unittest.main()

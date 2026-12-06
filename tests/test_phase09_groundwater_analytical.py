# -*- coding: utf-8 -*-
import tempfile
import unittest
from pathlib import Path

from scripts.groundwater_pipeline import (
    audit_well_inventory,
    audit_well_report,
    evaluate_groundwater_water_balance,
    evaluate_hydrochemistry_sample,
    probe_and_prepare_modflow6_deck,
    run_phase09_analytical_groundwater_suite,
    solve_cooper_jacob,
    solve_step_drawdown,
    solve_theis_drawdown,
    solve_theis_recovery,
    solve_thiem_confined,
)


class Phase09GroundwaterAnalyticalTest(unittest.TestCase):
    def test_theis_cooper_jacob_thiem_step_and_recovery(self):
        th = solve_theis_drawdown(1000.0, 200.0, 2e-4, 50.0, 2.0)
        # u = (2500 * 2e-4) / (4 * 200 * 2) = 0.5 / 1600 = 0.0003125
        self.assertAlmostEqual(th["u"], 0.0003125, places=8)
        self.assertTrue(th["cooper_jacob_applicable"])
        self.assertAlmostEqual(th["drawdown_m"], 2.9818, delta=0.02)

        cj10 = solve_cooper_jacob(1000.0, 0.916, 1e-4, 50.0, t_check_day=2.0, logarithm_base="log10")
        cj_ln = solve_cooper_jacob(1000.0, 0.916 / 2.302585092994046, 1e-4, 50.0, t_check_day=2.0, logarithm_base="ln")
        self.assertAlmostEqual(cj10["transmissivity_m2_day"], cj_ln["transmissivity_m2_day"], places=6)

        thiem = solve_thiem_confined(500.0, 10.0, 18.0, 100.0, 20.0)
        self.assertAlmostEqual(thiem["transmissivity_m2_day"], 91.617, delta=0.05)

        step = solve_step_drawdown([500.0, 1000.0, 1500.0], [1.25, 3.0, 5.25])
        self.assertAlmostEqual(step["B_aquifer_loss"], 0.002, places=6)
        self.assertAlmostEqual(step["C_well_loss"], 1e-6, places=9)

        rec = solve_theis_recovery(500.0, 0.5)
        self.assertGreater(rec["transmissivity_m2_day"], 180.0)

    def test_hydrochemistry_water_budget_well_audit_and_modflow_deck(self):
        hc = evaluate_hydrochemistry_sample({"Ca": 2.0, "Mg": 1.0, "Na": 3.0, "K": 0.2}, {"HCO3": 3.5, "Cl": 2.0, "SO4": 0.7})
        self.assertEqual(hc["qc_status"], "PASS_STRICT_5PCT")
        self.assertEqual(hc["cbe_percent"], 0.0)
        self.assertAlmostEqual(hc["sar"], 3.0 / (1.5 ** 0.5), places=6)

        bad_hc = evaluate_hydrochemistry_sample({"Na": 10.0}, {"Cl": 2.0})
        self.assertEqual(bad_hc["qc_status"], "REJECT_UNBALANCED_LAB")
        self.assertEqual(bad_hc["hydrochemical_facies"], "BLOCKED_BY_CBE_FAILURE")

        wb_bad = evaluate_groundwater_water_balance({"natural_recharge": 1000.0}, {"pumping": 1000.0}, 0.0, claimed_safe_yield_m3_yr=1000.0)
        self.assertFalse(wb_bad["valid"])

        inv = audit_well_inventory([
            {"well_id": "W1", "crs": "EPSG:32636", "vertical_datum": "MSL", "aquifer_unit": "Q", "ground_elev_m": 25.0, "depth_to_water_m": 5.0},
            {"well_id": "W2", "crs": "EPSG:32636", "vertical_datum": "LAT", "aquifer_unit": "Q", "ground_elev_m": 25.0, "depth_to_water_m": 5.0},
        ])
        self.assertFalse(inv["valid"])

        with tempfile.TemporaryDirectory() as tmp:
            mf = probe_and_prepare_modflow6_deck({"nlay": 2, "nrow": 15, "ncol": 15, "k_m_day": 6.0}, output_dir=tmp)
            self.assertFalse(mf["auto_install_attempted"])
            self.assertEqual(len(mf["files_written"]), 4)
            self.assertTrue((Path(tmp) / "mfsim.nam").is_file())

        rep = audit_well_report({"well_coordinates_crs": "EPSG:32636", "lithologic_log": True, "screen_interval_m": "15-35", "vertical_datum": "MSL", "pumping_test_recovery": True, "dewatering_construction": True, "geotech_engineer_disclaimer": False})
        self.assertEqual(rep["status"], "NEEDS_REVISION")

    def test_2000_case_analytical_groundwater_suite(self):
        summary = run_phase09_analytical_groundwater_suite()
        self.assertEqual(summary["total_cases"], 2000)
        self.assertEqual(summary["total_passed"], 2000)
        self.assertTrue(summary["all_passed"])


if __name__ == "__main__":
    unittest.main()

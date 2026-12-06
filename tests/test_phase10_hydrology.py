# -*- coding: utf-8 -*-
import json
import tempfile
import unittest
from pathlib import Path

from scripts.hydrology_pipeline import (
    audit_dem_basin_spec,
    audit_idf_frequency_spec,
    compute_muskingum_step,
    compute_nrcs_cn_runoff,
    compute_rational_discharge,
    evaluate_hydrologic_fit,
    probe_hec_hms,
    route_hydrology_task,
    run_phase10_hydrology_suite,
)

ROOT = Path(__file__).resolve().parents[1]


class Phase10HydrologyTest(unittest.TestCase):
    def test_routes_dem_idf_and_calibration_anti_traps(self):
        specs = json.loads((ROOT / "knowledge/hydrology/specs.json").read_text(encoding="utf-8"))
        self.assertEqual(len(specs["strict_routes_A_to_G"]), 7)
        self.assertFalse(route_hydrology_task({"route": "A", "flow_accumulation_only": True, "claimed_discharge_m3_s": True})["valid"])
        self.assertFalse(audit_dem_basin_spec({"crs": "EPSG:4326", "vertical_datum": "MSL", "vertical_units": "m", "stream_threshold_unit": "km2"})["valid"])
        self.assertFalse(audit_idf_frequency_spec({"record_years": 15, "max_return_period_yr": 100, "satellite_precip_only": True})["valid"])

        rat = compute_rational_discharge(0.6, 50.0, 1.5)
        self.assertAlmostEqual(rat["peak_discharge_m3_s"], 12.5, places=6)
        self.assertTrue(rat["area_within_limit"])
        with self.assertRaises(ValueError):
            compute_rational_discharge(75.0, 50.0, 1.5)  # CN passed as C!

        cn = compute_nrcs_cn_runoff(80.0, 75.0, ia_ratio=0.2)
        # S = 25400/75 - 254 = 84.66667, Ia = 16.93333, Q = (63.06667)^2 / (63.06667 + 84.66667) = 26.9222
        self.assertAlmostEqual(cn["runoff_depth_mm"], 26.9222, delta=0.05)

        step = compute_muskingum_step(10.0, 20.0, 10.0, K_hr=2.0, X=0.2, dt_hr=1.5)
        self.assertTrue(step["courant_valid"])
        self.assertAlmostEqual(step["coeff_sum"], 1.0, places=9)

        # R^2 = 1.0 with severe systematic bias -> NSE fails!
        obs = [10.0, 20.0, 30.0, 40.0]
        biased = [25.0, 45.0, 65.0, 85.0]
        fit = evaluate_hydrologic_fit(obs, biased)
        self.assertGreater(fit["R2"], 0.999)
        self.assertTrue(fit["r2_only_illusion_detected"])
        self.assertFalse(fit["calibration_acceptable"])

        with tempfile.TemporaryDirectory() as tmp:
            hms = probe_hec_hms(output_dir=tmp)
            self.assertFalse(hms["auto_install_attempted"])
            self.assertTrue(Path(hms["basin_spec_written"]).is_file())

    def test_2000_case_hydrology_suite(self):
        rep = run_phase10_hydrology_suite()
        self.assertEqual(rep["total_cases"], 2000)
        self.assertEqual(rep["total_passed"], 2000)
        self.assertTrue(rep["all_passed"])


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
import importlib.util
import math
import unittest

HAS_MGWR_DEPS = all(importlib.util.find_spec(x) for x in ("numpy", "scipy"))

from scripts.mgwr_engine import fit_mgwr_backfitting
from scripts.native_gis_qa import (
    audit_native_gis_style_compatibility,
    run_phase12_q12_suite,
    validate_crs_and_cartography,
)


class Phase12NativeGisAndMgwrTest(unittest.TestCase):
    @unittest.skipUnless(HAS_MGWR_DEPS, "Optional NumPy/SciPy dependencies unavailable")
    def test_mgwr_backfitting_converges_and_improves_over_ols(self):
        pts = [[float((i % 6) * 1000), float((i // 6) * 1000)] for i in range(24)]
        feats = [[math.sin(x / 2000.0) + 0.2 * y / 1000.0, 0.5 + 0.3 * (y / 3000.0)] for x, y in pts]
        tgt = [2.0 + (1.0 + 1.2 * (x / 5000.0)) * f[0] + (3.0 - 0.8 * math.cos(y / 1500.0)) * f[1] for (x, y), f in zip(pts, feats)]
        res = fit_mgwr_backfitting(pts, feats, tgt, [1500.0, 3000.0, 8000.0])
        self.assertEqual(res["status"], "CONVERGED_LOCAL_MGWR")
        self.assertLess(res["rmse_mgwr"], res["rmse_ols"])
        self.assertIn("intercept", res["bandwidths_by_term_m"])
        self.assertIn("x_1", res["bandwidths_by_term_m"])

    def test_desktop_format_and_crs_guards(self):
        self.assertTrue(audit_native_gis_style_compatibility("qgis", ".qgz", ".qml")["valid"])
        self.assertFalse(audit_native_gis_style_compatibility("arcmap_10x", ".mxd", ".stylx")["valid"])
        self.assertFalse(validate_crs_and_cartography({"crs": "EPSG:4326", "operation": "area_m2"})["valid"])
        self.assertFalse(validate_crs_and_cartography({"crs": "EPSG:32636", "map_type": "choropleth", "value_type": "raw_count", "normalized": False})["valid"])

    @unittest.skipUnless(HAS_MGWR_DEPS, "Optional NumPy/SciPy dependencies unavailable")
    def test_2000_case_q12_native_gis_suite(self):
        rep = run_phase12_q12_suite()
        self.assertEqual(rep["total_cases"], 2000)
        self.assertEqual(rep["total_passed"], 2000)
        self.assertTrue(rep["all_passed"])


if __name__ == "__main__":
    unittest.main()

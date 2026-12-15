# -*- coding: utf-8 -*-
"""
SIRAG Phase 16 (P16.02 & P16.21) — Owner Projects Integration & Boundary Tests (OWN-01..OWN-16).
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from adapters.owner_projects import owner_adapters as own

HAS_PYPROJ = importlib.util.find_spec("pyproj") is not None


class TestP16OwnerAdapters(unittest.TestCase):
    def test_own01_02_06_07_11_library_adapters(self):
        # OWN-01 MIRSAD
        c = own.run_mirsad_climate_qc_adapter([
            {"tmin_c": 10.0, "tmax_c": 24.0, "precip_mm": 4.2},
            {"tmin_c": 35.0, "tmax_c": 20.0, "precip_mm": 0.0},
            {"tmin_c": None, "tmax_c": 25.0, "precip_mm": 1.0},
        ])
        self.assertEqual(c["owner_project_id"], "OWN-01")
        self.assertEqual(c["valid_count"], 1)
        self.assertEqual(c["flagged_count"], 2)

        # OWN-02 ATIAF
        ndvi = own.run_atiaf_spectral_adapter([25000, 25000], [12000, 12000], [True, False])
        self.assertEqual(ndvi["owner_project_id"], "OWN-02")
        self.assertEqual(ndvi["valid_cells"], 1)
        self.assertEqual(ndvi["masked_cells"], 1)

        # OWN-06 GeologicalCrossSectionToolbox
        sec = own.run_geological_cross_section_qa([0.0, 50.0, 120.0], [10.0, 14.0, 9.0], azimuth_deg=45.0, vertical_exaggeration=2.5)
        self.assertEqual(sec["owner_project_id"], "OWN-06")
        self.assertEqual(sec["subsurface_contacts_label"], "INTERPRETIVE_SUBSURFACE_MODEL")

        # OWN-07 Create-FlowArrow-Tool
        fa = own.run_flow_arrow_gravity_qa([
            {"pipe_id": "P-OK", "start_invert_m": 12.0, "end_invert_m": 10.0, "length_m": 100.0},
            {"pipe_id": "P-ADV", "start_invert_m": 10.0, "end_invert_m": 11.0, "length_m": 50.0},
            {"pipe_id": "P-NOZ", "start_invert_m": None, "end_invert_m": 9.0, "length_m": 25.0},
        ])
        self.assertEqual(fa["owner_project_id"], "OWN-07")
        self.assertEqual(fa["adverse_pipes"], 1)
        self.assertEqual(fa["missing_z_pipes"], 1)

        # OWN-11 Storm_Drainage_Calculation_dashboard
        st = own.run_storm_preliminary_rational(0.65, 50.0, 4.0)
        self.assertEqual(st["owner_project_id"], "OWN-11")
        self.assertIn("PRELIMINARY", st["engineering_disclaimer"])

    @unittest.skipUnless(HAS_PYPROJ, "Optional pyproj unavailable in offline mode")
    def test_own03_mdar_adapter(self):
        mdar = own.run_mdar_crs_catalog_adapter([[31.2357, 30.0444, 24.5]], "EPSG:4326", "EPSG:32636")
        self.assertEqual(mdar["owner_project_id"], "OWN-03")
        self.assertEqual(mdar["status"], "PASS")
        self.assertEqual(mdar["transform"]["transformed_points"][0][2], 24.5)

    def test_own04_05_08_09_10_12_13_14_15_16_exchange_and_boundaries(self):
        # OWN-04 DALIL
        self.assertEqual(own.validate_owner_file_exchange("OWN-04", {"url": "https://doi.org/10.1/abc?token=secret"})["status"], "BLOCKED_CREDENTIAL_LEAK")
        self.assertEqual(own.validate_owner_file_exchange("OWN-04", {"url": "https://doi.org/10.1/abc"})["status"], "PASS")

        # OWN-05 Z-EARTH
        self.assertEqual(own.validate_owner_file_exchange("OWN-05", {"content": "<!DOCTYPE foo><kml/>"})["status"], "BLOCKED_XXE")
        ze = own.validate_owner_file_exchange("OWN-05", {"format": "KMZ", "content": "<kml/>"})
        self.assertTrue(ze["scene_only_not_planar_measurement"])

        # OWN-08 GIS-Style-Collection
        self.assertEqual(own.validate_owner_file_exchange("OWN-08", {"bundle_into_mit": True, "license_spdx": "UNKNOWN"})["status"], "BLOCKED_LICENSE")
        self.assertEqual(own.validate_owner_file_exchange("OWN-08", {"bundle_into_mit": False})["mode"], "REFERENCE_ONLY")

        # OWN-09 gis-data-repositories-professional-2026 (metadata-only when present on developer host, clean NOT_RUN otherwise)
        cat = own.inspect_owner_data_catalog(limit=25)
        self.assertIn(cat["status"], ("PASS", "NOT_RUN"))
        if cat["status"] == "PASS":
            self.assertGreaterEqual(cat["unique_url_records"], 2200)
            self.assertFalse(cat["records"][0]["asset_verified"])

        # OWN-10 SGI
        sgi = own.validate_owner_file_exchange("OWN-10", {})
        self.assertFalse(sgi["is_measured_map"])
        self.assertEqual(sgi["artifact_class"], "INTERPRETIVE_SCHEMATIC_ILLUSTRATION")

        # OWN-12 GeoVision
        self.assertEqual(own.validate_owner_file_exchange("OWN-12", {"contains_sensitive_sites": True, "masked": False})["status"], "BLOCKED_PRIVACY")
        self.assertEqual(own.validate_owner_file_exchange("OWN-12", {"contains_sensitive_sites": True, "masked": True, "hdop_m": 0.9})["status"], "PASS")

        # OWN-13 OFOQ
        self.assertEqual(own.validate_owner_file_exchange("OWN-13", {"command_type": "TAKEOFF"})["status"], "BLOCKED_HARDWARE_CONTROL")
        self.assertEqual(own.validate_owner_file_exchange("OWN-13", {"command_type": "READ_TELEMETRY"})["status"], "PASS")

        # OWN-14 IDF-Curve-Tool & OWN-15/16 SmartGully / TextFile-StormNetwork
        idf = own.run_idf_curve_preliminary_adapter(10, 30.0, 60.0)
        self.assertAlmostEqual(idf["depth_mm"], 30.0)
        ok_net = own.run_smartgully_and_stormnetwork_adapter([{"node": "MH-1", "invert_m": 8.5, "ground_m": 10.0}])
        self.assertEqual(ok_net["status"], "PASS")
        bad_net = own.run_smartgully_and_stormnetwork_adapter([{"node": "MH-BAD", "invert_m": 11.0, "ground_m": 10.0}])
        self.assertEqual(bad_net["status"], "BLOCKED_INVALID_LEVELS")


if __name__ == "__main__":
    unittest.main()

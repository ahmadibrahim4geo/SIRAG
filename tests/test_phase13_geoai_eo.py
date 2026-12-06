# -*- coding: utf-8 -*-
import math
import unittest

from scripts.geoai_eo_pipeline import (
    alphaearth_cosine_and_angle,
    apply_landsat_c2_scaling_and_qa,
    audit_alphaearth_access_and_vintage,
    audit_spatial_ml_gnn_design,
    dequantize_alphaearth_int8,
    inspect_cloud_format_spec,
    parse_stac_item_offline,
    recommend_geoai_tier,
    run_phase13_geoai_and_eo_suites,
    verify_geo_rag_grounding,
)


class Phase13GeoAiAndCloudEoTest(unittest.TestCase):
    def test_alphaearth_quantization_billing_and_vintage(self):
        # Exact sign(q)*(q/127.5)^2 + -128 masking + cosine/angle
        masked = dequantize_alphaearth_int8([-128, 60, 20])
        self.assertFalse(masked["valid"])
        self.assertTrue(masked["masked_nodata"])

        deq = dequantize_alphaearth_int8([64, -64, 0, 0])
        self.assertTrue(deq["valid"])
        self.assertAlmostEqual(sum(x * x for x in deq["unit_vector"]), 1.0, places=9)

        sim = alphaearth_cosine_and_angle([80, 40], [80, 40])
        self.assertAlmostEqual(sim["cosine_similarity"], 1.0, places=9)
        self.assertAlmostEqual(sim["angular_distance_deg"], 0.0, places=9)

        acc = audit_alphaearth_access_and_vintage({"source_type": "ALPHAEARTH_ANNUAL", "single_flash_flood_date_claimed": True, "gcs_requester_pays": True, "billing_approved": False})
        self.assertFalse(acc["valid"])
        self.assertEqual(len(acc["issues"]), 2)

    def test_baseline_first_gnn_xai_stac_cloud_eo_and_landsat(self):
        self.assertFalse(recommend_geoai_tier({"classical_baseline_tested": False})["allowed_gfm_finetune"])
        self.assertFalse(recommend_geoai_tier({"classical_baseline_tested": True, "model_id": "terramind", "gpu_approved": False})["allowed_gfm_finetune"])
        self.assertTrue(recommend_geoai_tier({"classical_baseline_tested": True, "model_id": "terramind", "gpu_approved": True})["allowed_gfm_finetune"])

        self.assertFalse(audit_spatial_ml_gnn_design({"is_gnn": True, "transductive_edges_and_labels_masked": False})["valid"])
        self.assertFalse(audit_spatial_ml_gnn_design({"xai_claimed_as_causal": True})["valid"])

        stac = parse_stac_item_offline({
            "id": "LC09_176039", "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": []}, "bbox": [31, 30, 32, 31],
            "properties": {"datetime": "2025-05-01T08:00:00Z", "proj:epsg": 32636, "eo:cloud_cover": 2.1},
            "assets": {"B4": {"href": "https://example.org/b4.tif", "type": "image/tiff"}},
        })
        self.assertTrue(stac["valid"])
        self.assertTrue(inspect_cloud_format_spec("COG", {"tiled": True, "overviews": True})["valid"])
        self.assertFalse(apply_landsat_c2_scaling_and_qa(20000, 0b00001000)["valid"])
        clear = apply_landsat_c2_scaling_and_qa(20000, 0b01000000, "optical")
        self.assertTrue(clear["valid"])
        self.assertAlmostEqual(clear["value"], 0.35, places=6)
        self.assertFalse(verify_geo_rag_grounding({"claims_coordinates": True})["valid"])

    def test_4000_case_q05_and_q06_suites(self):
        rep = run_phase13_geoai_and_eo_suites()
        self.assertEqual(rep["Q05"]["passed"], 2000)
        self.assertEqual(rep["Q06"]["passed"], 2000)
        self.assertEqual(rep["combined_passed"], 4000)
        self.assertTrue(rep["all_passed"])


if __name__ == "__main__":
    unittest.main()

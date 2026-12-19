# -*- coding: utf-8 -*-
"""Tests for S5 ECMWF Climate Adapter, CRS Guard, Sentinel-2 PB 04.00+, GSD Gate, Detection Clean/Score, and GIS Wrapper."""
import unittest

from scripts.crs_measurement_guard import attribution_for_source, check_measurement_crs, check_vertical_datum_pair, utm_epsg
from scripts.ecmwf_climate_adapter import (
    convert_temperature_k_to_c,
    deaccumulate_series,
    describe_product,
    evaluate_study_request,
    plan_era5_point,
    validate_cds_request,
    verify_forecast_against_observations,
)
from scripts.eo_calibration_and_detection import (
    check_nir_physical_sanity,
    check_object_detection_gsd,
    check_sentinel2_offset,
    classification_accuracy,
    clean_tile_detections,
    compute_ndvi_calibrated,
    generate_gis_tool_wrapper,
    score_detections,
)


class TestS5ClimateEoDetection(unittest.TestCase):
    def test_ecmwf_era5_plan_validation_units_deaccumulation_and_study_contract(self):
        era5 = describe_product("reanalysis-era5-single-levels")
        self.assertEqual(era5["status"], "FOUND")
        self.assertEqual(era5["product"]["source_type"], "global_reanalysis_grid")

        # CERRA Lambert rule: area without grid fails
        cerra_bad = validate_cds_request("reanalysis-cerra-single-levels", {"variable": "2m_temperature", "area": [42, -9, 37, -6], "date": "2023-06-01"})
        self.assertFalse(cerra_bad["valid"])
        self.assertTrue(any("Lambert" in e for e in cerra_bad["errors"]))

        # ERA5 point dry run works keyless with DOI and attribution
        plan = plan_era5_point(30.0444, 31.2357, "2023-06-01", "2023-08-31", ["2m_temperature"])
        self.assertEqual(plan["mode"], "dry_run_plan_only")
        self.assertEqual(plan["doi"], "10.24381/1cf1ad76")
        self.assertFalse(plan["download_authorized"])

        # Temperature K -> degC and deaccumulation within same cycle only
        self.assertAlmostEqual(convert_temperature_k_to_c(300.0), 26.85, places=6)
        deacc = deaccumulate_series(
            [
                {"run_id": "20230601_00", "member_id": "0", "step": 1, "accum_m": 0.002},
                {"run_id": "20230601_00", "member_id": "0", "step": 2, "accum_m": 0.005},
                {"run_id": "20230601_00", "member_id": "0", "step": 3, "accum_m": None},
                {"run_id": "20230601_00", "member_id": "0", "step": 4, "accum_m": 0.008},
                {"run_id": "20230602_00", "member_id": "0", "step": 1, "accum_m": 0.001},
            ]
        )
        self.assertAlmostEqual(deacc[1]["increment_mm"], 3.0, places=6)
        self.assertIsNone(deacc[2]["increment_mm"])
        self.assertIsNone(deacc[3]["increment_mm"])  # missing prior step -> unknown, not zero!
        self.assertAlmostEqual(deacc[4]["increment_mm"], 1.0, places=6)  # new cycle resets cleanly

        # Forecast vs observation verification
        vf = verify_forecast_against_observations([{"forecast": 28.0, "observed": 27.0}, {"forecast": None, "observed": 26.0}])
        self.assertEqual(vf["paired_count"], 1)
        self.assertEqual(vf["excluded_missing_count"], 1)
        self.assertAlmostEqual(vf["bias"], 1.0, places=6)

        # study_request / run_receipt contract (DELTA-01)
        req = {
            "schema_version": "1.0",
            "kind": "study_request",
            "study_id": "DELTA-01",
            "revision": 1,
            "aoi_ref": "delta_boundary_v1",
            "period_utc": ["2023-06-01T00:00:00Z", "2023-09-01T00:00:00Z"],
            "end_exclusive": True,
            "inputs": [
                {"product": "Sentinel-2 L2A", "metric": "NDVI", "unit": "1"},
                {"product": "reanalysis-era5-single-levels", "variable": "2m_temperature", "output_unit": "degC"},
            ],
            "aggregation": "ERA5_grid_cell_by_UTC_month",
            "required_outputs": ["paired_table", "coverage", "provenance"],
            "mode": "plan_only",
        }
        receipt = evaluate_study_request(req)
        self.assertEqual(receipt["status"], "NOT_RUN")
        self.assertEqual(receipt["artifacts"], [])
        self.assertTrue(evaluate_study_request(req, incoming_receipt=receipt)["accepted"])
        # Stale receipt rejected when revision changes
        stale_chk = evaluate_study_request({**req, "revision": 2}, incoming_receipt=receipt)
        self.assertFalse(stale_chk["accepted"])
        self.assertEqual(stale_chk["status"], "REJECTED_STALE_OR_MISMATCHED_RECEIPT")

    def test_crs_guard_and_attribution(self):
        self.assertEqual(utm_epsg(31.2357, 30.0444)["epsg"], "EPSG:32636")
        self.assertFalse(check_measurement_crs("EPSG:4326")["safe_for_metric_measurement"])
        self.assertFalse(check_measurement_crs("EPSG:3857")["safe_for_metric_measurement"])
        self.assertTrue(check_measurement_crs("EPSG:32636")["safe_for_metric_measurement"])
        self.assertFalse(check_vertical_datum_pair("EGM2008", "EGM96")["compatible"])
        self.assertEqual(attribution_for_source("osm")["license"], "ODbL-1.0")

    def test_sentinel2_offset_ndvi_gsd_clean_score_and_wrapper(self):
        off = check_sentinel2_offset({"properties": {"s2:processing_baseline": "04.00", "datetime": "2023-07-01T08:00:00Z"}})
        self.assertEqual(off["offset"], -1000)

        # Sentinel-2 L2A PB 04.00+: Red=3000, NIR=7000 -> 0.2 and 0.6 -> NDVI = 0.5
        ndvi = compute_ndvi_calibrated(3000, 7000, baseline="04.00", scl_code=4)
        self.assertTrue(ndvi["valid"])
        self.assertAlmostEqual(ndvi["red_refl"], 0.2, places=6)
        self.assertAlmostEqual(ndvi["nir_refl"], 0.6, places=6)
        self.assertAlmostEqual(ndvi["ndvi"], 0.5, places=6)

        # Cloud pixel SCL=9 masked out
        masked = compute_ndvi_calibrated(3000, 7000, baseline="04.00", scl_code=9)
        self.assertFalse(masked["valid"])
        self.assertFalse(check_nir_physical_sanity(water_nir_median=0.14)["sane"])

        # Classification accuracy
        acc = classification_accuracy(["veg", "veg", "water", "urban"], ["veg", "water", "water", "urban"])
        self.assertAlmostEqual(acc["overall_accuracy"], 0.75, places=4)

        # GSD Gate: Sentinel-2 10m cannot count 3m tree crowns; VLM and basemap blocked
        self.assertEqual(check_object_detection_gsd("tree_crown", 10.0)["status"], "UNSUITABLE_RESOLUTION_TOO_COARSE")
        self.assertEqual(check_object_detection_gsd("building", 0.3, source_kind="google_basemap")["status"], "BLOCKED_BASEMAP_TOS")
        self.assertEqual(check_object_detection_gsd("building", 0.3, model_kind="vlm_counter")["status"], "BLOCKED_UNRELIABLE_VLM_COUNTER")

        # 4 raw detections with 2 overlapping on tile edge -> 3 cleaned
        cleaned = clean_tile_detections(
            [
                {"id": "d1", "class": "building", "score": 0.95, "bbox": [0, 0, 10, 10]},
                {"id": "d2", "class": "building", "score": 0.80, "bbox": [1, 1, 10, 10]},
                {"id": "d3", "class": "building", "score": 0.90, "bbox": [30, 30, 40, 40]},
                {"id": "d4", "class": "building", "score": 0.85, "bbox": [60, 60, 70, 70]},
            ],
            crs="EPSG:32636",
            iou_threshold=0.5,
        )
        self.assertEqual(cleaned["kept_count"], 3)
        self.assertEqual(cleaned["removed_count"], 1)

        # 3 references, 2 matched + 1 FP -> TP=2, FP=1, FN=1 -> P=R=F1=2/3
        refs = [
            {"class": "building", "bbox": [0, 0, 10, 10]},
            {"class": "building", "bbox": [30, 30, 40, 40]},
            {"class": "building", "bbox": [100, 100, 110, 110]},
        ]
        sc = score_detections(cleaned["kept"], refs, iou_threshold=0.5)
        self.assertEqual((sc["tp"], sc["fp"], sc["fn"]), (2, 1, 1))
        self.assertAlmostEqual(sc["f1"], 2 / 3, places=5)

        # ArcGIS Pro .pyt wrapper (research-tool-generation)
        pyt = generate_gis_tool_wrapper("ERA5 Point Planner", "Plan ERA5 requests", "scripts/ecmwf_climate_adapter.py", target="arcgis_pyt")
        self.assertEqual(pyt["execution_status"], "NOT_RUN")
        self.assertIn("class Toolbox:", pyt["code"])


if __name__ == "__main__":
    unittest.main()

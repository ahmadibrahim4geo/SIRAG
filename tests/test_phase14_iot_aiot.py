# -*- coding: utf-8 -*-
import unittest

from scripts.iot_aiot_pipeline import (
    audit_telemetry_series_qc,
    enforce_iot_read_only_boundary,
    evaluate_iot_anomaly_detector,
    fuse_iot_station_with_eo,
    parse_sensorthings_datastream_offline,
    run_phase14_iot_suite,
)


class Phase14IotAiotTest(unittest.TestCase):
    def test_read_only_boundary_sensorthings_and_8check_qc(self):
        self.assertFalse(enforce_iot_read_only_boundary({"operation": "valve_control"})["allowed"])
        self.assertFalse(enforce_iot_read_only_boundary({"operation": "read_only_qc", "contains_personal_pii": True})["allowed"])
        self.assertFalse(enforce_iot_read_only_boundary({"operation": "read_only_qc", "mqtt_topic": "#"})["allowed"])
        self.assertTrue(enforce_iot_read_only_boundary({"operation": "read_only_qc", "mqtt_topic": "hydro/w1/level"})["allowed"])

        ds = parse_sensorthings_datastream_offline({
            "@iot.id": "DS-1", "name": "Level",
            "unitOfMeasurement": {"symbol": "m"},
            "ObservedProperty": {"name": "Head"},
            "Sensor": {"name": "Piezo"},
            "crs": "EPSG:4326",
            "calibration_age_days": 120,
        })
        self.assertTrue(ds["valid"])

        dirty = [
            {"timestamp_utc": "bad-ts", "value": 10.0},
            {"timestamp_utc": "2026-01-01T00:00:00Z", "value": 99.0},
            {"timestamp_utc": "2026-01-01T00:00:00Z", "value": 12.0},
            {"timestamp_utc": "2026-01-01T03:00:00Z", "value": 12.0},
            {"timestamp_utc": "2026-01-01T03:15:00Z", "value": 12.0},
            {"timestamp_utc": "2026-01-01T03:30:00Z", "value": 12.0, "calibration_drift_suspected": True},
        ]
        qc = audit_telemetry_series_qc(dirty, 0.0, 30.0, 5.0)
        self.assertFalse(qc["clean_qc_pass"])
        self.assertEqual(qc["flags"]["invalid_timestamp"], 1)
        self.assertEqual(qc["flags"]["duplicate_or_out_of_order"], 1)
        self.assertEqual(qc["flags"]["range_violation"], 1)
        self.assertEqual(qc["flags"]["temporal_gap"], 1)
        self.assertEqual(qc["flags"]["flatline_run"], 1)
        self.assertEqual(qc["flags"]["calibration_drift_flag"], 1)

        fu = fuse_iot_station_with_eo(18.5, 16.0, 1.0)
        self.assertAlmostEqual(fu["point_minus_pixel_offset"], 2.5, places=9)
        ev = evaluate_iot_anomaly_detector([1, 0, 1, 0], [1, 1, 1, 0])
        self.assertEqual(ev["fp"], 1)

    def test_2000_case_q07_iot_suite(self):
        rep = run_phase14_iot_suite()
        self.assertEqual(rep["total_cases"], 2000)
        self.assertEqual(rep["total_passed"], 2000)
        self.assertTrue(rep["all_passed"])


if __name__ == "__main__":
    unittest.main()

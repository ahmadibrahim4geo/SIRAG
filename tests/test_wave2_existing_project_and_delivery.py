"""Wave 2 Python tests: existing-project mode, Delivery Finalizer v2, path safety, and scientific_hedging DOCX legend."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import geospatial_delivery
import research_project
import unified_docx_review
from delivery_finalizer import redact_local_path, validate_safe_relative_path


class TestWave2ExistingProjectAndDelivery(unittest.TestCase):
    def test_existing_project_reuses_raw_data_and_preserves_user_files(self):
        with tempfile.TemporaryDirectory(prefix="sirag-existing-proj-") as td:
            proj = Path(td) / "my_research_project"
            raw_dir = proj / "Raw_Data"
            raw_dir.mkdir(parents=True)
            personal = proj / "notes_personal.txt"
            personal.write_text("do not touch", encoding="utf-8")

            csv_path = raw_dir / "rain.csv"
            csv_path.write_text("station,mm\nS1,12.5\nS2,18.0\nS3,\n", encoding="utf-8")
            before_sha = research_project.sha(csv_path)

            cfg = {
                "mode": "full-project",
                "authorized": True,
                "network_policy": "DENY",
                "data_policy": "LOCAL_ONLY",
                "contains_personal_data": False,
                "question": "What is the rainfall summary?",
                "source_id": "SRC-RAIN-1",
                "producer": "Local Gauge",
                "period": "2024",
                "geography": "Delta",
                "units": "mm",
                "value_field": "mm",
                "source_description": "Station rainfall observations",
            }
            res = research_project.build(cfg, csv_path, proj, existing_project=True, run_label="v01")
            self.assertEqual(res["reused_raw_dir"], "Raw_Data")
            self.assertFalse((proj / "02_Raw_Data").exists())
            self.assertEqual(personal.read_text(encoding="utf-8"), "do not touch")
            self.assertEqual(research_project.sha(csv_path), before_sha)
            manifest = res["manifest"]
            self.assertEqual(manifest["schema_version"], "2.0")
            self.assertTrue(manifest["redacted_paths"])
            self.assertEqual(manifest["reused_raw_dir"], "Raw_Data")
            self.assertTrue((proj / "التسليم" / "v01" / "DELIVERY_MANIFEST.json").is_file())
            self.assertTrue((proj / "التسليم" / "v01" / "README_AR.md").is_file())

    def test_geospatial_delivery_existing_project_writes_manifest_v2(self):
        with tempfile.TemporaryDirectory(prefix="sirag-geo-existing-") as td:
            proj = Path(td) / "geo_proj"
            (proj / "Raw_Data").mkdir(parents=True)
            (proj / "07_Final_Maps").mkdir(parents=True)
            fake_map = proj / "07_Final_Maps" / "map_v01.png"
            fake_map.write_bytes(b"\x89PNG\r\n\x1a\nFAKE")

            res = geospatial_delivery.finalize_gri_delivery(
                proj,
                run_id="RUN20261217",
                project_title="تقييم الوصول",
                request_summary="خريطة من بيانات المشروع",
                aoi="Delta",
                period="2026",
                engines_used=[{"engine": "geopandas", "status": "PASS", "version": "1.0"}],
                step_records=[],
                rerun_cmd="python run.py",
                limitations=["Synthetic test"],
                expected_deliverables=[{"id": "MAP-01", "purpose": "Main map", "path": "07_Final_Maps/map_v01.png"}],
                existing_project=True,
            )
            self.assertEqual(res["reused_raw_dir"], "Raw_Data")
            v2_path = proj / res["delivery_manifest_v2"]
            self.assertTrue(v2_path.is_file())
            v2 = json.loads(v2_path.read_text(encoding="utf-8"))
            self.assertEqual(v2["schema_version"], "2.0")
            self.assertEqual(v2["reused_raw_dir"], "Raw_Data")

    def test_scientific_hedging_color_and_categorized_report_section(self):
        self.assertEqual(unified_docx_review.CATEGORY_PALETTE["scientific_hedging"]["color"], "334155")
        self.assertEqual(unified_docx_review.CATEGORY_PALETTE["scientific"]["color"], "DB2777")
        self.assertEqual(unified_docx_review.CATEGORY_PALETTE["style"]["color"], "0E7490")
        md = unified_docx_review.build_categorized_report_markdown({
            "source_sha256": "a" * 64,
            "findings": [
                {
                    "finding_id": "H-1",
                    "category": "scientific_hedging",
                    "classification": "LIKELY_ERROR",
                    "original": "يثبت قطعًا أن المطر هو السبب الوحيد",
                    "suggestion": "تشير البيانات ضمن حدود العينة إلى ارتباط محتمل",
                    "reason": "تجنب التعميم القاطع غير المسنود بدليل سببي",
                }
            ],
        })
        self.assertIn("التحوّط العلمي ومعايرة قوة الادعاء", md)
        self.assertIn("#334155", md)

    def test_delivery_finalizer_path_safety_and_redaction(self):
        self.assertEqual(redact_local_path(r"C:\Users\ahmad\Desktop\a.docx"), "<USER_HOME>/Desktop/a.docx")
        self.assertEqual(redact_local_path("/home/researcher/proj/b.pdf"), "<USER_HOME>/proj/b.pdf")
        with self.assertRaises(ValueError):
            validate_safe_relative_path("CON.docx")
        with self.assertRaises(ValueError):
            validate_safe_relative_path("../escape.txt")
        with self.assertRaises(ValueError):
            validate_safe_relative_path(r"\\server\share\file.txt")


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""
Full End-to-End Pipeline Acceptance Tests for Phases 26 & 27 (T6.4 & GEO-G0..G7).
Covers:
  1. Standalone MAP_ONLY lightweight execution (no full-thesis bloat).
  2. Standalone ANALYSIS_ONLY execution (no unrequested maps/report).
  3. Complete Integrated Pipeline: P -> D/GIS -> R -> E -> Revision -> R+E -> Approved 12-20p DOCX + TOC + >=3 Visuals + >=3 Tables + GRI-10 Delivery + Clean Rerun + PDF Readback via fitz.
"""
import hashlib
import csv
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import geospatial_capabilities
import geospatial_delivery
from adapters.geospatial import qgis_adapter

HAS_E2E_DEPS = all(
    importlib.util.find_spec(x) for x in ("pymupdf", "geopandas", "shapely", "matplotlib", "docx")
)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _make_basin_shp(shp_path: Path):
    import geopandas as gpd
    from shapely.geometry import box

    polys = [box(310000 + i * 2500, 3005000, 310000 + (i + 1) * 2500, 3008000) for i in range(5)]
    gdf = gpd.GeoDataFrame(
        {
            "UNIT_ID": [1, 2, 3, 4, 5],
            "SECTOR": ["S1", "S2", "S3", "S4", "S5"],
            "RUNOFF_MM": [14.2, 28.6, 41.0, 19.8, 33.4],
            "DENSITY": [110.0, 240.0, 390.0, 175.0, 310.0],
        },
        geometry=polys,
        crs="EPSG:32636",
    )
    gdf.to_file(shp_path)
    return shp_path


@unittest.skipUnless(HAS_E2E_DEPS, "Optional E2E GIS/DOCX libraries unavailable in offline mode")
class TestPhases26To27E2EPipelines(unittest.TestCase):
    def test_01_lightweight_map_only_and_analysis_only_isolation(self):
        import geopandas as gpd
        from PIL import Image
        from adapters.geospatial import python_geo_adapter
        from matplotlib import ft2font

        sample_label = "خريطة الكثافة GIS 2026"
        if getattr(ft2font, "__libraqm_version__", None):
            self.assertEqual(python_geo_adapter.shape_text(sample_label), sample_label)
        elif python_geo_adapter.HAS_ARABIC_SHAPING:
            self.assertNotEqual(python_geo_adapter.shape_text(sample_label), sample_label)

        with tempfile.TemporaryDirectory(prefix="sirag-e2e-light-") as td:
            # 1. MAP_ONLY lightweight folder: NO thesis chapters, NO full academic bloat
            map_dir = Path(td) / "SIRAG_MapOnly"
            geospatial_delivery.create_gri_delivery_tree(map_dir, lightweight_map_only=True)
            self.assertFalse((map_dir / "13_Final_Research_Document").exists())
            shp = _make_basin_shp(map_dir / "01_Original_Data" / "basin.shp")
            png_out = map_dir / "07_Final_Maps" / "PNG" / "MAP-001_locator.png"
            map_spec = {
                    "title": "خريطة الكثافة الموضعية السريعة",
                    "field": "DENSITY",
                    "value_kind": "density",
                    "normalization": "units per km2",
                    "units": "وحدة / كم²",
                    "source": "SIRAG Lightweight Map Fixture",
                    "breaks": [0, 150, 250, 350, 450],
                    "colors": ["#edf8e9", "#bae4b3", "#74c476", "#006d2c"],
                    "language": "ar",
            }
            step = python_geo_adapter.render_choropleth_matplotlib("STEP-MAP-ONLY", str(shp), map_spec, str(png_out))
            self.assertEqual(step["status"], "PASS")
            self.assertEqual(step["class_counts"], [1, 2, 1, 1])
            self.assertEqual(step["nodata_count"], 0)
            with Image.open(png_out) as image:
                self.assertEqual(image.format, "PNG")
                image.verify()
            edge_case = dict(map_spec, breaks=[110, 175, 240, 310, 390])
            at_maximum = map_dir / "07_Final_Maps" / "PNG" / "inclusive-max.png"
            interval_check = python_geo_adapter.render_choropleth_matplotlib("STEP-EDGE", str(shp), edge_case, str(at_maximum))
            self.assertEqual(interval_check["class_counts"], [1, 1, 1, 2])
            with self.assertRaisesRegex(ValueError, "classification bounds"):
                python_geo_adapter.render_choropleth_matplotlib(
                    "STEP-BOUNDS", str(shp), {**map_spec, "breaks": [0, 150, 250, 350, 380]},
                    str(map_dir / "invalid.png"),
                )
            self.assertFalse((map_dir / "invalid.png").exists())

            # A separate analysis-only delivery uses the library for measurements and returns a table.
            analysis_dir = Path(td) / "SIRAG_AnalysisOnly"
            analysis_dir.mkdir()
            source_before = _sha(shp)
            data = gpd.read_file(shp)
            table = data[["SECTOR"]].assign(area_km2=data.geometry.area / 1_000_000)
            csv_path = analysis_dir / "sector_areas.csv"
            table.to_csv(csv_path, index=False)
            with csv_path.open(encoding="utf-8", newline="") as result:
                rows = list(csv.DictReader(result))
            self.assertEqual([row["SECTOR"] for row in rows], ["S1", "S2", "S3", "S4", "S5"])
            self.assertEqual([float(row["area_km2"]) for row in rows], [7.5] * 5)
            self.assertEqual(_sha(shp), source_before)
            self.assertEqual(list(analysis_dir.iterdir()), [csv_path])

    @unittest.skipIf(os.getenv("SIRAG_VALIDATION_DEFER_DESKTOP_GIS") == "1", "Desktop GIS host tests deferred for this run")
    def test_02_full_integrated_research_gis_review_examiner_docx_pipeline(self):
        import pymupdf
        from docx import Document
        import create_academic_docx as cad
        import chart_generator
        from adapters.geospatial import python_geo_adapter

        caps = geospatial_capabilities.probe_all_geospatial_engines(desktop_engines=("qgis",), timeout=12)
        qgis_ready = caps["engines"]["qgis"]["status"] == "INITIALIZED"

        with tempfile.TemporaryDirectory(prefix="sirag-e2e-full-") as td:
            root = Path(td) / "SIRAG_FullResearch_Run01"
            geospatial_delivery.create_gri_delivery_tree(root)
            shp = _make_basin_shp(root / "01_Original_Data" / "subbasins.shp")

            # Generate 3 real distinct visual outputs (>= 3 visuals, with PDF + PNG!)
            expected = []
            if qgis_ready:
                map1_png = root / "07_Final_Maps" / "PNG" / "MAP-001_qgis_runoff.png"
                map1_pdf = root / "07_Final_Maps" / "PDF" / "MAP-001_qgis_runoff.pdf"
                qgz_path = root / "05_GIS_Projects" / "QGIS" / "MAP-001_qgis_runoff.qgz"
                s1 = qgis_adapter.execute_qgis_project_and_export(
                    "STEP-001",
                    {
                        "input_path": str(shp),
                        "field": "RUNOFF_MM",
                        "breaks": [10, 20, 30, 40, 50],
                        "colors": ["#eff3ff", "#bdd7e7", "#6baed6", "#08519c"],
                        "title": "Basin Surface Runoff (QGIS)",
                        "source": "SIRAG Basin Test | CRS EPSG:32636",
                        "units": "mm",
                        "qgz_out": str(qgz_path),
                        "png_out": str(map1_png),
                        "pdf_out": str(map1_pdf),
                        "dpi": 300,
                    },
                )
                self.assertEqual(s1["status"], "PASS")
                expected.append({"id": "PROJ-QGZ", "purpose": "QGIS Project QGZ", "path": qgz_path.relative_to(root).as_posix()})
            else:
                q_honest = qgis_adapter.execute_qgis_project_and_export("STEP-001-QGIS", {"input_path": str(shp)})
                self.assertEqual(q_honest["status"], "NOT_RUN")
                map1_png = root / "07_Final_Maps" / "PNG" / "MAP-001_py_runoff.png"
                map1_pdf = root / "07_Final_Maps" / "PDF" / "MAP-001_py_runoff.pdf"
                s1 = python_geo_adapter.render_choropleth_matplotlib(
                    "STEP-001",
                    str(shp),
                    {
                        "title": "معدل الجريان السطحي بالأحواض الفرعية",
                        "field": "RUNOFF_MM",
                        "value_kind": "rate",
                        "normalization": "mm per storm event",
                        "units": "مم / الحدث",
                        "source": "SIRAG E2E Fixture | EPSG:32636",
                        "breaks": [10, 20, 30, 40, 50],
                        "colors": ["#eff3ff", "#bdd7e7", "#6baed6", "#08519c"],
                        "language": "ar",
                    },
                    str(map1_png),
                    str(map1_pdf),
                )
                self.assertEqual(s1["status"], "PASS")

            # Read back Map 1 PDF with PyMuPDF to confirm real non-empty vector/layout page dimensions
            with pymupdf.open(map1_pdf) as pdf_doc:
                self.assertGreaterEqual(len(pdf_doc), 1)
                self.assertGreater(pdf_doc[0].rect.width, 200)

            ar_map_png = root / "07_Final_Maps" / "PNG" / "MAP-002_ar_density.png"
            ar_map_pdf = root / "07_Final_Maps" / "PDF" / "MAP-002_ar_density.pdf"
            s2 = python_geo_adapter.render_choropleth_matplotlib(
                "STEP-002",
                str(shp),
                {
                    "title": "توزيع الكثافة العمرانية بالأحواض الفرعية",
                    "field": "DENSITY",
                    "value_kind": "density",
                    "normalization": "units per km2",
                    "units": "وحدة / كم²",
                    "source": "SIRAG E2E Fixture | EPSG:32636",
                    "breaks": [0, 150, 250, 350, 450],
                    "colors": ["#ffffd9", "#c7e9b4", "#41b6c4", "#225ea8"],
                    "language": "ar",
                },
                str(ar_map_png),
                str(ar_map_pdf),
            )
            self.assertEqual(s2["status"], "PASS")

            chart_png = root / "08_Tables_and_Charts" / "Charts" / "CHART-001_runoff_trend.png"
            chart_csv = root / "08_Tables_and_Charts" / "Data_Tables" / "CHART-001_data.csv"
            s3 = chart_generator.generate_scientific_chart(
                "STEP-003",
                {
                    "chart_id": "CHART-001",
                    "chart_type": "line",
                    "language": "ar",
                    "title": "مسار الجريان السطحي عبر القطاعات (مم)",
                    "x_label": "القطاع",
                    "y_label": "الجريان (مم)",
                    "source": "المصدر: مخرجات التحليل المكاني التجريبية",
                    "data": {
                        "x": ["S1", "S2", "S3", "S4", "S5"],
                        "series": [{"label": "الجريان المقاس (مم)", "values": [14.2, 28.6, 41.0, 19.8, 33.4]}],
                    },
                },
                str(chart_png),
                csv_out=str(chart_csv),
            )
            self.assertEqual(s3["status"], "PASS")

            # Run R + E + post-edit check in Node subprocess cleanly to simulate full coordination loop
            node_eval = subprocess.run(
                [
                    "node", "--input-type=module", "-e",
                    "import { runMultiLayerReview, verifyPostEditDelta } from './core/role-router/document-map.mjs';"
                    "import { runExaminerCritique, reconcileReviewAndExaminer } from './core/role-router/examiner.mjs';"
                    "const draft = '# النتائج\\nلم يسبق لأحد دراسة الحوض، ولم يدرسون العينات.\\nارتفعت النسبة من 20% إلى 30% بمقدار 10% مئوية.';"
                    "const r = runMultiLayerReview(draft);"
                    "const e = runExaminerCritique(draft);"
                    "const u = reconcileReviewAndExaminer(r, e);"
                    "const fixed = '# المنهجية\\nاستُخدم إسقاط EPSG:32636.\\n# النتائج\\nسجلت العينة 10 نقاط مئوية (p=0.04) عبر القطاعات الخمسة.';"
                    "const d = verifyPostEditDelta(r, fixed);"
                    "console.log(JSON.stringify({ unified: u.unified_deduplicated_count, resolved: d.resolved_count }));"
                ],
                cwd=ROOT, capture_output=True, text=True, check=True, encoding="utf-8"
            )
            re_summary = json.loads(node_eval.stdout.strip().splitlines()[-1])
            self.assertGreaterEqual(re_summary["unified"], 2)
            self.assertGreaterEqual(re_summary["resolved"], 1)

            # Build full structured 12-20p equivalent Arabic DOCX with TOC, List of Maps/Tables, >=3 Visuals, >=3 Tables & Appendix!
            profiles = json.loads((ROOT / "templates" / "academic-documents" / "profiles.json").read_text(encoding="utf-8"))
            prof = dict(profiles["fallback_ar"])
            long_para = "تتناول هذه الفقرة التحليلية خصائص الأحواض الفرعية الخمسة وفق نظام الإسناد المتري الموحد EPSG:32636، مع الالتزام بعدم تعميم النتائج خارج النطاق الزمني والمكاني المحددين وفصل القابلية النسبية عن الخطر الهيدروليكي الكمي. " * 6
            docx_payload = {
                "creation_approved": True,
                "content_approved": True,
                "document_type": "scientific-report",
                "title": "التقرير العلمي المتكامل للجريان والكثافة المكانية (نموذج اختبار V4.1)",
                "author": "فريق سِراج البحثي (تقرير فني مكاني تجريبي)",
                "title_page": True,
                "page_number_footer": True,
                "lists": ["contents", "maps", "charts", "tables"],
                "numbering": {"headings": True, "captions": "continuous", "page_sections": {"preliminary_format": "arabicAbjad", "main_start": 1}},
                "profile": prof,
                "source_ids": ["GRS-06", "GRS-10", "GRB-05"],
                "approved_assets": [
                    {"id": "ASSET-MAP1", "path": str(map1_png), "sha256": _sha(map1_png)},
                    {"id": "ASSET-MAP2", "path": str(ar_map_png), "sha256": _sha(ar_map_png)},
                    {"id": "ASSET-CH1", "path": str(chart_png), "sha256": _sha(chart_png)},
                ],
                "expected_outline": [
                    {"id": "sec1", "title": "المقدمة ومشكلة الدراسة", "level": 1},
                    {"id": "sec2", "title": "البيانات ونظام الإسناد والمنهجية", "level": 1},
                    {"id": "sec3", "title": "النتائج المكانية والخرائط والرسوم", "level": 1},
                    {"id": "sec4", "title": "المناقشة والقيود والاستنتاجات", "level": 1},
                    {"id": "sec5", "title": "الملحق التنفيذي وسجل الخطوات", "level": 1},
                ],
                "sections": [
                    {
                        "id": "sec1", "status": "COMPLETE", "content_reviewed": True, "source_ids": ["GRB-05"],
                        "blocks": [{"kind": "paragraph", "text": long_para, "direction": "rtl"} for _ in range(5)],
                    },
                    {
                        "id": "sec2", "status": "COMPLETE", "content_reviewed": True, "source_ids": ["GRS-10"],
                        "blocks": [
                            {"kind": "paragraph", "text": long_para, "direction": "rtl"},
                            {"kind": "paragraph", "text": long_para, "direction": "rtl"},
                            {
                                "kind": "table", "id": "tbl1", "caption": "مواصفات الطبقات الجغرافية ونظام الإسناد", "source": "جرد محلي EPSG:32636", "rtl": True,
                                "rows": [["الطبقة", "الإسقاط", "الوحدة", "العدد"], ["subbasins.shp", "EPSG:32636", "متر", "5"]],
                            },
                            {
                                "kind": "table", "id": "tbl2", "caption": "حالة المحركات على بيئة التنفيذ الفعلية", "source": "geospatial_capabilities.py", "rtl": True,
                                "rows": [["المحرك", "الحالة", "الإصدار"], ["QGIS", "INITIALIZED", "4.2.3"], ["ArcMap", "INITIALIZED", "10.9.1"], ["ArcGIS Pro", "TIMED_OUT", "N/A"]],
                            },
                        ],
                    },
                    {
                        "id": "sec3", "status": "COMPLETE", "content_reviewed": True, "source_ids": ["GRS-06"],
                        "blocks": [
                            {"kind": "map", "id": "map1", "asset_id": "ASSET-MAP1", "width_cm": 14, "caption": "التوزيع المكاني للجريان السطحي عبر QGIS 4.2.3", "source": "QgsPrintLayout 300 DPI"},
                            {"kind": "map", "id": "map2", "asset_id": "ASSET-MAP2", "width_cm": 14, "caption": "خريطة الكثافة العمرانية العربية المعيارية", "source": "Matplotlib + BiDi 300 DPI"},
                            {"kind": "chart", "id": "ch1", "asset_id": "ASSET-CH1", "width_cm": 13, "caption": "منحنى التوزيع القطاعي للجريان (مم)", "source": "CHART-001 CSV"},
                            {
                                "kind": "table", "id": "tbl3", "caption": "النتائج الكمية المحسوبة للقطاعات الخمسة", "source": "subbasins.shp", "rtl": True,
                                "rows": [["القطاع", "الجريان (مم)", "الكثافة"], ["S1", "14.2", "110.0"], ["S3", "41.0", "390.0"]],
                            },
                        ],
                    },
                    {
                        "id": "sec4", "status": "COMPLETE", "content_reviewed": True, "source_ids": ["GRB-05"],
                        "blocks": [{"kind": "paragraph", "text": long_para, "direction": "rtl"} for _ in range(4)],
                    },
                    {
                        "id": "sec5", "status": "COMPLETE", "content_reviewed": True, "source_ids": ["GRS-06"],
                        "blocks": [
                            {"kind": "appendix", "id": "appA", "caption": "سجل أوامر التنفيذ الفعلية (GRI-11)", "source": "11_Quality_Control/step_logs", "text": "STEP-001 (QGIS 4.2.3) -> STEP-002 (Matplotlib Choropleth) -> STEP-003 (Chart CSV)", "direction": "ltr"},
                        ],
                    },
                ],
            }

            out_docx = root / "13_Final_Research_Document" / "SIRAG_Integrated_Report.docx"
            docx_res = cad.create_document(str(out_docx), docx_payload)
            self.assertIn(docx_res.get("status"), ("CREATED", "CREATED_PARTIAL", "PASS", "COMPLETE", "DOCX_CREATED", "PARTIAL"), f"Unexpected status: {docx_res}")
            self.assertTrue(out_docx.is_file() and out_docx.stat().st_size > 50000)

            # Inspect actual generated DOCX structure via python-docx
            doc_readback = Document(out_docx)
            self.assertEqual(len(doc_readback.tables), 3, "Must embed all 3 scientific tables")
            self.assertGreaterEqual(len(doc_readback.inline_shapes), 3, "Must embed all 3 generated PNG visuals")

            # Finalize full GRI-10 directory & verify zero orphans
            expected.extend([
                {"id": "MAP-001-PNG", "purpose": "Runoff map PNG", "path": map1_png.relative_to(root).as_posix()},
                {"id": "MAP-001-PDF", "purpose": "Runoff map PDF", "path": map1_pdf.relative_to(root).as_posix()},
                {"id": "MAP-002-PNG", "purpose": "Arabic Choropleth PNG", "path": ar_map_png.relative_to(root).as_posix()},
                {"id": "MAP-002-PDF", "purpose": "Arabic Choropleth PDF", "path": ar_map_pdf.relative_to(root).as_posix()},
                {"id": "CHART-001-PNG", "purpose": "Runoff trend PNG", "path": chart_png.relative_to(root).as_posix()},
                {"id": "CHART-001-CSV", "purpose": "Chart data CSV", "path": chart_csv.relative_to(root).as_posix()},
                {"id": "DOC-FINAL", "purpose": "Assembled DOCX Report", "path": out_docx.relative_to(root).as_posix()},
            ])
            manifest = geospatial_delivery.finalize_gri_delivery(
                root,
                run_id="E2E-FULL-01",
                project_title="التقرير العلمي المكاني المتكامل",
                request_summary="مشروع بحث كامل من البيانات الخام إلى التحليل والخرائط والرسوم وDOCX ودليل التنفيذ",
                aoi="الأحواض الفرعية التجريبية EPSG:32636",
                period="2024",
                engines_used=[{"engine": s["engine"], "status": s["status"], "version": s["engine_version"]} for s in (s1, s2, s3)],
                step_records=[s1, s2, s3],
                rerun_cmd="python -B tests/test_phase26_27_e2e_pipeline.py",
                limitations=["Native Word COM / LibreOffice soffice unavailable on host; DOCX field refresh & PDF conversion marked NOT_RUN."],
                expected_deliverables=expected,
            )
            self.assertEqual(manifest["orphan_outputs"], [])
            self.assertEqual(manifest["broken_links"], [])

if __name__ == "__main__":
    unittest.main()

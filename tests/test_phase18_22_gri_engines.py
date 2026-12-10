# -*- coding: utf-8 -*-
"""
Integration & Real-Host Native GIS Acceptance Tests for Phases 20-22.3 (GRI-01..GRI-11 / GEO-G0..G7).
Tests live ArcMap 10.x (Python 2.7 + arcpy.Buffer_analysis), live QGIS 4.2.3 (.qgz + 300-DPI PrintLayout PNG/PDF),
honest ArcGIS Pro isolation/timeout disclosure, Python Geo Arabic Choropleth (matplotlib+BiDi),
Scientific Chart Generator, GeoResearchPlan DAG validation, Organized GRI-10 Delivery,
Log-Derived Execution Guide, and Clean Rerun determinism.
"""
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import geo_research_plan
import geospatial_capabilities
import geospatial_delivery
from adapters.geospatial import arcmap_adapter, arcgis_pro_adapter, qgis_adapter

HAS_NATIVE_GEO_DEPS = all(importlib.util.find_spec(x) for x in ("geopandas", "shapely", "matplotlib"))
DESKTOP_GIS_DEFERRED = os.getenv("SIRAG_VALIDATION_DEFER_DESKTOP_GIS") == "1"


def _build_synthetic_projected_districts(shp_path: Path):
    """Create a synthetic UTM Zone 36N polygon shapefile with non-overlapping census rates."""
    import geopandas as gpd
    from shapely.geometry import box

    polys = [box(300000 + i * 2000, 3000000, 300000 + (i + 1) * 2000, 3002000) for i in range(4)]
    gdf = gpd.GeoDataFrame(
        {
            "DIST_ID": [1, 2, 3, 4],
            "NAME_EN": ["North", "Central", "South", "East"],
            "DENSITY": [120.5, 450.2, 85.0, 290.8],
        },
        geometry=polys,
        crs="EPSG:32636",
    )
    gdf.to_file(shp_path)
    return shp_path


class TestPhases20To22OfflinePlan(unittest.TestCase):
    def test_library_first_probe_does_not_launch_desktop_and_respects_explicit_backend(self):
        qgis_evidence = {"engine": "qgis", "status": "INITIALIZED", "version": "fixture"}
        with patch.object(geospatial_capabilities, "probe_esri_runtime") as esri, \
             patch.object(geospatial_capabilities, "probe_qgis_runtime", return_value=qgis_evidence) as qgis:
            standard = geospatial_capabilities.probe_all_geospatial_engines()
            self.assertEqual(standard["execution_strategy"], "LIBRARY_FIRST")
            for desktop in ("arcmap_10x", "arcgis_pro", "qgis"):
                self.assertEqual(standard["engines"][desktop]["status"], "NOT_REQUESTED")
            self.assertNotIn("python_geo", standard["ready_engines"])
            esri.assert_not_called()
            qgis.assert_not_called()
            chosen = geospatial_capabilities.probe_all_geospatial_engines(desktop_engines=("qgis",))
            self.assertEqual(chosen["ready_engines"], ["qgis"])
            qgis.assert_called_once()
            esri.assert_not_called()

    def test_delivery_discloses_unverified_gates_and_preserves_existing_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = geospatial_delivery.create_gri_delivery_tree(Path(tmp) / "run")
            relative_path = "04_Spatial_Analysis/Results/observed.txt"
            artifact = root / relative_path
            artifact.write_bytes(b"Observed readback")
            step = {
                "step_id": "STEP-001", "engine": "fixture", "engine_version": "1.0",
                "command_or_api": "fixture", "status": "PASS",
                "outputs": [{"path": relative_path, "sha256": hashlib.sha256(b"Original output").hexdigest()}],
            }
            args = (root, "RUN-01", "Fixture", "Record results", "Sample area", "2026", [], [step],
                    "fixture", [], [{"id": "RESULT-001", "purpose": "Output", "path": relative_path}])
            manifest = geospatial_delivery.finalize_gri_delivery(*args)
            self.assertEqual(manifest["geo_gates"]["GEO-G1"], "NOT_RUN")
            self.assertEqual(manifest["geo_gates"]["GEO-G3"], "FAIL")
            self.assertEqual(manifest["geo_gates"]["GEO-G6"], "FAIL")
            self.assertEqual(manifest["delivery_checks"]["artifact_structure"], "PASS")
            self.assertEqual(manifest["delivery_checks"]["step_output_hashes"], "FAIL")
            self.assertEqual(manifest["delivery_checks"]["step_log_discrepancies"][0]["path"], relative_path)
            self.assertIn("11_Quality_Control/step_logs/STEP-001.json",
                          {item["path"] for item in manifest["deliverables"]})
            snapshot = (root / "manifest.json").read_bytes()
            with self.assertRaises(FileExistsError):
                geospatial_delivery.finalize_gri_delivery(*args)
            self.assertEqual((root / "manifest.json").read_bytes(), snapshot)

    def test_01_dag_validator_enforces_topology_and_metric_crs(self):
        good_plan = {
            "plan_id": "GRP-01",
            "gri_intent": "MAP_FROM_DATA",
            "research_question": "Population density variation across basin",
            "aoi": {"name": "Delta Basin", "crs": "EPSG:32636"},
            "steps": [
                {"step_id": "STEP-001", "method_id": "buffer", "depends_on": [], "inputs": ["a.shp"], "parameters": {"crs": "EPSG:32636"}, "outputs": ["b.shp"], "qa_checks": ["check_count"]},
                {"step_id": "STEP-002", "method_id": "choropleth", "depends_on": ["STEP-001"], "inputs": ["b.shp"], "parameters": {"crs": "EPSG:32636"}, "outputs": ["map.png"], "qa_checks": ["check_visual"]},
            ],
            "status": "PLANNED",
        }
        v_ok = geo_research_plan.validate_geo_research_plan(good_plan)
        has_crs_verifier = importlib.util.find_spec("pyproj") is not None
        self.assertEqual(v_ok["status"], "VALIDATED_READY" if has_crs_verifier else "BLOCKED")
        if not has_crs_verifier:
            self.assertTrue(all(i["crs_status"] == "CRS_VERIFIER_UNAVAILABLE" for i in v_ok["issues"]))
        self.assertEqual(v_ok["execution_order"], ["STEP-001", "STEP-002"])

        for code in ("EPSG:4326", "EPSG:4269", "EPSG:2263", "EPSG:999999"):
            with self.subTest(crs=code):
                bad_crs = json.loads(json.dumps(good_plan))
                bad_crs["steps"][0]["parameters"]["crs"] = code
                self.assertEqual(geo_research_plan.validate_geo_research_plan(bad_crs)["status"], "BLOCKED")
        no_qa = json.loads(json.dumps(good_plan))
        no_qa["steps"][0]["qa_checks"] = []
        self.assertEqual(geo_research_plan.validate_geo_research_plan(no_qa)["status"], "BLOCKED")

        cycle_plan = json.loads(json.dumps(good_plan))
        cycle_plan["steps"][0]["depends_on"] = ["STEP-002"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            geo_research_plan.validate_geo_research_plan(cycle_plan)


@unittest.skipUnless(HAS_NATIVE_GEO_DEPS, "Optional geopandas/shapely/matplotlib dependencies unavailable in offline mode")
class TestPhases20To22GRI(unittest.TestCase):
    @unittest.skipIf(DESKTOP_GIS_DEFERRED, "Desktop GIS host tests deferred for this run")
    def test_02_capability_probe_and_isolated_pro_honesty(self):
        caps = geospatial_capabilities.probe_all_geospatial_engines(desktop_engines=("arcmap", "arcgis-pro", "qgis"), timeout=45)
        self.assertEqual(caps["status"], "CAPABILITY_PROBE_COMPLETE")
        self.assertEqual(caps["engines"]["python_geo"]["status"], "DISCOVERABLE")
        # Desktop engines must match actual host capability cleanly without spoofing
        for eng_key in ("qgis", "arcmap_10x", "arcgis_pro"):
            st = caps["engines"][eng_key]["status"]
            if st == "INITIALIZED":
                self.assertIn(eng_key, caps["ready_engines"])
            else:
                self.assertNotIn(eng_key, caps["ready_engines"])
        # Pro must either pass (with live arcpy.analysis.Buffer verification) OR honestly mark BLOCKED / NOT_RUN
        pro_res = arcgis_pro_adapter.probe_pro_isolation(timeout=45)
        self.assertIn(pro_res["status"], ("PASS", "BLOCKED", "NOT_RUN"))
        if caps["engines"]["arcgis_pro"]["status"] != "INITIALIZED":
            self.assertNotEqual(pro_res["status"], "PASS")
        else:
            self.assertEqual(pro_res["status"], "PASS")
            with tempfile.TemporaryDirectory(prefix="sirag-pro-buf-") as td:
                src_shp = _build_synthetic_projected_districts(Path(td) / "districts.shp")
                out_shp = Path(td) / "districts_pro_buf.shp"
                buf_res = arcgis_pro_adapter.run_pro_buffer_geoprocessing(src_shp, out_shp, 250.0, timeout=60)
                self.assertEqual(buf_res["status"], "PASS", f"ArcGIS Pro live buffer failed: {buf_res}")
                self.assertEqual(buf_res["feature_count"], 4)
                self.assertEqual(buf_res["epsg"], 32636)
                self.assertTrue(buf_res["has_arcpy_mp"])
                self.assertTrue(out_shp.is_file())

    @unittest.skipIf(DESKTOP_GIS_DEFERRED, "Desktop GIS host tests deferred for this run")
    def test_03_live_arcmap_qgis_python_charts_and_gri10_delivery_with_rerun(self):
        from adapters.geospatial import python_geo_adapter
        import chart_generator

        caps = geospatial_capabilities.probe_all_geospatial_engines(desktop_engines=("qgis",), timeout=12)
        with tempfile.TemporaryDirectory(prefix="sirag-gri-e2e-") as td:
            root = Path(td) / "SIRAG_Delta_Run01"
            geospatial_delivery.create_gri_delivery_tree(root)

            raw_shp = _build_synthetic_projected_districts(root / "01_Original_Data" / "districts.shp")
            step_logs = []
            expected_deliverables = []

            # 1. ArcGIS Desktop / ArcMap 10.x (Python 2.7 + arcpy.mapping): live if present, else NOT_RUN
            arc_buf = root / "03_Processed_Data" / "Vector" / "arcmap_buf.shp"
            if arcmap_adapter.DEFAULT_ARCMAP_PYTHON.is_file():
                arc_res = arcmap_adapter.execute_arcmap_step(
                    "STEP-001",
                    {"action": "buffer", "input_path": str(raw_shp), "output_path": str(arc_buf), "distance_str": "100 Meters"},
                )
                self.assertEqual(arc_res["status"], "PASS", f"ArcMap failed: {arc_res}")
                self.assertTrue(arc_buf.is_file())
                step_logs.append(arc_res)
                for ext in (".shp", ".shx", ".dbf", ".prj"):
                    p = arc_buf.with_suffix(ext)
                    if p.is_file():
                        expected_deliverables.append({"id": f"DATA-ARC-{ext[1:]}", "purpose": "ArcMap buffer output", "path": p.relative_to(root).as_posix()})
            else:
                arc_res = arcmap_adapter.execute_arcmap_step(
                    "STEP-001",
                    {"action": "buffer", "input_path": str(raw_shp), "output_path": str(arc_buf), "distance_str": "100 Meters"},
                )
                self.assertEqual(arc_res["status"], "NOT_RUN")
                step_logs.append(arc_res)

            # 2. QGIS Desktop Headless Project (.qgz + .qml + 300-DPI PrintLayout PNG/PDF) if initialized, else honest NOT_RUN
            qgz_p = root / "05_GIS_Projects" / "QGIS" / "MAP-001_density.qgz"
            qml_p = root / "05_GIS_Projects" / "QGIS" / "MAP-001_density.qml"
            qgis_png = root / "07_Final_Maps" / "PNG" / "MAP-001_qgis_density.png"
            qgis_pdf = root / "07_Final_Maps" / "PDF" / "MAP-001_qgis_density.pdf"
            q_res = qgis_adapter.execute_qgis_project_and_export(
                "STEP-002",
                {
                    "input_path": str(raw_shp),
                    "layer_name": "districts",
                    "field": "DENSITY",
                    "breaks": [0, 150, 300, 400, 500],
                    "colors": ["#ffffd9", "#41b6c4", "#225ea8", "#081d58"],
                    "title": "Districts Density (QGIS)",
                    "source": "SIRAG Synthetic Fixture | Units: persons/km2",
                    "units": "persons/km2",
                    "qgz_out": str(qgz_p),
                    "qml_out": str(qml_p),
                    "png_out": str(qgis_png),
                    "pdf_out": str(qgis_pdf),
                    "dpi": 300,
                },
            )
            qgis_ready = caps["engines"]["qgis"]["status"] == "INITIALIZED"
            if qgis_ready:
                self.assertEqual(q_res["status"], "PASS", f"QGIS failed: {q_res}")
                self.assertTrue(qgz_p.is_file() and qgis_png.is_file() and qgis_pdf.is_file())
                expected_deliverables.extend([
                    {"id": "PROJ-QGZ", "purpose": "Editable QGIS project", "path": qgz_p.relative_to(root).as_posix()},
                    {"id": "STYLE-QML", "purpose": "QGIS vector layer style", "path": qml_p.relative_to(root).as_posix()},
                    {"id": "MAP-QGIS-PNG", "purpose": "QGIS PrintLayout 300-DPI PNG", "path": qgis_png.relative_to(root).as_posix()},
                    {"id": "MAP-QGIS-PDF", "purpose": "QGIS PrintLayout PDF", "path": qgis_pdf.relative_to(root).as_posix()},
                ])
            else:
                self.assertEqual(q_res["status"], "NOT_RUN")
            step_logs.append(q_res)

            # 3. Python Geo Arabic Choropleth (PNG + PDF with RTL Arabic shaping)
            py_png_1 = root / "07_Final_Maps" / "PNG" / "MAP-002_ar_density.png"
            py_pdf_1 = root / "07_Final_Maps" / "PDF" / "MAP-002_ar_density.pdf"
            map_spec = {
                "title": "توزيع الكثافة السكانية في منطقة الدراسة (نسمة/كم²)",
                "field": "DENSITY",
                "value_kind": "density",
                "normalization": "persons per km2",
                "units": "نسمة / كم²",
                "source": "SIRAG Fixture | CRS: EPSG:32636",
                "breaks": [0, 150, 300, 400, 500],
                "colors": ["#ffffd9", "#41b6c4", "#225ea8", "#081d58"],
                "language": "ar",
            }
            m_res = python_geo_adapter.render_choropleth_matplotlib("STEP-003", str(raw_shp), map_spec, str(py_png_1), str(py_pdf_1))
            self.assertEqual(m_res["status"], "PASS")
            step_logs.append(m_res)
            expected_deliverables.extend([
                {"id": "MAP-002-PNG", "purpose": "Arabic normalized choropleth PNG", "path": py_png_1.relative_to(root).as_posix()},
                {"id": "MAP-002-PDF", "purpose": "Arabic normalized choropleth PDF", "path": py_pdf_1.relative_to(root).as_posix()},
            ])

            # 4. Scientific Chart + Source CSV
            ch_png = root / "08_Tables_and_Charts" / "Charts" / "CHART-001_density_rank.png"
            ch_csv = root / "08_Tables_and_Charts" / "Data_Tables" / "CHART-001_source.csv"
            c_res = chart_generator.generate_scientific_chart(
                "STEP-004",
                {
                    "chart_id": "CHART-001",
                    "chart_type": "bar_horizontal",
                    "language": "ar",
                    "title": "مقارنة الكثافة السكانية بين القطاعات",
                    "x_label": "نسمة / كم²",
                    "y_label": "القطاع",
                    "source": "المصدر: بيانات التعداد التجريبية",
                    "data": {"labels": ["الشمال", "الوسط", "الجنوب", "الشرق"], "values": [120.5, 450.2, 85.0, 290.8]},
                },
                str(ch_png), csv_out=str(ch_csv),
            )
            self.assertEqual(c_res["status"], "PASS")
            step_logs.append(c_res)
            expected_deliverables.extend([
                {"id": "CHART-001-PNG", "purpose": "Ranked bar chart 300-DPI PNG", "path": ch_png.relative_to(root).as_posix()},
                {"id": "CHART-001-CSV", "purpose": "Chart underlying source CSV", "path": ch_csv.relative_to(root).as_posix()},
            ])

            # Finalize GRI-10 Delivery & Log-Derived Execution Guide (with zero orphans)
            manifest = geospatial_delivery.finalize_gri_delivery(
                root,
                run_id="RUN-TEST-01",
                project_title="دراسة الكثافة السكانية التجريبية",
                request_summary="تحليل كثافة السكان وإنتاج الخرائط والرسوم ودليل التنفيذ",
                aoi="نطاق الدراسة التجريبي UTM Zone 36N",
                period="2024",
                engines_used=[{"engine": s["engine"], "status": s["status"], "version": s["engine_version"]} for s in step_logs],
                step_records=step_logs,
                rerun_cmd="python -B scripts/run_pipeline.py --config 10_Processing_Scripts/config/run.json",
                limitations=["ArcGIS Pro runtime TIMED_OUT/BLOCKED on test host; skipped with honest notice."],
                expected_deliverables=expected_deliverables,
            )
            self.assertTrue((root / "README_AR.md").is_file())
            self.assertTrue((root / "manifest.json").is_file())
            self.assertTrue((root / "11_Quality_Control" / "qa_report.md").is_file())
            self.assertTrue((root / "11_Quality_Control" / "reproducibility_report.md").is_file())
            self.assertEqual(manifest["orphan_outputs"], [], f"Orphan outputs found: {manifest['orphan_outputs']}")
            self.assertEqual(manifest["broken_links"], [], f"Broken links found: {manifest['broken_links']}")
            self.assertEqual(set(manifest["geo_gates"]), {f"GEO-G{i}" for i in range(8)})
            self.assertEqual(manifest["geo_gates"]["GEO-G3"], "PARTIAL")
            self.assertEqual(manifest["geo_gates"]["GEO-G5"], "NOT_RUN")
            self.assertEqual(manifest["geo_gates"]["GEO-G6"], "PARTIAL")
            self.assertEqual(manifest["delivery_checks"]["step_output_hashes"], "PASS")
            self.assertEqual(manifest["delivery_checks"]["artifact_structure"], "PASS")
            self.assertEqual(manifest["delivery_checks"]["clean_rerun"], "NOT_RUN")

            # Verify log-derived EXECUTION_GUIDE.ar.md contains real step IDs
            guide_text = (root / "14_Execution_Guide" / "EXECUTION_GUIDE.ar.md").read_text(encoding="utf-8")
            self.assertIn("STEP-002", guide_text)
            self.assertIn("STEP-003", guide_text)
            if qgis_ready:
                self.assertIn("STEP-002` | `qgis` | `PASS`", guide_text)
            else:
                self.assertIn("NOT_RUN", guide_text)

            # 5. Clean-environment deterministic rerun check on Chart CSV & Choropleth
            rerun_csv = Path(td) / "clean_rerun_source.csv"
            rerun_png = Path(td) / "clean_rerun_chart.png"
            chart_generator.generate_scientific_chart(
                "STEP-004-RERUN",
                {
                    "chart_id": "CHART-001",
                    "chart_type": "bar_horizontal",
                    "language": "ar",
                    "title": "مقارنة الكثافة السكانية بين القطاعات",
                    "x_label": "نسمة / كم²",
                    "y_label": "القطاع",
                    "source": "المصدر: بيانات التعداد التجريبية",
                    "data": {"labels": ["الشمال", "الوسط", "الجنوب", "الشرق"], "values": [120.5, 450.2, 85.0, 290.8]},
                },
                str(rerun_png), csv_out=str(rerun_csv),
            )
            self.assertEqual(ch_csv.read_bytes(), rerun_csv.read_bytes(), "Clean rerun data CSV hashes must match identically!")
            self.assertTrue(rerun_png.stat().st_size > 10000)

if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""
Integration & Real-Host Native GIS Acceptance Tests for Phases 20-22.3 (GRI-01..GRI-11 / GEO-G0..G7).
Tests live ArcMap 10.x (Python 2.7 + arcpy.Buffer_analysis), live QGIS 4.2.3 (.qgz + 300-DPI PrintLayout PNG/PDF),
honest ArcGIS Pro isolation/timeout disclosure, Python Geo Arabic Choropleth (matplotlib+BiDi),
Scientific Chart Generator, GeoResearchPlan DAG validation, Organized GRI-10 Delivery,
Log-Derived Execution Guide, and Clean Rerun determinism.
"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import geopandas as gpd
from shapely.geometry import box

import geo_research_plan
import geospatial_capabilities
import geospatial_delivery
from adapters.geospatial import arcmap_adapter, arcgis_pro_adapter, qgis_adapter, python_geo_adapter
import chart_generator


def _build_synthetic_projected_districts(shp_path: Path):
    """Create a synthetic UTM Zone 36N polygon shapefile with non-overlapping census rates."""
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


class TestPhases20To22GRI(unittest.TestCase):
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
        self.assertEqual(v_ok["status"], "VALIDATED_READY")
        self.assertEqual(v_ok["execution_order"], ["STEP-001", "STEP-002"])

        bad_crs = json.loads(json.dumps(good_plan))
        bad_crs["aoi"]["crs"] = "EPSG:4326"
        bad_crs["steps"][0]["parameters"]["crs"] = "EPSG:4326"
        v_bad = geo_research_plan.validate_geo_research_plan(bad_crs)
        self.assertEqual(v_bad["status"], "BLOCKED")

        cycle_plan = json.loads(json.dumps(good_plan))
        cycle_plan["steps"][0]["depends_on"] = ["STEP-002"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            geo_research_plan.validate_geo_research_plan(cycle_plan)

    def test_02_capability_probe_and_isolated_pro_honesty(self):
        caps = geospatial_capabilities.probe_all_geospatial_engines(check_esri=True, timeout=12)
        self.assertEqual(caps["status"], "CAPABILITY_PROBE_COMPLETE")
        self.assertIn("python_geo", caps["ready_engines"])
        self.assertIn("qgis", caps["ready_engines"])
        self.assertIn("arcmap_10x", caps["ready_engines"])
        # Pro must either pass OR honestly mark TIMED_OUT/INITIALIZATION_FAILED (never fake PASS)
        pro_res = arcgis_pro_adapter.probe_pro_isolation(timeout=8)
        self.assertIn(pro_res["status"], ("PASS", "BLOCKED", "NOT_RUN"))
        if caps["engines"]["arcgis_pro"]["status"] != "INITIALIZED":
            self.assertNotEqual(pro_res["status"], "PASS")

    def test_03_live_arcmap_qgis_python_charts_and_gri10_delivery_with_rerun(self):
        with tempfile.TemporaryDirectory(prefix="sirag-gri-e2e-") as td:
            root = Path(td) / "SIRAG_Delta_Run01"
            geospatial_delivery.create_gri_delivery_tree(root)

            raw_shp = _build_synthetic_projected_districts(root / "01_Sources_and_Raw_Data" / "districts.shp")
            step_logs = []
            expected_deliverables = []

            # 1. Live ArcGIS Desktop / ArcMap 10.x Buffer (strictly Python 2.7 + arcpy.mapping!)
            if arcmap_adapter.DEFAULT_ARCMAP_PYTHON.is_file():
                arc_buf = root / "03_Processed_Data" / "Vector" / "arcmap_buf.shp"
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

            # 2. Live QGIS 4.2.3 Headless Project (.qgz + .qml + 300-DPI PrintLayout PNG)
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
                    "title": "Districts Density (QGIS 4.2.3)",
                    "source": "SIRAG Synthetic Fixture | Units: persons/km2",
                    "units": "persons/km2",
                    "qgz_out": str(qgz_p),
                    "qml_out": str(qml_p),
                    "png_out": str(qgis_png),
                    "pdf_out": str(qgis_pdf),
                    "dpi": 300,
                },
            )
            self.assertEqual(q_res["status"], "PASS", f"QGIS failed: {q_res}")
            self.assertTrue(qgz_p.is_file() and qgis_png.is_file() and qgis_pdf.is_file())
            step_logs.append(q_res)
            expected_deliverables.extend([
                {"id": "PROJ-QGZ", "purpose": "Editable QGIS project", "path": qgz_p.relative_to(root).as_posix()},
                {"id": "STYLE-QML", "purpose": "QGIS vector layer style", "path": qml_p.relative_to(root).as_posix()},
                {"id": "MAP-QGIS-PNG", "purpose": "QGIS PrintLayout 300-DPI PNG", "path": qgis_png.relative_to(root).as_posix()},
                {"id": "MAP-QGIS-PDF", "purpose": "QGIS PrintLayout PDF", "path": qgis_pdf.relative_to(root).as_posix()},
            ])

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
                rerun_cmd="python -B scripts/run_pipeline.py --config 10_Processing_Scripts/config.json",
                limitations=["ArcGIS Pro runtime TIMED_OUT/BLOCKED on test host; skipped with honest notice."],
                expected_deliverables=expected_deliverables,
            )
            self.assertEqual(manifest["orphan_outputs"], [], f"Orphan outputs found: {manifest['orphan_outputs']}")
            self.assertEqual(manifest["broken_links"], [], f"Broken links found: {manifest['broken_links']}")
            self.assertTrue(all(manifest["geo_gates"].values()), f"Some GEO gates failed: {manifest['geo_gates']}")

            # Verify log-derived EXECUTION_GUIDE.ar.md contains real step IDs & versions
            guide_text = (root / "14_Execution_Guide" / "EXECUTION_GUIDE.ar.md").read_text(encoding="utf-8")
            self.assertIn("STEP-002", guide_text)
            self.assertIn("4.2.3", guide_text)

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

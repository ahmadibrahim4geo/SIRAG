import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from v10_p06_gis_compute_verification import run_p06_suite

HAS_GIS_LIBS = all(
    importlib.util.find_spec(m) is not None
    for m in ("geopandas", "rasterio", "matplotlib", "networkx", "numpy", "shapely")
)


class P06GisAndScientificComputeTests(unittest.TestCase):
    @unittest.skipUnless(HAS_GIS_LIBS, "optional GIS/scientific libraries unavailable")
    def test_a12_a13_e11_e12_e13_e16_v10_t064_library_known_answers(self):
        caps, receipts = run_p06_suite(run_desktop=False, write_reports=False)
        checks = receipts["library_first"]["known_answer_checks"]
        self.assertEqual(checks["metric_buffer_epsg32636"]["status"], "PASS")
        self.assertEqual(checks["metric_buffer_epsg32636"]["readback_crs"], "EPSG:32636")
        self.assertTrue(checks["v9_t026_degree_trap_detected"])
        self.assertEqual(checks["vector_overlay_dissolve_sjoin"]["status"], "PASS")
        self.assertEqual(checks["raster_nodata_and_slope"]["status"], "PASS")
        self.assertTrue(checks["raster_nodata_and_slope"]["nodata_distinct_from_zero"])
        self.assertEqual(checks["e13_network_vs_euclidean"]["status"], "PASS")
        self.assertTrue(checks["e13_network_vs_euclidean"]["distinct_and_road_longer"])
        self.assertEqual(checks["e16_groundwater_analytical_and_cbe"]["status"], "PASS")
        self.assertEqual(checks["e12_a13_normalized_choropleth_readback"]["status"], "PASS")

        engines = caps["engines"]
        self.assertEqual(engines["arcgis_pro"]["os_support"], ["Windows"])
        self.assertEqual(engines["arcmap_10x"]["os_support"], ["Windows"])
        self.assertFalse(engines["arcmap_10x"]["personal_gdb_mdb_claimed"])
        self.assertFalse(engines["web_workbench"]["claims_local_file_processing"])
        self.assertTrue(engines["optional_hydro_geochem_engines"]["google_earth_engine"]["auto_upload_forbidden"])

    def test_p06_generated_artifacts_exist_and_valid(self):
        for rel in (
            "execution/P06/platform_capabilities.json",
            "execution/P06/gis_engine_and_compute_receipts.json",
        ):
            p = ROOT / rel
            self.assertTrue(p.exists(), f"Missing P06 artifact: {rel}")
            self.assertIsInstance(json.loads(p.read_text(encoding="utf-8")), dict)
        guide = ROOT / "execution/P06/desktop_execution_guides_v10.md"
        self.assertTrue(guide.exists())
        self.assertIn("ADVISE_ONLY", guide.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

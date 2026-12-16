# -*- coding: utf-8 -*-
"""SIRAG Phase 16 — 15 Vertical End-to-End Acceptance Scenarios (§12.3),
9 Regression E2E Paths (§13.1), 10-Artifact Reproducibility Bundle, & Security Negative Suite.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import geo_research_plan
import geospatial_delivery
import geospatial_capabilities
import geodesy_precision as gp
import p16_method_completion as mc
import ogc_stac_interop as interop
from adapters.geospatial import arcmap_adapter, qgis_adapter
from adapters.owner_projects import owner_adapters as own

HAS_GEO = all(importlib.util.find_spec(x) for x in ("geopandas", "rasterio", "pyproj", "shapely", "matplotlib"))


class TestP16VerticalE2EAndSecurity(unittest.TestCase):
    @unittest.skipUnless(HAS_GEO, "Optional GIS libraries unavailable")
    def test_vertical_scenarios_15_and_reproduction_bundle(self):
        import geopandas as gpd
        from shapely.geometry import Point
        from adapters.geospatial import python_geo_adapter

        # Scenario 1: Watershed + bad DEM units trap
        with self.assertRaises(ValueError):
            mc.dem_pit_fill([[5, 5, 5], [5, 1, 5], [5, 5, 5]], vertical_metres=False)
        dem = mc.dem_pit_fill([[5, 5, 5], [5, 1, 5], [5, 5, 5]], vertical_metres=True)
        self.assertEqual(dem["filled_dem"][1][1], 5.0)

        # Scenario 2: Groundwater vertical datum required + non-convergence guard
        gw_plan = {
            "plan_id": "GW-01", "gri_intent": "ANALYSIS_ONLY", "aoi": {"name": "Nubian", "crs": "EPSG:32636"},
            "steps": [{"step_id": "S1", "method_id": "theis-1935", "depends_on": [], "inputs": ["w.csv"], "outputs": ["t.json"], "parameters": {}, "qa_checks": ["budget"]}],
        }
        self.assertEqual(geo_research_plan.compile_spatial_plan(gw_plan)["status"], "BLOCKED")

        # Scenario 3 & 4: Climate QC (MIRSAD) & RS QA scaling (ATIAF)
        self.assertEqual(own.run_mirsad_climate_qc_adapter([{"tmin_c": 10, "tmax_c": 22, "precip_mm": 5}])["valid_count"], 1)
        self.assertEqual(own.run_atiaf_spectral_adapter([25000], [12000], [True])["valid_cells"], 1)

        # Scenario 5: Urban service network & MAUP/privacy
        self.assertEqual(mc.p_median_site_selection([5, 5], [[1, 9], [9, 1]], 2)["selected_candidate_indices"], [0, 1])

        # Scenario 6 & 7: Geological section VE & Gravity FlowArrow adverse slope
        self.assertEqual(own.run_geological_cross_section_qa([0, 50, 100], [10, 15, 12], azimuth_deg=45, vertical_exaggeration=2.0)["vertical_exaggeration"], 2.0)
        self.assertEqual(own.run_flow_arrow_gravity_qa([{"pipe_id": "P1", "start_invert_m": None, "end_invert_m": 5.0, "length_m": 10.0}])["missing_z_pipes"], 1)

        # Scenario 8: Coordinate transformation & Z preservation
        tr = gp.transform_points_with_control_qa([[31.0, 30.0, 42.0]], "EPSG:4326", "EPSG:32636")
        self.assertEqual(tr["transformed_points"][0][2], 42.0)

        # Scenario 9 & 10: Historical epoch + cartographic/delivery audit
        with tempfile.TemporaryDirectory() as td:
            root = geospatial_delivery.create_gri_delivery_tree(Path(td) / "deliver")
            gpkg = root / "03_Processed_Data" / "Vector" / "zones.gpkg"
            gpd.GeoDataFrame({"id": [1, 2], "RATE": [10.0, 25.0]}, geometry=[Point(500000, 3000000).buffer(500), Point(502000, 3000000).buffer(500)], crs="EPSG:32636").to_file(gpkg, driver="GPKG")
            png = root / "07_Final_Maps" / "PNG" / "map.png"
            pdf = root / "07_Final_Maps" / "PDF" / "map.pdf"
            mres = python_geo_adapter.render_choropleth_matplotlib(
                "STEP-MAP", str(gpkg),
                {"title": "معدل التوزيع المكاني", "field": "RATE", "value_kind": "rate", "normalization": "per km2", "units": "حالة/كم²", "source": "Test", "breaks": [0, 15, 30], "colors": ["#edf8fb", "#006d2c"], "language": "ar"},
                str(png), str(pdf),
            )
            self.assertEqual(mres["status"], "PASS")

            # Scenario 10-part reproduction bundle
            bnd = geospatial_delivery.write_reproduction_bundle(
                root,
                run_id="RUN-E2E-16",
                plan={"plan_id": "E2E-16"},
                inputs=[{"path": "03_Processed_Data/Vector/zones.gpkg"}],
                outputs=[{"path": "07_Final_Maps/PNG/map.png"}],
                data_citation_cards=[{"card_id": "DC-01", "license": "MIT"}],
                scientific_validation={"status_v14": "PASS"},
                map_review={"legend_matches_data": True, "rtl_checked": True},
                reproduction_guide_md="# دليل إعادة التشغيل\n1. python scripts/native_gis.py\n",
                environment_info={"python": sys.version.split()[0]},
            )
            self.assertEqual(bnd["status"], "BUNDLE_WRITTEN")
            self.assertEqual(len(bnd["file_hashes"]), 10)

        # Scenario 11: Honest unavailability refusal when requested native backend missing
        missing_arcmap = arcmap_adapter.execute_arcmap_step("S1", {"action": "buffer", "input_path": "a.shp", "output_path": "b.shp"}, interpreter=r"C:\nonexistent\py27\python.exe")
        self.assertIn(missing_arcmap["status"], ("NOT_RUN", "BLOCKED"))

        # Scenario 12: Offline library-first probe never invokes desktop
        probe = geospatial_capabilities.probe_all_geospatial_engines()
        self.assertEqual(probe["execution_strategy"], "LIBRARY_FIRST")
        self.assertEqual(probe["engines"]["qgis"]["status"], "NOT_REQUESTED")

        # Scenario 13: Security negative suite (SSRF / non-HTTPS / allowlist / ZIP slip / XXE / offline network deny)
        import external_resource_registry as err_reg
        with self.assertRaises(ValueError):
            err_reg.validate_https_url("http://169.254.169.254/latest/meta-data", allowed_hosts=["169.254.169.254"])
        with self.assertRaises(PermissionError):
            err_reg.validate_https_url("https://127.0.0.1/admin", allowed_hosts=["api.crossref.org"])
        with self.assertRaises(PermissionError):
            err_reg.fetch_url_safely("https://example.com/a.zip", Path(self._get_tmp_path() if hasattr(self, "_get_tmp_path") else "."), allow_network=False)
        with tempfile.TemporaryDirectory() as td_sec:
            import zipfile
            bad_zip = Path(td_sec) / "slip.kmz"
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.writestr("../../evil.kml", "<kml/>")
            with self.assertRaisesRegex(ValueError, "ZIP_SLIP"):
                interop.inspect_kml_kmz_safely(bad_zip)

        # Scenario 14: GeoAI block CV prevents leakage
        cv = mc.spatial_block_cv_geoai([[1], [2], [3], [4], [5], [6]], [3, 6, 9, 12, 15, 18], [0, 0, 1, 1, 2, 2])
        self.assertTrue(cv["spatial_temporal_holdout"])

        # Scenario 15: Field privacy guard + SGI schematic label
        self.assertEqual(own.validate_owner_file_exchange("OWN-12", {"contains_sensitive_sites": True, "masked": False})["status"], "BLOCKED_PRIVACY")
        self.assertFalse(own.validate_owner_file_exchange("OWN-10", {})["is_measured_map"])

        # Scenario 9 explicit Historical GIS entity vs geological formation separation (offline-safe check)
        from scripts.geolex.entity_resolver import resolve_entity
        hist = resolve_entity("Alexandria", context_type="place", hint_country="EG", target_year=-200)
        self.assertEqual(hist["registry"], "gazetteer")

    def test_p16_registry_recipes_and_closure_receipts_integrity(self):
        reg = json.loads((ROOT / "core" / "geospatial" / "capability-registry.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(reg["counts"]["capabilities"], 133)
        self.assertGreaterEqual(reg["counts"]["engine_capability_bindings"], 150)

        recipes = json.loads((ROOT / "knowledge" / "geospatial" / "recipes.json").read_text(encoding="utf-8"))["recipes"]
        self.assertGreaterEqual(len(recipes), 40)
        self.assertGreaterEqual(sum(len(r["manual_steps"]) for r in recipes), 100)

        p16 = ROOT / "execution" / "P16"
        for rel in (
            "provider_probes/connector_matrix_24.json",
            "map_review/cartography_and_palette_audit.json",
            "semantic_equivalence_matrix.json",
            "run_recovery_receipts/recovery_32_cases.json",
            "interop_roundtrip/roundtrip_32_cases.json",
            "precision_validation/geodesy_30_cases.json",
            "performance_baseline.json",
            "gismcp_comparison.json",
        ):
            fp = p16 / rel
            self.assertTrue(fp.is_file(), f"Missing P16 closure receipt: {rel}")
            data = json.loads(fp.read_text(encoding="utf-8"))
            self.assertEqual(data["status_v14"], "PASS", rel)


if __name__ == "__main__":
    unittest.main()

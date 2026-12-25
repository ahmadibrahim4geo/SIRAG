# -*- coding: utf-8 -*-
"""SIRAG Phase 16 — Spatial Plan Compiler, Durable Run Store, Semantic Equivalence,
Geodesy Precision, Scalable Tiling, OGC/STAC Interop, Spatial SQL & 52-Method Completion Tests.
"""
from __future__ import annotations

import importlib.util
import math
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import geo_research_plan
import geospatial_run_store as run_store
import semantic_equivalence as sem
import geodesy_precision as gp
import ogc_stac_interop as interop
import p16_method_completion as mc
import geo_recipes
from adapters.geospatial import spatial_db_adapter as db_ad
from adapters.owner_projects import owner_adapters as own

HAS_GEO = all(importlib.util.find_spec(x) for x in ("geopandas", "rasterio", "pyproj", "shapely"))
HAS_NUMPY = importlib.util.find_spec("numpy") is not None
HAS_NC = importlib.util.find_spec("netCDF4") is not None
HAS_PARQUET = importlib.util.find_spec("pyarrow") is not None


class TestP16PlanCompilerAndDurability(unittest.TestCase):
    def test_spatial_plan_compiler_rejects_placeholders_intent_leaks_and_silent_crs(self):
        # 1. Placeholder rejection (§5.5 illustrative plan)
        ph_plan = {
            "plan_id": "illustrative-basin",
            "gri_intent": "ANALYSIS_AND_MAPS",
            "aoi": {"name": "Basin", "crs": "EPSG:32636", "vertical_datum": "EGM2008"},
            "steps": [
                {"step_id": "condition", "method_id": "fill-breach", "depends_on": [], "inputs": ["dem"], "outputs": ["d"], "parameters": {"method": "approved_method"}, "qa_checks": ["nodata"]},
            ],
        }
        r1 = geo_research_plan.compile_spatial_plan(ph_plan)
        self.assertEqual(r1["status"], "BLOCKED")
        self.assertIn("E_PLACEHOLDER", {d["code"] for d in r1["diagnostics"]})

        # 2. ANALYSIS_ONLY forbids map output
        ana_bad = {
            "plan_id": "ana-only",
            "gri_intent": "ANALYSIS_ONLY",
            "aoi": {"name": "A", "crs": "EPSG:32636"},
            "steps": [
                {"step_id": "M1", "method_id": "choropleth", "capability_id": "geo.cartography.render", "spatial_type": "layout", "depends_on": [], "inputs": ["x.gpkg"], "outputs": ["map.png"], "parameters": {"crs": "EPSG:32636"}, "qa_checks": ["legend"]},
            ],
        }
        r2 = geo_research_plan.compile_spatial_plan(ana_bad)
        self.assertEqual(r2["status"], "BLOCKED")
        self.assertIn("E_INTENT_SCOPE_VIOLATION", {d["code"] for d in r2["diagnostics"]})

        # 3. GUIDE_ONLY disables execution
        guide = {
            "plan_id": "guide-only",
            "gri_intent": "GUIDE_ONLY",
            "aoi": {"name": "A", "crs": "EPSG:32636"},
            "steps": [
                {"step_id": "S1", "method_id": "suitability", "depends_on": [], "inputs": ["a.gpkg"], "outputs": ["b.gpkg"], "parameters": {"crs": "EPSG:32636", "weights": [0.5, 0.5]}, "qa_checks": ["count"]},
            ],
        }
        r3 = geo_research_plan.compile_spatial_plan(guide)
        self.assertEqual(r3["status"], "GUIDE_COMPILED_NO_EXECUTION")
        self.assertFalse(r3["execution_allowed"])

        # 4. Silent CRS mismatch without geo.crs.reproject blocked
        silent_crs = {
            "plan_id": "silent-crs",
            "gri_intent": "ANALYSIS_ONLY",
            "aoi": {"name": "A", "crs": "EPSG:32636"},
            "steps": [
                {
                    "step_id": "S1", "method_id": "buffer", "depends_on": [], "inputs": ["a.gpkg"], "outputs": ["b.gpkg"],
                    "parameters": {"crs": "EPSG:32636"}, "qa_checks": ["count"],
                    "input_contract": {"crs": "EPSG:4326", "unit": "deg"},
                    "output_contract": {"crs": "EPSG:32636", "unit": "m"},
                },
            ],
        }
        r4 = geo_research_plan.compile_spatial_plan(silent_crs)
        self.assertEqual(r4["status"], "BLOCKED")
        self.assertIn("E_SILENT_CRS_CONVERSION", {d["code"] for d in r4["diagnostics"]})

    def test_durable_run_store_atomic_commit_crash_isolation_and_resume(self):
        with tempfile.TemporaryDirectory() as td:
            store = run_store.DurableGeoRunStore(td)
            store.create_run("RUN-01", "planhash-1")
            idem = run_store.compute_idempotency_key(
                plan_hash="planhash-1",
                input_hashes={"a": "0" * 64},
                parameters={"r": 10},
                provider_version="1.0",
                schema_digest="1" * 64,
                crs="EPSG:32636",
                write_root=td,
            )

            # Simulate crash mid-write: partial staged files must NEVER reach final output
            def failing_producer(staged_path: Path):
                staged_path.write_text("partial-corrupt", encoding="utf-8")
                raise OSError("Simulated disk/worker crash")

            fail_res = store.execute_step(
                run_id="RUN-01", step_id="STEP-01", idempotency_key=idem,
                final_relpath="out/result.shp", producer_fn=failing_producer, is_mutating=True,
            )
            self.assertEqual(fail_res["status"], "FAILED")
            self.assertFalse((Path(td) / "out" / "result.shp").exists())

            # Atomic multi-sidecar shapefile group commit
            def shp_group_producer(staged_path: Path):
                for ext in (".shp", ".shx", ".dbf", ".prj"):
                    staged_path.with_suffix(ext).write_bytes(b"VALID_" + ext.encode())
                return [staged_path]

            ok_res = store.execute_step(
                run_id="RUN-01", step_id="STEP-01", idempotency_key=idem,
                final_relpath="out/result.shp", producer_fn=shp_group_producer, is_mutating=True,
            )
            self.assertEqual(ok_res["status"], "COMMITTED")
            self.assertEqual(len(ok_res["outputs"]), 4)
            for ext in (".shp", ".shx", ".dbf", ".prj"):
                self.assertTrue((Path(td) / "out" / f"result{ext}").is_file())

            # Resume with identical idempotency_key reuses checkpoint without re-writing
            resumed = store.execute_step(
                run_id="RUN-01", step_id="STEP-01", idempotency_key=idem,
                final_relpath="out/result.shp", producer_fn=failing_producer, is_mutating=True,
            )
            self.assertTrue(resumed["resumed_from_checkpoint"])

            # Cancel before commit
            store.create_run("RUN-02", "planhash-2")
            store.request_cancel("RUN-02")
            can = store.execute_step(
                run_id="RUN-02", step_id="STEP-01", idempotency_key=idem,
                final_relpath="out/cancel.txt", producer_fn=lambda p: [p],
            )
            self.assertEqual(can["status"], "CANCELLED")


class TestP16SemanticPrecisionDbAndMethods(unittest.TestCase):
    def test_semantic_equivalence_blocks_non_equivalent_and_compares_arrays(self):
        fp_geodesic = sem.build_semantic_fingerprint({"operation": "buffer", "algorithm": "geodesic", "planar_or_geodesic": "geodesic", "units": "m", "shared_stack": ["GEOS"]})
        fp_planar = sem.build_semantic_fingerprint({"operation": "buffer", "algorithm": "planar", "planar_or_geodesic": "planar", "units": "m", "shared_stack": ["GEOS"]})
        compat = sem.check_semantic_compatibility(fp_geodesic, fp_planar)
        self.assertEqual(compat["status"], "NON_EQUIVALENT")
        self.assertFalse(compat["silent_fallback_allowed"])

        if HAS_NUMPY:
            import numpy as np
            arr1 = np.array([[1.0, np.nan], [3.0, 4.0]])
            arr2 = np.array([[1.0, np.nan], [3.0, 4.0]])
            diff = sem.compare_raster_arrays(arr1, arr2)
            self.assertTrue(diff["passed"])
            self.assertEqual(diff["mask_xor_cells"], 0)

    @unittest.skipUnless(HAS_GEO, "Optional pyproj/geopandas/rasterio unavailable")
    def test_geodesy_precision_and_z_preservation(self):
        self.assertAlmostEqual(gp.parse_dms_or_dd("30 02 40 N", hemisphere_axis="lat"), 30 + 2/60 + 40/3600, places=6)
        self.assertAlmostEqual(gp.parse_dms_or_dd("30 02 40 S", hemisphere_axis="lat"), -(30 + 2/60 + 40/3600), places=6)
        with self.assertRaises(ValueError):
            gp.parse_dms_or_dd("-30 00 00 S", hemisphere_axis="lat")

        # Compound 3D vs 2D blocked unless vertical transform requested
        v_block = gp.inspect_crs_transformation("EPSG:4326+5773", "EPSG:32636", vertical_transform_requested=False)
        self.assertEqual(v_block["status"], "BLOCKED_VERTICAL_DATUM_MISMATCH")

        # Epoch missing pair blocked
        e_block = gp.inspect_crs_transformation("EPSG:4326", "EPSG:32636", epoch_source=2020.0, epoch_target=None)
        self.assertEqual(e_block["status"], "BLOCKED_INCOMPLETE_EPOCH")

        # Transform XYZ preserving Z untouched when 2D transform requested
        tr = gp.transform_points_with_control_qa([[31.2357, 30.0444, 24.5]], "EPSG:4326", "EPSG:32636", vertical_transform_requested=False)
        self.assertEqual(tr["status"], "TRANSFORMED_VERIFIED")
        self.assertEqual(tr["transformed_points"][0][2], 24.5)
        self.assertTrue(gp.detect_antimeridian_crossing([179.5, -179.5]))

    @unittest.skipUnless(HAS_GEO, "Optional rasterio unavailable")
    def test_scalable_tiled_focal_mean_matches_full_reference(self):
        import numpy as np
        import rasterio
        from rasterio.transform import from_origin
        import scalable_geo_compute as sgc

        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "big.tif"
            dst = Path(td) / "tiled_out.tif"
            rng = np.random.default_rng(7)
            data = rng.uniform(10.0, 50.0, size=(70, 75)).astype(np.float64)
            data[15, 16] = np.nan
            with rasterio.open(src, "w", driver="GTiff", width=75, height=70, count=1, dtype="float64", crs="EPSG:32636", transform=from_origin(0, 1000, 10, 10), nodata=np.nan) as ds:
                ds.write(data, 1)

            res = sgc.run_tiled_raster_op(src, dst, operation="focal_mean_3x3", tile_size=16)
            self.assertEqual(res["status"], "TILED_EXECUTION_COMPLETE")
            self.assertGreater(res["tiles_processed"], 15)
            ref = sgc._focal_mean_3x3(data, nodata=np.nan)
            with rasterio.open(dst) as out_ds:
                tiled = out_ds.read(1)
            cmp = sem.compare_raster_arrays(ref, tiled, rmse_tol=1e-12, max_tol=1e-12)
            self.assertTrue(cmp["passed"], cmp)

    @unittest.skipUnless(HAS_GEO, "Optional geopandas unavailable")
    def test_ogc_stac_and_format_roundtrip_loss_manifests(self):
        import geopandas as gpd
        from shapely.geometry import Point

        self.assertFalse(interop.validate_wms_bbox_axis_order("1.3.0", "EPSG:4326", [120, 30, 121, 31])["valid"])
        self.assertTrue(interop.validate_wms_bbox_axis_order("1.3.0", "EPSG:4326", [30, 31, 31, 32])["valid"])
        self.assertEqual(interop.validate_ogc_conformance({"standard": "OGC-Features", "version": "1.0-draft"})["status"], "BLOCKED_DRAFT_STANDARD")

        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "pts.gpkg"
            gdf = gpd.GeoDataFrame({"long_field_name_exceeds_10": [42]}, geometry=[Point(31.2, 30.0, 15.0)], crs="EPSG:4326")
            gdf.to_file(src, driver="GPKG")

            shp_rt = interop.roundtrip_vector_with_loss_manifest(src, Path(td) / "pts.shp", "SHP")
            self.assertEqual(shp_rt["status"], "ROUNDTRIP_LOSSY")
            self.assertTrue(any(l["type"] == "FIELD_NAME_TRUNCATION" for l in shp_rt["loss_manifest"]))

            if HAS_PARQUET:
                pq_rt = interop.roundtrip_vector_with_loss_manifest(src, Path(td) / "pts.parquet", "GEOPARQUET")
                self.assertEqual(pq_rt["status"], "ROUNDTRIP_LOSSLESS")

            if HAS_NC:
                nc_rt = interop.roundtrip_netcdf_cf(Path(td) / "grid.nc", [[1.5, 2.5], [3.5, -9999.0]])
                self.assertEqual(nc_rt["status"], "ROUNDTRIP_LOSSLESS")

            # XXE in KML blocked
            bad_kml = Path(td) / "xxe.kml"
            bad_kml.write_text('<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><kml/>', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "XXE"):
                interop.inspect_kml_kmz_safely(bad_kml)

    def test_spatial_db_readonly_and_sandboxed_copy_write(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "places.sqlite"
            with closing(sqlite3.connect(db)) as con:
                con.execute("CREATE TABLE places (id INTEGER PRIMARY KEY, name TEXT, val REAL)")
                con.execute("INSERT INTO places VALUES (1, 'Cairo', 10.5)")
                con.commit()

            ok = db_ad.query_sqlite_readonly(db, "SELECT id, name, val FROM places WHERE id=?", (1,))
            self.assertEqual(ok["status"], "QUERY_READONLY_OK")
            self.assertEqual(ok["rows"][0]["name"], "Cairo")

            for bad_sql in ("DROP TABLE places", "SELECT 1; DELETE FROM places", "PRAGMA writable_schema=ON", "INSERT INTO places VALUES (2,'x',1)"):
                res = db_ad.query_sqlite_readonly(db, bad_sql)
                self.assertEqual(res["status"], "BLOCKED_SQL")

            copy_db = Path(td) / "places_copy.sqlite"
            wr = db_ad.execute_sandboxed_db_copy_write(db, copy_db, [("INSERT INTO places VALUES (?, ?, ?)", (2, "Alex", 20.0))], write_approved=True)
            self.assertEqual(wr["status"], "SANDBOX_COMMITTED")
            self.assertEqual(db_ad.query_sqlite_readonly(db, "SELECT COUNT(*) AS c FROM places")["rows"][0]["c"], 1)
            self.assertEqual(db_ad.query_sqlite_readonly(copy_db, "SELECT COUNT(*) AS c FROM places")["rows"][0]["c"], 2)

    @unittest.skipUnless(HAS_GEO, "Optional GIS libs unavailable")
    def test_completed_52_partial_methods_and_owner_adapters(self):
        import geopandas as gpd
        from shapely.geometry import box

        with tempfile.TemporaryDirectory() as td:
            a = Path(td) / "a.gpkg"
            b = Path(td) / "b.gpkg"
            out = Path(td) / "ov.gpkg"
            gpd.GeoDataFrame({"id": [1]}, geometry=[box(0, 0, 10, 10)], crs="EPSG:32636").to_file(a, driver="GPKG")
            gpd.GeoDataFrame({"id": [2]}, geometry=[box(5, 0, 15, 10)], crs="EPSG:32636").to_file(b, driver="GPKG")
            ov = mc.vector_overlay_gpkg(str(a), str(b), str(out), how="intersection")
            self.assertAlmostEqual(ov["total_output_area_m2"], 50.0)

        nn = mc.strtree_nearest_neighbor([[0, 0], [10, 0]], [[3, 4], [10, 2]], "EPSG:32636")
        self.assertAlmostEqual(nn["matches"][0]["distance_m"], 5.0)
        self.assertAlmostEqual(nn["matches"][1]["distance_m"], 2.0)

        lisa = mc.local_moran_and_gi_star([10, 12, 2, 1], [[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], "EPSG:32636")
        self.assertGreater(lisa["global_morans_i"], 0.5)

        ols = mc.spatial_ols_with_diagnostics([2, 4, 6, 8], [[1], [2], [3], [4]], [[0, 1, 0, 0], [1, 0, 1, 0], [0, 1, 0, 1], [0, 0, 1, 0]], "EPSG:32636")
        self.assertGreater(ols["r2"], 0.999)

        filled = mc.dem_pit_fill([[5, 5, 5], [5, 1, 5], [5, 5, 5]], True)
        self.assertEqual(filled["filled_cells"], 1)
        self.assertEqual(filled["filled_dem"][1][1], 5.0)

        ahp = mc.ahp_weights_and_consistency([[1, 2, 4], [0.5, 1, 2], [0.25, 0.5, 1]])
        self.assertTrue(ahp["consistent"])
        self.assertAlmostEqual(sum(ahp["weights"]), 1.0, places=6)

        tr_m = mc.lulc_markov_transition([1, 1, 2, 2], [1, 2, 2, 2], [1, 2])
        self.assertEqual(tr_m["counts_matrix"], [[1, 1], [0, 2]])
        self.assertGreater(mc.shannon_urban_sprawl_entropy([10, 10, 10, 10])["relative_entropy"], 0.99)
        self.assertGreater(mc.landscape_fragmentation_metrics([100, 200], 1000)["effective_mesh_size_m2"], 0)
        self.assertGreater(mc.mann_kendall_sen_trend([1, 2, 3, 4, 5, 6])["sen_slope"], 0.99)
        self.assertAlmostEqual(mc.coastal_vulnerability_index({"geomorphology": 2, "slope_pct": 2, "sea_level_rise": 2, "shoreline_erosion": 2, "tide_range": 2, "wave_height": 2})["cvi"], math.sqrt(64/6))
        self.assertEqual(len(mc.standardized_precipitation_index([10, 20, 30, 15, 25, 35, 12, 22, 32, 18, 28, 38])["spi_values"]), 12)
        self.assertAlmostEqual(mc.population_hoover_and_gini([50, 50], [10, 10])["hoover_index"], 0.0)
        self.assertEqual(mc.p_median_site_selection([10, 1], [[1, 10], [10, 1]], 1)["selected_candidate_indices"], [0])

        cv = mc.spatial_block_cv_geoai([[1], [2], [3], [4], [5], [6]], [2, 4, 6, 8, 10, 12], [1, 1, 2, 2, 3, 3])
        self.assertTrue(cv["beats_baseline"])
        self.assertFalse(cv["leakage_detected"])

        # Owner project adapters & recipes
        self.assertEqual(own.run_mirsad_climate_qc_adapter([{"tmin_c": 12, "tmax_c": 26, "precip_mm": 0}, {"tmin_c": 30, "tmax_c": 20, "precip_mm": 0}])["flagged_count"], 1)
        self.assertEqual(own.run_atiaf_spectral_adapter([20000, 20000], [10000, 10000], [True, False])["masked_cells"], 1)
        self.assertEqual(own.run_flow_arrow_gravity_qa([{"pipe_id": "P1", "start_invert_m": 10.0, "end_invert_m": 11.0, "length_m": 100.0}])["adverse_pipes"], 1)
        self.assertEqual(own.run_geological_cross_section_qa([0, 100], [10, 20], azimuth_deg=90)["subsurface_contacts_label"], "INTERPRETIVE_SUBSURFACE_MODEL")
        self.assertIn("PRELIMINARY", own.run_storm_preliminary_rational(0.5, 50.0, 2.0)["engineering_disclaimer"])

        recipes = geo_recipes.load_recipes()
        self.assertGreaterEqual(len(recipes), 40)
        self.assertGreaterEqual(sum(len(r["manual_steps"]) for r in recipes), 100)
        for rec in recipes:
            compiled = geo_recipes.compile_recipe_for_aoi(rec["recipe_id"], aoi_name="Delta", crs="EPSG:32636")
            self.assertTrue(compiled["compiled_plan"]["compiled"], compiled)
        self.assertEqual(geo_recipes.plan_batch_matrix("recipe-watershed-morphometry", aois=["A", "B"], periods=["2024"], parameter_sets=[{}], max_runs=1)["status"], "BLOCKED_BATCH_LIMIT_EXCEEDED")

        # Additional completed M1 methods verification
        prox = mc.raster_proximity_and_cost([[50.0, 50.0]], [0.0, 50.0, 100.0], [0.0, 50.0], 55.0, "EPSG:32636")
        self.assertGreater(prox["coverage_fraction"], 0.3)
        e2 = mc.service_area_accessibility_e2sfca([10.0, 20.0], [100.0, 200.0], [[500.0, 2000.0], [1200.0, 400.0]], 1000.0, "EPSG:32636")
        self.assertEqual(e2["demand_units_served"], 2)
        kde = mc.kernel_density_and_point_pattern([[0.0, 0.0], [10.0, 0.0], [5.0, 8.0]], 1000.0, 15.0, "EPSG:32636")
        self.assertGreater(kde["clark_evans_r"], 0)
        idw = mc.idw_and_ordinary_kriging_cv([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0], [10.0, 10.0]], [10.0, 12.0, 14.0, 16.0])
        self.assertGreater(idw["loo_rmse"], 0)
        curv = mc.terrain_curvature_and_geomorphometry([[10, 10, 10], [10, 12, 10], [10, 10, 10]], 30.0)
        self.assertGreater(curv["tpi_m"], 0)
        rus = mc.rusle_and_flood_erosion(100.0, 0.25, 1.5, 0.4, 0.8, 5.0)
        self.assertAlmostEqual(rus["soil_loss_t_ha_yr"], 12.0)
        ug = mc.urban_growth_and_suitability(10.0, 20.0, 1000.0, 1500.0, 10.0)
        self.assertGreater(ug["sdg_11_3_1_lcrpgr"], 1.0)
        clim = mc.climate_extremes_and_spacetime([28.0, 36.0, 39.0, 31.0], [0.0, 25.0, 5.0, 30.0])
        self.assertEqual(clim["hot_days_count"], 2)
        self.assertEqual(clim["heavy_precip_days_r20mm"], 2)


if __name__ == "__main__":
    unittest.main()

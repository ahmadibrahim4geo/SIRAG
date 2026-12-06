import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { safeEquation } from "../../scripts/equations.mjs";
import { detectMethodologicalTraps } from "../../scripts/academic_rigor.mjs";

test("Phase 07 §5.1: physical_geoscience_branches.json covers 12 branches with executable equations & rigor traps", () => {
  const doc = JSON.parse(
    readFileSync(new URL("../../knowledge/branches/physical_geoscience_branches.json", import.meta.url), "utf8")
  );
  assert.equal(doc.branch_count, 12);
  assert.equal(doc.branches.length, 12);

  const fixtures = {
    "aridity-index-unesco": { precipitation_mm: 100, pet_mm: 1000 },
    "shannon-landscape-diversity": { class_areas: [40, 60] },
    "slope-degrees": { rise_m: 100, run_m: 100 },
    "population-density": { population: 5000, area_km2: 10 },
    "temperature-range": { max_c: 38, min_c: 24 },
    "temperature-celsius-kelvin": { celsius: 25 },
    "hypsometric-integral": { mean_elev_m: 450, min_elev_m: 100, max_elev_m: 800 },
    "drainage-density": { stream_length_km: 48, basin_area_km2: 16 },
    "relief-ratio": { max_elev_m: 800, min_elev_m: 100, basin_length_km: 10 },
    "circularity-ratio": { basin_area_km2: Math.PI, perimeter_km: 2 * Math.PI },
    "soil-texture-usda-balance": { sand_pct: 40, silt_pct: 35, clay_pct: 25 },
    "slope-percent": { rise_m: 5, run_m: 100 },
    "area-percent": { part_km2: 25, total_km2: 100 },
    "shoreline-epr-rate": { distance_m: -12, years_elapsed: 10, rmse_m: 5 },
    "coastal-vulnerability-index": { a: 2, b: 3, c: 3, d: 2, e: 4, f: 2 },
    "rock-quality-designation-rqd": { sum_pieces_gt10cm_m: 1.5, total_core_run_m: 2.0 },
    "bouguer-slab-correction": { density_g_cm3: 2.67, elevation_m: 100 },
    "ndvi-vegetation-index": { nir: 0.55, red: 0.15 },
    "ndwi-water-index": { green: 0.30, nir: 0.05 },
    "ndsi-snow-index": { green: 0.8, swir: 0.2 },
    "mcda-weighted-linear-combination": { weights: [0.4, 0.35, 0.25], normalized_scores: [0.8, 0.6, 0.9] },
    "location-quotient": { regional_sector: 40, regional_total: 200, national_sector: 100, national_total: 1000 }
  };

  for (const branch of doc.branches) {
    for (const eq of branch.methods_and_equations) {
      const vars = fixtures[eq.equation_id];
      assert.ok(vars, `Missing test fixture for ${eq.equation_id}`);
      const res = safeEquation(eq.equation_id, vars);
      assert.ok(Number.isFinite(res.value));
    }
  }

  // Exact numerical & warning assertions
  const hi = safeEquation("hypsometric-integral", { mean_elev_m: 450, min_elev_m: 100, max_elev_m: 800 });
  assert.ok(Math.abs(hi.value - 0.5) < 1e-9);
  const ndvi = safeEquation("ndvi-vegetation-index", { nir: 0.55, red: 0.15 });
  assert.ok(Math.abs(ndvi.value - 0.571428571) < 1e-6);
  assert.match(ndvi.warning, /Single spectral index/i);
  assert.throws(() => safeEquation("soil-texture-usda-balance", { sand_pct: 50, silt_pct: 50, clay_pct: 20 }), /sum near 100%/i);
  assert.throws(() => safeEquation("mcda-weighted-linear-combination", { weights: [0.5, 0.2], normalized_scores: [0.8, 0.5] }), /sum near 1.0/i);

  const traps = detectMethodologicalTraps("NDVI alone proves yield and we blindly transfer humid weights to hyper-arid wadi");
  assert.ok(traps.some(t => t.code === "BR27_SINGLE_SPECTRAL_INDEX"));
  assert.ok(traps.some(t => t.code === "BR17_BLIND_REGIONAL_TRANSFER"));
});

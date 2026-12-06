import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { safeEquation } from "../../scripts/equations.mjs";

test("Phase 06 §5.1: human_geography_branches.json covers 17 branches with executable equations", () => {
  const doc = JSON.parse(
    readFileSync(new URL("../../knowledge/branches/human_geography_branches.json", import.meta.url), "utf8")
  );
  assert.equal(doc.branch_count, 17);
  assert.equal(doc.branches.length, 17);

  const sampleVars = {
    "smr-standardized-mortality": { observed_cases: 45, expected_cases: 30 },
    "enhanced-two-step-floating-catchment": { zone_supplies: [20, 10], zone_weighted_demands: [400, 500], zone_weights: [1.0, 0.5] },
    "service-per-thousand": { services: 12, population: 4000 },
    "crime-rate-per-100k": { reported_incidents: 50, at_risk_population: 25000, population_type: "resident" },
    "spatial-gini": { values: [10, 20, 30, 40] },
    "population-density": { population: 5000, area_km2: 10 },
    "population-annual-growth": { first_population: 1000, last_population: 1210, years: 2 },
    "dependency-ratio": { young: 30, old: 10, working_age: 80 },
    "sex-ratio": { males: 5150, females: 5000 },
    "natural-increase-rate": { births: 300, deaths: 100, midyear_population: 10000 },
    "dissimilarity-index": { group_a_counts: [80, 20], group_b_counts: [20, 80] },
    "location-quotient": { regional_sector: 40, regional_total: 200, national_sector: 100, national_total: 1000 },
    "herfindahl-hirschman-index": { shares: [0.5, 0.3, 0.2] },
    "gdp-per-capita": { gdp: 100000, population: 100 },
    "huff-retail-probability": { attractions: [400, 100], distances: [2, 2], beta: 2, target_index: 0 },
    "reilly-breaking-point": { distance_km: 60, pop_a: 400000, pop_b: 100000 },
    "transport-detour-index": { network_distance_m: 1300, euclidean_distance_m: 1000 },
    "network-gamma-connectivity": { vertices: 5, edges: 6 },
    "clark-evans-nearest-neighbor": { mean_nn_distance_m: 50, point_count: 100, study_area_m2: 1000000 },
    "shannon-landscape-diversity": { class_areas: [50, 50] },
    "temperature-range": { max_c: 38, min_c: 24 },
    "crop-water-productivity": { yield_kg: 6000, water_m3: 4000, denominator_type: "ETa" },
    "vegetation-condition-index": { ndvi: 0.6, ndvi_min: 0.2, ndvi_max: 0.8 },
    "area-percent": { part_km2: 25, total_km2: 100 },
    "polsby-popper-compactness": { area_m2: Math.PI, perimeter_m: 2 * Math.PI },
    "efficiency-gap-electoral": { wasted_votes_a: 300, wasted_votes_b: 200, total_votes: 2000 },
    "tourism-carrying-capacity": { area_m2: 5000, area_per_visitor_m2: 10, rotation_factor: 2 },
    "slope-percent": { rise_m: 5, run_m: 100 },
    "space-time-prism-ppa": { max_speed_kmh: 40, time_budget_hr: 1.5, anchor_distance_km: 24 }
  };

  for (const branch of doc.branches) {
    for (const eq of branch.methods_and_equations) {
      const vars = sampleVars[eq.equation_id];
      assert.ok(vars, `Missing test fixture for equation ${eq.equation_id}`);
      const res = safeEquation(eq.equation_id, vars);
      assert.ok(Number.isFinite(res.value));
    }
  }

  // Exact numerical & guard checks on new equations
  const reilly = safeEquation("reilly-breaking-point", { distance_km: 60, pop_a: 400000, pop_b: 100000 });
  assert.ok(Math.abs(reilly.value - 20.0) < 1e-9);

  const e2 = safeEquation("enhanced-two-step-floating-catchment", {
    zone_supplies: [20, 10],
    zone_weighted_demands: [400, 500],
    zone_weights: [1.0, 0.5]
  });
  assert.ok(Math.abs(e2.value - 0.06) < 1e-9);

  const crime = safeEquation("crime-rate-per-100k", { reported_incidents: 50, at_risk_population: 25000, population_type: "resident" });
  assert.equal(crime.value, 200);
  assert.match(crime.warning, /dark-figure/i);

  assert.throws(() => safeEquation("space-time-prism-ppa", { max_speed_kmh: 10, time_budget_hr: 1, anchor_distance_km: 15 }), /Infeasible/i);
  assert.throws(() => safeEquation("efficiency-gap-electoral", { wasted_votes_a: 600, wasted_votes_b: 500, total_votes: 1000 }), /cannot exceed total_votes/i);
});

import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { safeEquation } from "../scripts/equations.mjs";

const ROOT = process.cwd();

test("All 42 domain equations (+3 basic = 45) match known-answer fixtures and enforce domain guards", () => {
  const domainEqs = JSON.parse(readFileSync(path.join(ROOT, "knowledge/equations/domain-equations.json"), "utf8"));
  const basicEqs = JSON.parse(readFileSync(path.join(ROOT, "knowledge/equations/basic.json"), "utf8"));
  assert.equal(domainEqs.length, 42);
  assert.equal(domainEqs.length + basicEqs.length, 45);

  for (const eq of domainEqs) {
    const res = safeEquation(eq.equation_id, eq.example_input);
    assert.equal(res.status, "NUMERIC_RESULT_ONLY");
    assert.ok(
      Math.abs(res.value - eq.expected_result) < 1e-6,
      `${eq.equation_id}: expected ${eq.expected_result}, got ${res.value}`
    );
  }

  // H-A02 Small-number instability warning for SMR O < 20
  const smrLow = safeEquation("smr-standardized-mortality", { observed_cases: 2, expected_cases: 1.5 });
  assert.ok(smrLow.warning && smrLow.warning.includes("H-A02"));

  // H-A08 Contradiction: regional sector > national sector rejected
  assert.throws(() =>
    safeEquation("location-quotient", { regional_sector: 120, regional_total: 200, national_sector: 100, national_total: 1000 })
  );

  // H-A11 Crop Water Productivity requires explicit ETa vs irrigation_applied
  assert.throws(() => safeEquation("crop-water-productivity", { yield_kg: 5000, water_m3: 2500 }));
  assert.equal(safeEquation("crop-water-productivity", { yield_kg: 5000, water_m3: 2500, denominator_type: "irrigation_applied" }).value, 2);

  // H-A13 Shoreline EPR warning when |distance_m| <= rmse_m
  const eprWarn = safeEquation("shoreline-epr-rate", { distance_m: -4, years_elapsed: 5, rmse_m: 6 });
  assert.ok(eprWarn.warning && eprWarn.warning.includes("H-A13"));

  // Single-class Shannon H' returns 0 cleanly without ln(0)
  const hSingle = safeEquation("shannon-landscape-diversity", { class_areas: [100] });
  assert.equal(hSingle.value, 0);

  // Detour Index DI < 1 rejected; Gamma v < 3 rejected; PP > 1 rejected
  assert.throws(() => safeEquation("transport-detour-index", { network_distance_m: 800, euclidean_distance_m: 1000 }));
  assert.throws(() => safeEquation("network-gamma-connectivity", { edges: 1, vertices: 2 }));
  assert.throws(() => safeEquation("polsby-popper-compactness", { area_m2: 100, perimeter_m: 10 }));
});

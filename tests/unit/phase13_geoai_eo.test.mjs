import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { safeEquation } from "../../scripts/equations.mjs";

test("Phase 13 §8.2-8.3: GFM registry, EO cloud specs & AlphaEarth dequantization math", () => {
  const gfm = JSON.parse(readFileSync(new URL("../../knowledge/geoai/foundation_models_registry.json", import.meta.url), "utf8"));
  assert.equal(gfm.models.length, 8);
  assert.equal(gfm.alphaearth_spec.nodata_int8_sentinel, -128);

  const eo = JSON.parse(readFileSync(new URL("../../knowledge/geoai/eo_cloud_formats.json", import.meta.url), "utf8"));
  assert.deepEqual(Object.keys(eo.formats), ["STAC", "COG", "Zarr", "GeoParquet"]);

  const identical = safeEquation("alphaearth-angular-distance", { vector_u: [80, -40, 20, 0], vector_v: [80, -40, 20, 0] });
  assert.ok(Math.abs(identical.value) < 1e-9);
  assert.throws(() => safeEquation("alphaearth-angular-distance", { vector_u: [-128, 20], vector_v: [10, 20] }), /-128/);
});

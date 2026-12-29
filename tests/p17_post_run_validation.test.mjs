import test from "node:test";
import assert from "node:assert/strict";

import {
  auditSpatialDataSmells,
  buildDataCitationCardAndRunReceipt,
  evaluatePostRunSpatialValidation,
} from "../core/geospatial/geospatial-governance-v10.mjs";
import { callMcpTool } from "../scripts/sirag_mcp.mjs";

const BASE_BEFORE = {
  layer_name: "wells_utm36n",
  feature_count: 100,
  crs: "EPSG:32636",
  units: "meters",
  bbox: [300000, 3300000, 350000, 3350000],
  null_rates: { well_id: 0.0, water_level_m: 0.02 },
  duplicate_id_count: 0,
  empty_geometry_count: 0,
  invalid_geometry_count: 0,
  self_intersection_count: 0,
  fields: { well_id: "String", water_level_m: "Double", aquifer: "String" },
  domains: ["AQ_DOMAIN"],
};

const BASE_CARD = {
  run_id: "RUN-P17-01",
  method_id: "clip",
  engine: "arcgis_pro",
  engine_version: "3.7.0",
  input_hashes: ["a".repeat(64)],
  artifact_readback_verified: true,
  expected_crs: "EPSG:32636",
  observed_crs: "EPSG:32636",
  output_artifacts: [{ path: "working.gdb/wells_clipped", sha256: "b".repeat(64) }],
};

test("P17.04: Pre-run data smells audit enforces dry_run=true default and ranks CRS/NULL/geometry/ID risks", () => {
  const smelly = auditSpatialDataSmells(
    {
      layer_name: "raw_wells",
      feature_count: 100,
      crs: "EPSG:4326",
      units: "",
      null_rates: { well_id: 0.05, tds_mg_l: 0.55 },
      key_fields: ["well_id"],
      invalid_geometry_count: 3,
      duplicate_id_count: 4,
      fields: { well_id: "String", Field1: "Double" },
    },
    { operation: "buffer", operation_requires_meters: true }
  );
  assert.equal(smelly.status, "BLOCKED");
  assert.equal(smelly.analysis_readiness, "NOT_READY");
  assert.equal(smelly.dry_run, true);
  assert.equal(smelly.write_authorized, false);
  assert.match(smelly.preflight_receipt.receipt_id, /^PFR-[A-F0-9]{10}$/);
  assert.equal(smelly.risks[0].severity, "CRITICAL");
  assert.ok(smelly.risks.some(r => r.code === "SMELL_GEOGRAPHIC_CRS_FOR_METRIC_OP"));
  assert.ok(smelly.risks.some(r => r.code === "SMELL_CORRUPT_GEOMETRIES"));
  assert.ok(smelly.risks.some(r => r.code === "SMELL_DUPLICATE_KEY_IDS"));
});

test("P17.04: Post-run validation detects zero output, >30% NULL spike, CRS drift, excessive slivers, and blocks DC-xxx VERIFIED_REPRODUCIBLE_RUN", () => {
  // 1. Zero output -> FAIL
  const zeroOut = evaluatePostRunSpatialValidation(
    BASE_BEFORE,
    { ...BASE_BEFORE, feature_count: 0 },
    { operation: "clip" }
  );
  assert.equal(zeroOut.verdict, "FAIL");
  assert.ok(zeroOut.confidence_score <= 49);
  assert.ok(zeroOut.anomalies.some(a => a.code === "POST_RUN_ZERO_OUTPUT"));

  // 2. NULL spike > 30% -> FAIL
  const nullSpike = evaluatePostRunSpatialValidation(
    BASE_BEFORE,
    { ...BASE_BEFORE, null_rates: { well_id: 0.0, water_level_m: 0.45 } },
    { operation: "spatial_join" }
  );
  assert.equal(nullSpike.verdict, "FAIL");
  assert.ok(nullSpike.anomalies.some(a => a.code === "POST_RUN_NULL_SPIKE_CRITICAL"));

  // 3. CRS drift -> FAIL
  const crsDrift = evaluatePostRunSpatialValidation(
    BASE_BEFORE,
    { ...BASE_BEFORE, crs: "EPSG:4326" },
    { operation: "clip", expected_crs: "EPSG:32636" }
  );
  assert.equal(crsDrift.verdict, "FAIL");
  assert.ok(crsDrift.anomalies.some(a => a.code === "POST_RUN_CRS_DRIFT"));

  // 4. Excessive sliver polygons -> FAIL
  const sliversFail = evaluatePostRunSpatialValidation(
    BASE_BEFORE,
    { ...BASE_BEFORE, feature_count: 110, sliver_count: 25 },
    { operation: "intersect" }
  );
  assert.equal(sliversFail.verdict, "FAIL");
  assert.ok(sliversFail.anomalies.some(a => a.code === "POST_RUN_EXCESSIVE_SLIVERS"));

  // 5. DC-xxx citation card MUST fail VERIFIED_REPRODUCIBLE_RUN when post-run verdict is FAIL
  const deniedCard = buildDataCitationCardAndRunReceipt({
    ...BASE_CARD,
    post_run_validation: zeroOut,
  });
  assert.equal(deniedCard.status, "FAIL");
  assert.ok(deniedCard.failures.some(f => f.includes("P17_POST_RUN_VALIDATION_FAILED")));

  // 6. WARN appends warnings automatically into DC-xxx limitations while allowing receipt
  const warnSlivers = evaluatePostRunSpatialValidation(
    BASE_BEFORE,
    { ...BASE_BEFORE, feature_count: 95, sliver_count: 8, domains: [] },
    { operation: "clip" }
  );
  assert.equal(warnSlivers.verdict, "WARN");
  assert.ok(warnSlivers.confidence_score >= 50 && warnSlivers.confidence_score <= 89);

  const warnCard = buildDataCitationCardAndRunReceipt({
    ...BASE_CARD,
    post_run_validation: warnSlivers,
  });
  assert.equal(warnCard.status, "VERIFIED_REPRODUCIBLE_RUN");
  assert.ok(warnCard.limitations.some(l => l.includes("POST_RUN_SLIVERS_DETECTED")));
  assert.ok(warnCard.limitations.some(l => l.includes("POST_RUN_LOST_DOMAINS")));
});

test("P17.04: Live MCP tool sirag_geo_post_run_validate runs identically on Node and Python engines with DC-xxx linkage", async () => {
  const cleanAfter = { ...BASE_BEFORE, feature_count: 85 };

  const nodeRes = await callMcpTool("sirag_geo_post_run_validate", {
    mode: "post_run",
    engine: "node",
    before_summary: BASE_BEFORE,
    after_summary: cleanAfter,
    operation_spec: { operation: "clip", required_fields: ["well_id", "water_level_m"] },
    citation_card_spec: BASE_CARD,
  });
  assert.equal(nodeRes.verdict, "PASS");
  assert.equal(nodeRes.confidence_score, 100);
  assert.equal(nodeRes.citation_card.status, "VERIFIED_REPRODUCIBLE_RUN");

  const pyRes = await callMcpTool("sirag_geo_post_run_validate", {
    mode: "post_run",
    engine: "python",
    before_summary: BASE_BEFORE,
    after_summary: { ...BASE_BEFORE, feature_count: 0 },
    operation_spec: { operation: "clip" },
    citation_card_spec: BASE_CARD,
  });
  assert.equal(pyRes.verdict, "FAIL");
  assert.equal(pyRes.citation_card.status, "FAIL");
  assert.ok(pyRes.citation_card.failures.some(f => f.includes("P17_POST_RUN_VALIDATION_FAILED")));
});

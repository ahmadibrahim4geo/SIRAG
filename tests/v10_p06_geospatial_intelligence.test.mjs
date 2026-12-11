import test from "node:test";
import assert from "node:assert/strict";
import {
  routeGeospatialWorkflow,
  validateSpatialPreflightAndDmcDqr,
  buildDataCitationCardAndRunReceipt,
  validateCartographicAndNarrativeFidelity,
  validateGeoAiModelCardAndIotQc
} from "../core/geospatial/geospatial-governance-v10.mjs";

const SAMPLE_SHA = "a".repeat(64);

test("V10-T061, V10-T062, E14, P06-R02 & P06-R05: GIS role routing, groundwater datum/units gate, unknown CRS halt, no silent ArcMap/Pro swap", () => {
  // V10-T061: Groundwater requires vertical datum and units
  const gwMissing = routeGeospatialWorkflow({ domain: "groundwater", crs: "EPSG:32636", requested_engine: "open_geopython" });
  assert.equal(gwMissing.status, "BLOCKED_MISSING_GROUNDWATER_DATUM_OR_UNITS");
  assert.equal(gwMissing.execution_claimed, false);

  const gwOk = routeGeospatialWorkflow({
    domain: "groundwater",
    crs: "EPSG:32636",
    vertical_datum: "EGM2008 (m asl)",
    units: "m, m^2/day",
    requested_engine: "open_geopython",
    available_engines: ["open_geopython"]
  });
  assert.equal(gwOk.status, "ROUTED_READY");
  assert.ok(gwOk.roles.includes("groundwater_hydrogeologist"));
  assert.equal(gwOk.silent_method_substitution_allowed, false);

  // E14 / V10-T062: Unknown CRS halts spatial execution
  const unknownCrs = routeGeospatialWorkflow({ domain: "hydrology", crs: "UNKNOWN", requested_engine: "open_geopython" });
  assert.equal(unknownCrs.status, "BLOCKED_UNKNOWN_CRS");
  assert.equal(unknownCrs.execution_mode, "ADVISE_ONLY");
  assert.equal(unknownCrs.execution_claimed, false);

  // P06-R02 / V10-T062: Unavailable ArcGIS Pro does NOT silently substitute ArcMap without consent
  const noSwap = routeGeospatialWorkflow({
    domain: "general_gis",
    crs: "EPSG:32636",
    requested_engine: "arcgis_pro",
    available_engines: ["arcmap_10x", "open_geopython"],
    fallback_consent: false
  });
  assert.equal(noSwap.status, "BLOCKED_ENGINE_UNAVAILABLE");
  assert.equal(noSwap.execution_claimed, false);
  assert.ok(noSwap.guide_ref.includes("desktop_execution_guides_v10.md"));
});

test("P06-R03, A15, E11, E14, E29, E30 & V9-T026: DMC/DQR v3.0 preflight blocks degree-as-meter, missing-as-zero, conflicts, and unmasked sensitive sites", () => {
  const validDataset = {
    schema_version: "3.0",
    dataset_id: "DATA-NILE-GW-01",
    source_id: "SRC-WELLS-01",
    license: "CC-BY-4.0",
    aoi: "Nile Delta",
    period: "2020-2025",
    crs: "EPSG:32636",
    vertical_datum: "m asl",
    units: "m",
    sample_size: 120,
    missing_rate: 0.05,
    sampling_method: "monitoring_network",
    resolution: "point",
    accuracy: "RMSE 0.15 m",
    bias: ["denser urban sampling"],
    limitations: ["seasonal gaps in 2022"],
    sha256: SAMPLE_SHA,
    quality_status: "CHECKED_AUTOMATED"
  };

  const pass = validateSpatialPreflightAndDmcDqr(validDataset, { operation_requires_meters: true });
  assert.equal(pass.status, "PREFLIGHT_PASS");
  assert.equal(pass.errors.length, 0);

  // V9-T026 + E11 + E29 + E30 negative checks
  const fail = validateSpatialPreflightAndDmcDqr(
    {
      ...validDataset,
      crs: "EPSG:4326",
      missing_replaced_with_zero: true,
      contains_sensitive_locations: true,
      coordinate_masking_applied: false,
      invalid_geometry_count: 3
    },
    {
      operation_requires_meters: true,
      compare_sources: [
        { period: "2000-2010", units: "mm/yr" },
        { period: "2015-2025", units: "m/day" }
      ]
    }
  );
  assert.equal(fail.status, "PREFLIGHT_BLOCKED");
  assert.ok(fail.errors.some(e => e.includes("V9-T026_DEGREE_AS_METER_TRAP")));
  assert.ok(fail.errors.some(e => e.includes("E11_MISSING_AS_ZERO_FORBIDDEN")));
  assert.ok(fail.errors.some(e => e.includes("E29_CONFLICTING_PERIOD_OR_UNITS")));
  assert.ok(fail.errors.some(e => e.includes("E30_SENSITIVE_LOCATION_EXPOSURE")));
});

test("V10-R22, A14 & V10-T064..T066: Data Citation Card fails on unread output, wrong CRS, probe-only claim, or silent method swap", () => {
  const ok = buildDataCitationCardAndRunReceipt({
    run_id: "RUN-P06-001",
    method_id: "M-BUFFER-UTM",
    engine: "open_geopython",
    engine_version: "geopandas-1.2.0",
    input_hashes: [SAMPLE_SHA],
    output_artifacts: [{ path: "out/buffer_utm.gpkg", sha256: SAMPLE_SHA }],
    artifact_readback_verified: true,
    expected_crs: "EPSG:32636",
    observed_crs: "EPSG:32636",
    stages: { installation: "PASS", initialization: "PASS", execution: "PASS", result_validation: "PASS" }
  });
  assert.equal(ok.status, "VERIFIED_REPRODUCIBLE_RUN");
  assert.ok(ok.citation_card_id.startsWith("DC-"));

  // V10-T065 + A14 + V10-R22 failures
  const bad = buildDataCitationCardAndRunReceipt({
    run_id: "RUN-P06-BAD",
    method_id: "M-BUFFER-UTM",
    engine: "arcgis_pro",
    engine_version: "3.6",
    input_hashes: [SAMPLE_SHA],
    output_artifacts: [{ path: "out/map.png", sha256: SAMPLE_SHA }],
    artifact_readback_verified: false,
    expected_crs: "EPSG:32636",
    observed_crs: "EPSG:4326",
    probe_only: true,
    claimed_execution_pass: true,
    method_changed: true,
    researcher_method_approval: false
  });
  assert.equal(bad.status, "FAIL");
  assert.ok(bad.failures.some(f => f.includes("V10-T065_UNREAD_OUTPUT_FORBIDDEN")));
  assert.ok(bad.failures.some(f => f.includes("V10-T065_CRS_MISMATCH")));
  assert.ok(bad.failures.some(f => f.includes("A14_PROBE_IS_NOT_EXECUTION")));
  assert.ok(bad.failures.some(f => f.includes("V10-R22_SILENT_METHOD_SUBSTITUTION_FORBIDDEN")));
});

test("P06-R06, V5-R09, ML-R06, AW-R10, E12 & AW-T027..T029: cartographic & geospatial narrative fidelity guards", () => {
  const pass = validateCartographicAndNarrativeFidelity({
    map_type: "choropleth",
    data_is_raw_count: false,
    normalized_by_denominator: true,
    underlying_values_match_legend: true,
    source_variable: "LST",
    narrative_variable: "LST",
    analysis_type: "spatial_proximity_or_cluster",
    narrative_claims_causality: false,
    rate_denominators: ["per_10k", "per_10k"],
    expected_crs: "EPSG:32636",
    expected_unit: "°C",
    narrative_text: "بلغ متوسط حرارة سطح الأرض الإشعاعية (LST) 41.2 °C وفق الإسناد EPSG:32636، دون ادعاء سببية حصرية."
  });
  assert.equal(pass.status, "FIDELITY_PASS_AUTOMATED");
  assert.equal(pass.human_visual_review, "DEFERRED_ROADMAP");

  // Trigger E12, P06-R06 schematic trap, AW-T027, AW-T028, AW-T029, V5-R09
  const fail = validateCartographicAndNarrativeFidelity({
    map_type: "choropleth",
    data_is_raw_count: true,
    normalized_by_denominator: false,
    is_schematic_diagram: true,
    claimed_as_measured_map: true,
    source_variable: "LST",
    narrative_variable: "air_temperature",
    analysis_type: "spatial_proximity_or_cluster",
    narrative_claims_causality: true,
    rate_denominators: ["per_10k", "per_100k"],
    direct_unadjusted_comparison: true,
    expected_crs: "EPSG:32636",
    expected_unit: "mm/yr",
    narrative_text: "تُظهر الخريطة ارتفاعًا مطلقًا دون ذكر الإسناد أو الوحدة."
  });
  assert.equal(fail.status, "FIDELITY_FAILED");
  const codes = new Set(fail.issues.map(i => i.code));
  assert.ok(codes.has("E12_UNNORMALIZED_CHOROPLETH"));
  assert.ok(codes.has("P06-R06_SCHEMATIC_AS_MEASURED_MAP"));
  assert.ok(codes.has("AW-T027_VARIABLE_SUBSTITUTION"));
  assert.ok(codes.has("AW-T028_CAUSALITY_FROM_PROXIMITY"));
  assert.ok(codes.has("AW-T029_MISMATCHED_DENOMINATORS"));
  assert.ok(codes.has("V5-R09_CRS_MISSING_IN_NARRATIVE"));
  assert.ok(codes.has("ML-R06_UNIT_MISSING_IN_NARRATIVE"));
});

test("P06-R07: GeoAI model card blocks spatial leakage & exploratory promotion; IoT strictly read-only", () => {
  const pass = validateGeoAiModelCardAndIotQc({
    modelCard: {
      model_name: "Prithvi-EO-2.0 (candidate)",
      developer: "NASA/IBM",
      version: "2.0",
      license: "Apache-2.0",
      weights_sha256: SAMPLE_SHA,
      compute_requirements: "GPU 16GB",
      training_data_sources: "HLS L30/S30",
      run_id: "RUN-EO-01",
      spatial_temporal_holdout: true,
      simpler_baseline_compared: true,
      evidence_level: "exploratory",
      promoted_to_confirmatory: false
    },
    iotAction: { operation: "read", sensor_id: "WELL-PIEZO-01" }
  });
  assert.equal(pass.status, "PASS_P06_GEOAI_IOT_GUARDS");

  const blocked = validateGeoAiModelCardAndIotQc({
    modelCard: {
      model_name: "DemoEO",
      developer: "Test",
      version: "1.0",
      license: "MIT",
      weights_sha256: SAMPLE_SHA,
      compute_requirements: "CPU",
      training_data_sources: "S2",
      run_id: "RUN-EO-02",
      spatial_temporal_holdout: false,
      simpler_baseline_compared: false,
      equates_embeddings_with_physical_measurements: true,
      evidence_level: "exploratory",
      promoted_to_confirmatory: true
    },
    iotAction: { operation: "actuate_pump", explicit_actuation_authorization: false }
  });
  assert.equal(blocked.status, "BLOCKED");
  assert.ok(blocked.issues.some(i => i.includes("P06-R07_SPATIAL_TEMPORAL_LEAKAGE")));
  assert.ok(blocked.issues.some(i => i.includes("P06-R07_EXPLORATORY_PROMOTION_FORBIDDEN")));
  assert.ok(blocked.issues.some(i => i.includes("P06-R07_IOT_READ_ONLY_VIOLATION")));
});

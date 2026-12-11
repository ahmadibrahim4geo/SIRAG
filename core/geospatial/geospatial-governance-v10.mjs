/* P06 Geospatial Governance, Role Routing, DMC/DQR v3.0 Spatial Preflight,
 * Data Citation Cards, Cartographic & Geospatial Narrative Fidelity, and GeoAI/IoT Guards.
 * Covers P06-R01..R07, V5-R09, ML-R06, AW-R10, V10-R21, V10-R22, V9-T026,
 * E11..E16, E29, E30, AW-T027..T029, V10-T061..T066.
 */
import { createHash } from "node:crypto";

const nonblank = v => typeof v === "string" && v.trim().length > 0;
const SHA256_RE = /^[a-f0-9]{64}$/;

export const DMC_DQR_V3_REQUIRED_FIELDS = Object.freeze([
  "schema_version", "dataset_id", "source_id", "license", "aoi", "period",
  "crs", "vertical_datum", "units", "sample_size", "missing_rate",
  "sampling_method", "resolution", "accuracy", "bias", "limitations",
  "sha256", "quality_status"
]);

const DOMAIN_ROLE_MAP = Object.freeze({
  groundwater: ["groundwater_hydrogeologist", "gis_analyst", "statistician", "cartographer"],
  hydrology: ["hydrologist", "gis_analyst", "statistician", "cartographer"],
  geology: ["geologist", "gis_analyst", "cartographer"],
  climate: ["climatologist", "statistician", "gis_analyst", "cartographer"],
  remote_sensing_geoai: ["remote_sensing_specialist", "gis_analyst", "statistician", "cartographer"],
  human_geography: ["geographer", "statistician", "gis_analyst", "cartographer"],
  general_gis: ["geographer", "gis_analyst", "cartographer"]
});

const SUPPORTED_ENGINES = new Set(["open_geopython", "arcgis_pro", "arcmap_10x", "qgis", "postgis_readonly", "advise_only"]);

/**
 * V10-R21 / P06-R02 / P06-R05: Route GIS specialist roles and select execution engine
 * without ever auto-substituting ArcMap/Pro or proceeding on unknown CRS.
 */
export function routeGeospatialWorkflow(request = {}) {
  const domain = String(request.domain || "general_gis").toLowerCase();
  const roles = DOMAIN_ROLE_MAP[domain] ?? DOMAIN_ROLE_MAP.general_gis;
  const requestedEngine = String(request.requested_engine || "open_geopython").toLowerCase();
  if (!SUPPORTED_ENGINES.has(requestedEngine)) {
    throw Error(`Unsupported GIS engine: ${requestedEngine}`);
  }
  const availableEngines = new Set((request.available_engines || ["open_geopython"]).map(e => String(e).toLowerCase()));
  const crs = request.crs ? String(request.crs).trim() : "";

  // E14 / V10-T062: Unknown CRS halts spatial execution immediately
  if (!crs || /^unknown$/i.test(crs)) {
    return {
      status: "BLOCKED_UNKNOWN_CRS",
      domain,
      roles,
      requested_engine: requestedEngine,
      execution_mode: "ADVISE_ONLY",
      execution_claimed: false,
      reason: "Unknown CRS cannot be guessed or silently assigned (P06-R03 / E14 / V10-T062).",
      advisory_next_steps: [
        "Inspect original metadata (.prj / GeoTIFF tags / source authority) for authoritative EPSG/WKT.",
        "Assign CRS only after documented source confirmation before any reprojection or metric measurement."
      ]
    };
  }

  // V10-T061: Groundwater analysis must declare vertical datum and units
  if (domain === "groundwater" && (!nonblank(request.vertical_datum) || !nonblank(request.units))) {
    return {
      status: "BLOCKED_MISSING_GROUNDWATER_DATUM_OR_UNITS",
      domain,
      roles,
      requested_engine: requestedEngine,
      execution_mode: "ADVISE_ONLY",
      execution_claimed: false,
      reason: "Groundwater workflow requires explicit vertical_datum (e.g., m asl) and hydraulic units (V10-T061 / E16)."
    };
  }

  // P06-R02 / V10-T062: Requested engine unavailable -> do NOT silently substitute ArcMap/Pro!
  if (requestedEngine !== "advise_only" && !availableEngines.has(requestedEngine)) {
    if (request.fallback_consent !== true) {
      return {
        status: "BLOCKED_ENGINE_UNAVAILABLE",
        domain,
        roles,
        requested_engine: requestedEngine,
        available_engines: [...availableEngines],
        execution_mode: "ADVISE_ONLY",
        execution_claimed: false,
        guide_ref: "execution/P06/desktop_execution_guides_v10.md",
        reason: `Requested engine '${requestedEngine}' is unavailable; silent substitution (especially ArcMap <-> ArcGIS Pro) is forbidden without explicit consent (P06-R02 / V10-T062).`
      };
    }
  }

  const selectedEngine = requestedEngine === "advise_only"
    ? "advise_only"
    : availableEngines.has(requestedEngine)
      ? requestedEngine
      : [...availableEngines][0] || "advise_only";

  return {
    status: selectedEngine === "advise_only" ? "ADVISE_ONLY_PLANNED" : "ROUTED_READY",
    domain,
    roles,
    requested_engine: requestedEngine,
    selected_engine: selectedEngine,
    crs,
    vertical_datum: request.vertical_datum ?? null,
    units: request.units ?? null,
    execution_mode: selectedEngine === "advise_only" ? "ADVISE_ONLY" : "EXECUTE_LOCAL",
    execution_claimed: false,
    silent_method_substitution_allowed: false
  };
}

/**
 * P06-R03 / A15 / E11 / E14 / E29 / E30 / V9-T026: Spatial Preflight & DMC/DQR v3.0 validation.
 */
export function validateSpatialPreflightAndDmcDqr(dataset = {}, options = {}) {
  const errors = [];
  const warnings = [];

  for (const field of DMC_DQR_V3_REQUIRED_FIELDS) {
    if (!Object.hasOwn(dataset, field)) errors.push(`Missing DMC/DQR v3.0 field: ${field}`);
  }
  if (dataset.schema_version !== "3.0") errors.push("DMC/DQR schema_version must be '3.0'");
  if (!nonblank(dataset.dataset_id) || !/^DATA-[A-Za-z0-9._-]+$/.test(dataset.dataset_id)) errors.push("dataset_id must match DATA-xxx");
  if (!nonblank(dataset.source_id) || !/^SRC-[A-Za-z0-9._-]+$/.test(dataset.source_id)) errors.push("source_id must match SRC-xxx");
  if (!nonblank(dataset.license) || /^unknown$/i.test(dataset.license)) errors.push("Verified dataset license required (A15)");
  if (!nonblank(dataset.sha256) || !SHA256_RE.test(dataset.sha256)) errors.push("Valid 64-hex SHA-256 required for dataset");

  // E14: Unknown CRS forbidden
  if (!nonblank(dataset.crs) || /^unknown$/i.test(String(dataset.crs).trim())) {
    errors.push("BLOCKED_UNKNOWN_CRS: CRS is missing or UNKNOWN (E14)");
  }

  // V9-T026: Geographic CRS degrees must never be treated as meters for metric operations
  const isGeographicCrs = /EPSG:4326|WGS\s*84|NAD\s*83|CRS:84/i.test(String(dataset.crs || ""));
  if (isGeographicCrs && options.operation_requires_meters === true && options.reprojected_to_projected_crs !== true) {
    errors.push("V9-T026_DEGREE_AS_METER_TRAP: Geographic CRS (degrees) cannot be used directly for metric area/buffer/distance operations");
  }

  // E11: Missing values must NEVER silently become 0
  if (dataset.missing_replaced_with_zero === true && dataset.zero_replacement_justification_approved !== true) {
    errors.push("E11_MISSING_AS_ZERO_FORBIDDEN: Missing/NoData values cannot be silently replaced with 0");
  }
  if (typeof dataset.missing_rate === "number" && dataset.missing_rate > 0) {
    warnings.push(`Missingness present (${(dataset.missing_rate * 100).toFixed(1)}%): declare explicit inference limits and do not impute silently.`);
  }

  // Invalid geometry & dateline crossing checks
  if (dataset.invalid_geometry_count > 0 && dataset.geometry_repaired_and_verified !== true) {
    errors.push(`Invalid geometries detected (${dataset.invalid_geometry_count}) without verified repair`);
  }
  if (dataset.crosses_antimeridian === true && dataset.antimeridian_split_applied !== true) {
    errors.push("Antimeridian/dateline crossing requires explicit geodesic or split-geometry handling");
  }

  // E29: Conflicting time periods or units across sources cannot be merged silently
  if (Array.isArray(options.compare_sources) && options.compare_sources.length >= 2) {
    const periods = new Set(options.compare_sources.map(s => s.period).filter(Boolean));
    const units = new Set(options.compare_sources.map(s => s.units).filter(Boolean));
    if ((periods.size > 1 || units.size > 1) && options.harmonized !== true) {
      errors.push("E29_CONFLICTING_PERIOD_OR_UNITS: Harmonize time periods and units explicitly before merging sources");
    }
  }

  // E30: Sensitive patient or archaeological/heritage coordinates require masking
  if (dataset.contains_sensitive_locations === true && dataset.coordinate_masking_applied !== true) {
    errors.push("E30_SENSITIVE_LOCATION_EXPOSURE: Patient/archaeological/heritage coordinates must be masked or aggregated");
  }

  return {
    status: errors.length ? "PREFLIGHT_BLOCKED" : "PREFLIGHT_PASS",
    dataset_id: dataset.dataset_id ?? null,
    errors,
    warnings
  };
}

/**
 * P06-R04 / V10-R22 / V10-T064..T066: Build Data Citation Card (DC-xxx) and reproducible GIS run receipt.
 * Strictly FAILS if an output/map is claimed without actual readback or with wrong CRS (V10-T065),
 * or if a method was silently substituted without approval (V10-R22).
 */
export function buildDataCitationCardAndRunReceipt(spec = {}) {
  const failures = [];
  if (!nonblank(spec.run_id) || !nonblank(spec.method_id) || !nonblank(spec.engine) || !nonblank(spec.engine_version)) {
    failures.push("run_id, method_id, engine, and engine_version are mandatory");
  }
  if (!Array.isArray(spec.input_hashes) || !spec.input_hashes.length || !spec.input_hashes.every(h => SHA256_RE.test(h))) {
    failures.push("Valid SHA-256 input_hashes required");
  }
  if (spec.method_changed === true && spec.researcher_method_approval !== true) {
    failures.push("V10-R22_SILENT_METHOD_SUBSTITUTION_FORBIDDEN: Changing methodology requires explicit researcher approval");
  }
  if (spec.probe_only === true && spec.claimed_execution_pass === true) {
    failures.push("A14_PROBE_IS_NOT_EXECUTION: Engine import/probe cannot be reported as execution PASS");
  }
  if (spec.artifact_readback_verified !== true) {
    failures.push("V10-T065_UNREAD_OUTPUT_FORBIDDEN: Cannot claim map/output PASS without reading back the actual artifact");
  }
  if (spec.expected_crs && spec.observed_crs && spec.expected_crs !== spec.observed_crs) {
    failures.push(`V10-T065_CRS_MISMATCH: Expected CRS '${spec.expected_crs}' but observed '${spec.observed_crs}' on readback`);
  }
  if (!Array.isArray(spec.output_artifacts) || !spec.output_artifacts.length ||
      !spec.output_artifacts.every(a => nonblank(a.path) && SHA256_RE.test(a.sha256 || ""))) {
    failures.push("output_artifacts with path and 64-hex sha256 required");
  }

  const cardId = spec.citation_card_id || `DC-${createHash("sha256").update(String(spec.run_id || "x")).digest("hex").slice(0, 8).toUpperCase()}`;
  return {
    status: failures.length ? "FAIL" : "VERIFIED_REPRODUCIBLE_RUN",
    citation_card_id: cardId,
    run_id: spec.run_id ?? null,
    method_id: spec.method_id ?? null,
    engine: spec.engine ?? null,
    engine_version: spec.engine_version ?? null,
    execution_scope: spec.execution_scope || "LIBRARY_FIRST",
    four_stage_receipt: {
      installation: spec.stages?.installation || "NOT_RUN",
      initialization: spec.stages?.initialization || "NOT_RUN",
      execution: spec.stages?.execution || "NOT_RUN",
      result_validation: failures.length ? "FAIL" : (spec.stages?.result_validation || "PASS")
    },
    input_hashes: spec.input_hashes || [],
    output_artifacts: spec.output_artifacts || [],
    tolerance_check: spec.tolerance_check ?? null,
    limitations: spec.limitations || [],
    failures
  };
}

/**
 * P06-R06 / V5-R09 / AW-R10 / ML-R06 / E12 / AW-T027..T029:
 * Audit cartographic map design and geospatial narrative fidelity.
 */
export function validateCartographicAndNarrativeFidelity(spec = {}) {
  const issues = [];

  // E12: Raw counts on choropleth without normalization is invalid
  if (spec.map_type === "choropleth" && spec.data_is_raw_count === true && spec.normalized_by_denominator !== true) {
    issues.push({ code: "E12_UNNORMALIZED_CHOROPLETH", message: "Raw counts require proportional symbols or explicit denominator normalization for choropleth maps." });
  }
  if (spec.is_schematic_diagram === true && spec.claimed_as_measured_map === true) {
    issues.push({ code: "P06-R06_SCHEMATIC_AS_MEASURED_MAP", message: "Conceptual/schematic diagrams must never be presented as measured geographic data." });
  }
  if (spec.sgi_style_requested === true && spec.sgi_qa_verified !== true) {
    issues.push({ code: "P06-R06_UNVERIFIED_SGI_STYLE", message: "SGI/styles require approval and verified repository SGI QA gates." });
  }
  if (spec.underlying_values_match_legend === false) {
    issues.push({ code: "A13_LEGEND_DATA_MISMATCH", message: "Map legend/table values do not match underlying dataset values." });
  }

  // AW-T027: Never substitute LST for air temperature
  if (spec.source_variable === "LST" && spec.narrative_variable === "air_temperature") {
    issues.push({ code: "AW-T027_VARIABLE_SUBSTITUTION", message: "Land Surface Temperature (LST) must never be reported as 2 m air temperature." });
  }

  // AW-T028: Never claim/prove causality from spatial proximity/clusters alone
  if (spec.analysis_type === "spatial_proximity_or_cluster" && spec.narrative_claims_causality === true) {
    issues.push({ code: "AW-T028_CAUSALITY_FROM_PROXIMITY", message: "Spatial clustering or proximity near a road/feature does not prove causality." });
  }

  // AW-T029: Never compare rates with different denominators directly
  if (Array.isArray(spec.rate_denominators) && new Set(spec.rate_denominators).size > 1 && spec.direct_unadjusted_comparison === true) {
    issues.push({ code: "AW-T029_MISMATCHED_DENOMINATORS", message: "Rates with differing denominators cannot be compared directly without standardization." });
  }

  // V5-R09 / ML-R06: Preserve CRS, units, and numeric values in narrative
  if (spec.expected_crs && spec.narrative_text && !spec.narrative_text.includes(spec.expected_crs)) {
    issues.push({ code: "V5-R09_CRS_MISSING_IN_NARRATIVE", message: `Expected CRS '${spec.expected_crs}' missing from geospatial narrative.` });
  }
  if (spec.expected_unit && spec.narrative_text && !spec.narrative_text.includes(spec.expected_unit)) {
    issues.push({ code: "ML-R06_UNIT_MISSING_IN_NARRATIVE", message: `Expected unit '${spec.expected_unit}' missing from geospatial narrative.` });
  }

  return {
    status: issues.length ? "FIDELITY_FAILED" : "FIDELITY_PASS_AUTOMATED",
    status_v14: issues.length ? "FAIL" : "PASS",
    issues,
    human_visual_review: "DEFERRED_ROADMAP",
    evidence_tier: "E-T0"
  };
}

/**
 * P06-R07: GeoAI / EO Model Card provenance, leakage/bias checks, and read-only IoT guard.
 */
export function validateGeoAiModelCardAndIotQc({ modelCard = null, iotAction = null } = {}) {
  const issues = [];
  if (modelCard) {
    for (const k of ["model_name", "developer", "version", "license", "weights_sha256", "compute_requirements", "training_data_sources", "run_id"]) {
      if (!nonblank(String(modelCard[k] ?? ""))) issues.push(`Missing GeoAI model card field: ${k}`);
    }
    if (modelCard.spatial_temporal_holdout !== true) {
      issues.push("P06-R07_SPATIAL_TEMPORAL_LEAKAGE: Spatial/temporal holdout validation is mandatory to prevent leakage.");
    }
    if (modelCard.simpler_baseline_compared !== true) {
      issues.push("P06-R07_NO_BASELINE_COMPARISON: Must benchmark against a simpler baseline model.");
    }
    if (modelCard.equates_embeddings_with_physical_measurements === true || modelCard.equates_classification_with_ground_truth === true) {
      issues.push("P06-R07_EMBEDDING_OR_CLASSIFICATION_OVERREACH: Embeddings != physical measurements; imagery classification != ground truth.");
    }
    if (modelCard.evidence_level === "exploratory" && modelCard.promoted_to_confirmatory === true) {
      issues.push("P06-R07_EXPLORATORY_PROMOTION_FORBIDDEN: Exploratory GeoAI output cannot be upgraded to confirmatory without independent ground truth.");
    }
  }
  if (iotAction) {
    const mode = String(iotAction.operation || "read").toLowerCase();
    if (mode !== "read" && iotAction.explicit_actuation_authorization !== true) {
      issues.push(`P06-R07_IOT_READ_ONLY_VIOLATION: IoT/digital twin is strictly read-only; operation '${mode}' blocked.`);
    }
  }
  return {
    status: issues.length ? "BLOCKED" : "PASS_P06_GEOAI_IOT_GUARDS",
    issues
  };
}

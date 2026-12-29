/* P06 Geospatial Governance, Role Routing, DMC/DQR v3.0 Spatial Preflight,
 * Data Citation Cards, Cartographic & Geospatial Narrative Fidelity, and GeoAI/IoT Guards.
 * Covers P06-R01..R07, V5-R09, ML-R06, AW-R10, V10-R21, V10-R22, V9-T026,
 * E11..E16, E29, E30, AW-T027..T029, V10-T061..T066.
 */
import { createHash } from "node:crypto";

const nonblank = v => typeof v === "string" && v.trim().length > 0;
const SHA256_RE = /^[a-f0-9]{64}$/;
const GEOGRAPHIC_CRS_RE = /EPSG:4326|EPSG:4269|WGS\s*84|NAD\s*83|CRS:84|geographic/i;
const GENERIC_FIELD_RE = /^(?:Field\d+|F\d+|OBJECTID_\d+|FID_\d+|Unnamed:\s*\d+)$/i;
const RISK_SEVERITY_ORDER = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3 };

function sha256Canonical(val) {
  const canon = v => {
    if (v === null || typeof v !== "object") return v;
    if (Array.isArray(v)) return v.map(canon);
    const out = {};
    for (const k of Object.keys(v).sort()) out[k] = canon(v[k]);
    return out;
  };
  return createHash("sha256").update(JSON.stringify(canon(val)), "utf8").digest("hex");
}

function bboxesOverlap(b1, b2) {
  if (!Array.isArray(b1) || !Array.isArray(b2) || b1.length !== 4 || b2.length !== 4) return null;
  const a = b1.map(Number);
  const b = b2.map(Number);
  if (a.some(Number.isNaN) || b.some(Number.isNaN)) return null;
  return !(b[2] < a[0] || b[0] > a[2] || b[3] < a[1] || b[1] > a[3]);
}

function bboxArea(b) {
  if (!Array.isArray(b) || b.length !== 4) return null;
  const nums = b.map(Number);
  if (nums.some(Number.isNaN)) return null;
  return Math.max(0, nums[2] - nums[0]) * Math.max(0, nums[3] - nums[1]);
}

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

const SUPPORTED_ENGINES = new Set([
  "open_geopython",
  "arcgis_pro",
  "arcgis_pro_live_mcp",
  "arcgis_pro_pyt_mcp",
  "esri_official_mcp",
  "arcmap_10x",
  "qgis",
  "postgis_readonly",
  "advise_only"
]);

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
 * P17.03 Explicit ArcGIS Pro Routing Ladder (honors P06-R02 / V10-T062 — zero silent substitution):
 *   1. Live Pro MCP (when ArcGIS Pro is open, localhost MCP is connected, and SchemaPinRegistry verified)
 *   2. Headless Subprocess (arcgis_pro_adapter.py when ArcGIS Pro Python 3 is available)
 *   3. ADVISE_ONLY (never silently substitutes ArcMap 10.x or QGIS without explicit fallback_consent=true)
 */
export function routeArcgisProExecutionTier(spec = {}) {
  const crs = spec.crs ? String(spec.crs).trim() : "";
  if (!crs || /^unknown$/i.test(crs)) {
    return {
      status: "BLOCKED_UNKNOWN_CRS",
      selected_tier: "ADVISE_ONLY",
      execution_mode: "ADVISE_ONLY",
      silent_substitution: false,
      reason: "Unknown CRS cannot be guessed or silently assigned (P06-R03 / E14)."
    };
  }
  if (spec.live_mcp_connected === true && spec.schema_pin_verified === true) {
    return {
      status: "ROUTED_LIVE_PRO_MCP",
      selected_tier: "LIVE_PRO_MCP",
      provider_id: spec.live_mcp_provider || "external_arcgis_pro_live_mcp",
      execution_mode: "EXECUTE_LOCAL",
      silent_substitution: false
    };
  }
  if (spec.pro_headless_available === true) {
    return {
      status: "ROUTED_HEADLESS_SUBPROCESS",
      selected_tier: "HEADLESS_SUBPROCESS",
      provider_id: "sirag_desktop_isolated",
      execution_mode: "EXECUTE_LOCAL",
      silent_substitution: false
    };
  }
  const alts = Array.isArray(spec.alternate_engines_available)
    ? spec.alternate_engines_available.map(e => String(e).toLowerCase())
    : [];
  if (spec.fallback_consent === true && alts.length > 0) {
    return {
      status: "ROUTED_EXPLICIT_FALLBACK",
      selected_tier: "EXPLICIT_FALLBACK",
      selected_engine: alts[0],
      execution_mode: "EXECUTE_LOCAL",
      silent_substitution: false
    };
  }
  return {
    status: "BLOCKED_ARCGIS_PRO_UNAVAILABLE",
    selected_tier: "ADVISE_ONLY",
    execution_mode: "ADVISE_ONLY",
    silent_substitution: false,
    available_alternatives: alts,
    reason: "Neither Live Pro MCP (connected + schema-pinned) nor headless ArcGIS Pro is available; silent fallback to ArcMap/QGIS is forbidden without fallback_consent=true (P06-R02 / V10-T062)."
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

  // P17.04 Mandatory Post-Run Validation linkage before granting VERIFIED_REPRODUCIBLE_RUN
  let postRunResult = null;
  if (spec.post_run_validation) {
    if (spec.post_run_validation.verdict) {
      postRunResult = spec.post_run_validation;
    } else if (spec.post_run_validation.before_summary || spec.post_run_validation.after_summary) {
      postRunResult = evaluatePostRunSpatialValidation(
        spec.post_run_validation.before_summary,
        spec.post_run_validation.after_summary,
        spec.post_run_validation.operation_spec
      );
    }
  }
  const mergedLimitations = [...(spec.limitations || [])];
  if (postRunResult) {
    if (postRunResult.verdict === "FAIL") {
      const codes = (postRunResult.anomalies || []).map(a => a.code).join(", ") || "UNSPECIFIED";
      failures.push(`P17_POST_RUN_VALIDATION_FAILED: Post-run validation returned FAIL (confidence=${postRunResult.confidence_score}, codes=${codes}); VERIFIED_REPRODUCIBLE_RUN denied.`);
    }
    if (postRunResult.verdict === "WARN" || postRunResult.verdict === "FAIL") {
      for (const lim of postRunResult.limitations || []) {
        if (!mergedLimitations.includes(lim)) mergedLimitations.push(lim);
      }
    }
  }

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
    post_run_validation: postRunResult
      ? {
          verdict: postRunResult.verdict,
          confidence_score: postRunResult.confidence_score,
          anomaly_count: (postRunResult.anomalies || []).length,
          receipt_sha256: postRunResult.receipt_sha256 || null
        }
      : null,
    limitations: mergedLimitations,
    failures
  };
}

/**
 * P17.04 — Pre-run Spatial Data Smells & Analysis Readiness Auditor (Clean-Room).
 * Enforces dry_run=true by default and issues a deterministic preflight_receipt.
 */
export function auditSpatialDataSmells(layerSummary = {}, operationSpec = {}) {
  const layer = layerSummary || {};
  const op = operationSpec || {};
  const risks = [];
  const addRisk = (code, severity, category, message, evidence) => {
    risks.push({ code, severity, category, message, evidence });
  };

  const crs = String(layer.crs || "").trim();
  const metricRequired = Boolean(op.operation_requires_meters || op.metric_operation);
  if (!crs || /^unknown$/i.test(crs)) {
    addRisk("SMELL_UNKNOWN_CRS", "CRITICAL", "crs", "Layer CRS is missing or UNKNOWN; spatial execution blocked.", { crs: crs || null });
  } else if (metricRequired && GEOGRAPHIC_CRS_RE.test(crs) && op.reprojected_to_projected_crs !== true) {
    addRisk(
      "SMELL_GEOGRAPHIC_CRS_FOR_METRIC_OP",
      "CRITICAL",
      "crs",
      `Geographic CRS '${crs}' (degrees) is incompatible with metric operation '${op.operation || "metric"}'.`,
      { crs, operation: op.operation || null }
    );
  }

  if (typeof layer.feature_count === "number" && layer.feature_count === 0) {
    addRisk("SMELL_EMPTY_INPUT_LAYER", "CRITICAL", "completeness", "Input layer contains 0 features.", { feature_count: 0 });
  }

  const nullRates = layer.null_rates && typeof layer.null_rates === "object" ? layer.null_rates : {};
  const keyFields = new Set([...(op.key_fields || []), ...(layer.key_fields || [])]);
  for (const [field, rate] of Object.entries(nullRates)) {
    if (typeof rate !== "number") continue;
    const isKey = keyFields.has(field);
    if (rate >= 0.5 || (isKey && rate > 0)) {
      addRisk(
        "SMELL_KEY_OR_SEVERE_NULLS",
        "HIGH",
        "nulls",
        `Field '${field}' has ${(rate * 100).toFixed(1)}% NULL values${isKey ? " (key field)" : ""}.`,
        { field, null_rate: Number(rate.toFixed(4)), is_key_field: isKey }
      );
    } else if (rate >= 0.2) {
      addRisk(
        "SMELL_MODERATE_NULLS",
        "MEDIUM",
        "nulls",
        `Field '${field}' has ${(rate * 100).toFixed(1)}% NULL values.`,
        { field, null_rate: Number(rate.toFixed(4)) }
      );
    }
  }

  if (layer.missing_replaced_with_zero === true) {
    addRisk("SMELL_MISSING_AS_ZERO", "CRITICAL", "nulls", "Missing/NoData values replaced with zero (E11 violation).", { missing_replaced_with_zero: true });
  }

  const invGeom = Number(layer.invalid_geometry_count || 0);
  const emptyGeom = Number(layer.empty_geometry_count || 0);
  const selfInt = Number(layer.self_intersection_count || 0);
  if (invGeom > 0 || emptyGeom > 0 || selfInt > 0) {
    addRisk(
      "SMELL_CORRUPT_GEOMETRIES",
      "HIGH",
      "geometry",
      `Corrupt geometries detected (invalid=${invGeom}, empty=${emptyGeom}, self_intersections=${selfInt}).`,
      { invalid_geometry_count: invGeom, empty_geometry_count: emptyGeom, self_intersection_count: selfInt }
    );
  }

  const dupIds = Number(layer.duplicate_id_count || 0);
  if (dupIds > 0) {
    addRisk("SMELL_DUPLICATE_KEY_IDS", "HIGH", "identifiers", `Detected ${dupIds} duplicate key identifier(s).`, { duplicate_id_count: dupIds });
  }

  if (!nonblank(layer.units)) {
    addRisk("SMELL_MISSING_UNITS", "MEDIUM", "schema", "Layer measurement units are undeclared.", { units: layer.units ?? null });
  }
  if (op.require_domains === true && (!Array.isArray(layer.domains) || !layer.domains.length)) {
    addRisk("SMELL_MISSING_CODED_DOMAINS", "MEDIUM", "schema", "Expected coded-value domains are missing.", { domains_present: false });
  }
  const fieldNames = layer.fields && typeof layer.fields === "object"
    ? (Array.isArray(layer.fields) ? layer.fields.map(String) : Object.keys(layer.fields))
    : [];
  const genericFields = fieldNames.filter(f => GENERIC_FIELD_RE.test(f));
  if (genericFields.length) {
    addRisk("SMELL_GENERIC_SCHEMA_NAMES", "LOW", "schema", `Generic field names detected: ${genericFields.slice(0, 5).join(", ")}.`, { generic_fields: genericFields });
  }

  risks.sort((a, b) => (RISK_SEVERITY_ORDER[a.severity] ?? 9) - (RISK_SEVERITY_ORDER[b.severity] ?? 9) || a.code.localeCompare(b.code));
  const hasCritical = risks.some(r => r.severity === "CRITICAL");
  const readiness = hasCritical ? "NOT_READY" : (risks.length ? "READY_WITH_WARNINGS" : "READY");
  const dryRun = op.dry_run === undefined ? true : Boolean(op.dry_run);
  const confirmWrite = op.confirm_write === true || op.confirm === true;
  const writeAuthorized = !dryRun && confirmWrite && !hasCritical;

  const receiptCore = {
    layer_name: layer.layer_name || layer.dataset_id || "unnamed_layer",
    operation: op.operation || "inspect",
    dry_run: dryRun,
    confirm_write: confirmWrite,
    write_authorized: writeAuthorized,
    analysis_readiness: readiness,
    risk_codes: risks.map(r => r.code)
  };
  const hash = sha256Canonical(receiptCore);

  return {
    status: hasCritical ? "BLOCKED" : (risks.length ? "WARN" : "PASS"),
    analysis_readiness: readiness,
    dry_run: dryRun,
    write_authorized: writeAuthorized,
    risk_count: risks.length,
    risks,
    preflight_receipt: {
      ...receiptCore,
      receipt_id: `PFR-${hash.slice(0, 10).toUpperCase()}`,
      generated_at: new Date().toISOString(),
      sha256: hash
    }
  };
}

/**
 * P17.04 — 5-Axis Quantitative Post-Run Spatial Validation Gate (Clean-Room).
 * Returns verdict (PASS|WARN|FAIL), confidence_score (0..100), axes, anomalies, limitations, next_actions.
 */
export function evaluatePostRunSpatialValidation(beforeSummary = {}, afterSummary = {}, operationSpec = {}) {
  const before = beforeSummary || {};
  const after = afterSummary || {};
  const op = operationSpec || {};

  const anomalies = [];
  const limitations = [];
  const nextActions = [];
  let score = 100;

  const record = (axis, code, severity, deduction, message, evidence, action = null) => {
    anomalies.push({ axis, code, severity, message, evidence });
    score -= deduction;
    limitations.push(`[${code}] ${message}`);
    if (action && !nextActions.includes(action)) nextActions.push(action);
  };

  // Axis 1: count_delta
  const bCnt = before.feature_count;
  const aCnt = after.feature_count;
  const opName = String(op.operation || "geoprocessing").toLowerCase();
  const allowZero = op.allow_zero_output === true;
  const maxGrowthRatio = Number(op.max_growth_ratio ?? (opName.includes("join") || opName.includes("intersect") ? 3.0 : 1.5));
  const maxDropRatio = Number(op.max_drop_ratio ?? 0.90);

  let axis1 = "PASS";
  let countDelta = null;
  let countRatio = null;
  if (typeof bCnt === "number" && typeof aCnt === "number") {
    countDelta = Math.trunc(aCnt - bCnt);
    countRatio = bCnt > 0 ? Number((aCnt / bCnt).toFixed(4)) : (aCnt === 0 ? 0 : Infinity);
    if (aCnt === 0 && bCnt > 0 && !allowZero) {
      axis1 = "FAIL";
      record("count_delta", "POST_RUN_ZERO_OUTPUT", "FAIL", 55, `Operation '${opName}' produced 0 features from ${bCnt} input features.`, { before_count: bCnt, after_count: 0, delta: countDelta }, "Verify AOI overlap, CRS alignment, attribute predicates, and tolerances.");
    } else if (bCnt > 0 && aCnt > bCnt * maxGrowthRatio) {
      axis1 = "FAIL";
      record("count_delta", "POST_RUN_FEATURE_EXPLOSION", "FAIL", 35, `Feature count inflated from ${bCnt} to ${aCnt} (${countRatio}x > ${maxGrowthRatio}x).`, { before_count: bCnt, after_count: aCnt, ratio: countRatio, limit: maxGrowthRatio }, "Inspect many-to-many join fan-out or multipart overlay splits.");
    } else if (bCnt > 0 && ["clip", "dissolve", "select", "filter"].includes(opName) && aCnt > bCnt) {
      axis1 = "WARN";
      record("count_delta", "POST_RUN_UNEXPECTED_GROWTH", "WARN", 15, `Operation '${opName}' unexpectedly increased feature count from ${bCnt} to ${aCnt}.`, { before_count: bCnt, after_count: aCnt, delta: countDelta }, "Check multipart splitting or duplicate source geometries.");
    } else if (bCnt > 0 && (bCnt - aCnt) / bCnt > maxDropRatio && op.expected_heavy_reduction !== true) {
      axis1 = "WARN";
      record("count_delta", "POST_RUN_SEVERE_COUNT_DROP", "WARN", 20, `Feature count dropped sharply from ${bCnt} to ${aCnt} (${((1 - countRatio) * 100).toFixed(1)}% reduction).`, { before_count: bCnt, after_count: aCnt, ratio: countRatio }, "Confirm whether heavy clipping/filtering matches study criteria.");
    }
  }

  // Axis 2: extent_and_crs
  let axis2 = "PASS";
  const expectedCrs = String(op.expected_crs || before.crs || "").trim();
  const afterCrs = String(after.crs || "").trim();
  if (!afterCrs || /^unknown$/i.test(afterCrs)) {
    axis2 = "FAIL";
    record("extent_and_crs", "POST_RUN_MISSING_OUTPUT_CRS", "FAIL", 45, "Output layer CRS is missing or UNKNOWN after execution.", { expected_crs: expectedCrs || null, after_crs: afterCrs || null }, "Verify output spatial reference and re-run with explicit target CRS.");
  } else if (expectedCrs && afterCrs.toUpperCase() !== expectedCrs.toUpperCase()) {
    axis2 = "FAIL";
    record("extent_and_crs", "POST_RUN_CRS_DRIFT", "FAIL", 45, `CRS shifted unexpectedly from '${expectedCrs}' to '${afterCrs}'.`, { expected_crs: expectedCrs, after_crs: afterCrs }, "Verify explicit datum transformation and expected output CRS.");
  }

  const expectedUnits = String(op.expected_units || before.units || "").trim();
  const afterUnits = String(after.units || "").trim();
  if (expectedUnits && afterUnits && expectedUnits.toLowerCase() !== afterUnits.toLowerCase()) {
    axis2 = "FAIL";
    record("extent_and_crs", "POST_RUN_UNITS_DRIFT", "FAIL", 30, `Spatial/measurement units drifted from '${expectedUnits}' to '${afterUnits}'.`, { expected_units: expectedUnits, after_units: afterUnits }, "Reconcile measurement units explicitly before downstream metrics.");
  }

  const bBbox = before.bbox || before.extent;
  const aBbox = after.bbox || after.extent;
  const overlap = bboxesOverlap(bBbox, aBbox);
  if (overlap === false && op.reproject_changes_extent_units !== true) {
    axis2 = "FAIL";
    record("extent_and_crs", "POST_RUN_DISJOINT_EXTENT", "FAIL", 40, "Output bounding box does not overlap input extent.", { before_bbox: bBbox, after_bbox: aBbox }, "Inspect for datum shift, lon/lat axis swap, or misassigned projection.");
  }
  const aArea = bboxArea(aBbox);
  const bArea = bboxArea(bBbox);
  if (aArea !== null && bArea !== null && bArea > 0 && aArea === 0 && typeof aCnt === "number" && aCnt > 1) {
    if (axis2 !== "FAIL") axis2 = "WARN";
    record("extent_and_crs", "POST_RUN_COLLAPSED_EXTENT", "WARN", 20, "Output extent collapsed to zero area despite multiple output features.", { before_bbox: bBbox, after_bbox: aBbox, after_count: aCnt }, "Inspect coordinate precision and snapping tolerances.");
  }

  // Axis 3: null_and_id_spikes
  let axis3 = "PASS";
  const nullFailDelta = Number(op.null_spike_fail_delta ?? 0.30);
  const nullWarnDelta = Number(op.null_spike_warn_delta ?? 0.10);
  const bNulls = before.null_rates && typeof before.null_rates === "object" ? before.null_rates : {};
  const aNulls = after.null_rates && typeof after.null_rates === "object" ? after.null_rates : {};
  const allNullFields = [...new Set([...Object.keys(bNulls), ...Object.keys(aNulls)])].sort();
  let maxNullDelta = 0;
  for (const field of allNullFields) {
    const bv = Number(bNulls[field] || 0);
    const av = Number(aNulls[field] || 0);
    const delta = Number((av - bv).toFixed(4));
    if (delta > maxNullDelta) maxNullDelta = delta;
    if (delta > nullFailDelta) {
      axis3 = "FAIL";
      record("null_and_id_spikes", "POST_RUN_NULL_SPIKE_CRITICAL", "FAIL", 35, `Field '${field}' NULL rate spiked by +${(delta * 100).toFixed(1)}% (${(bv * 100).toFixed(1)}% -> ${(av * 100).toFixed(1)}%).`, { field, before_null_rate: bv, after_null_rate: av, delta, threshold: nullFailDelta }, `Inspect join key matching or field truncation affecting '${field}'.`);
    } else if (delta > nullWarnDelta) {
      if (axis3 !== "FAIL") axis3 = "WARN";
      record("null_and_id_spikes", "POST_RUN_NULL_SPIKE_MODERATE", "WARN", 12, `Field '${field}' NULL rate rose by +${(delta * 100).toFixed(1)}%.`, { field, before_null_rate: bv, after_null_rate: av, delta, threshold: nullWarnDelta }, `Document unmatched records for '${field}' in limitations.`);
    }
  }
  const bDup = Number(before.duplicate_id_count || 0);
  const aDup = Number(after.duplicate_id_count || 0);
  if (aDup > bDup) {
    const sev = typeof aCnt === "number" && aCnt > 0 && aDup / aCnt > 0.10 ? "FAIL" : "WARN";
    if (sev === "FAIL" || axis3 === "PASS") axis3 = sev;
    record("null_and_id_spikes", "POST_RUN_DUPLICATE_ID_GROWTH", sev, sev === "FAIL" ? 30 : 12, `Duplicate key IDs increased from ${bDup} to ${aDup}.`, { before_duplicate_ids: bDup, after_duplicate_ids: aDup }, "Resolve duplicate identifiers or aggregate many-to-one matches.");
  }

  // Axis 4: geometry_sanity
  let axis4 = "PASS";
  const emptyG = Number(after.empty_geometry_count || 0);
  const invalidG = Number(after.invalid_geometry_count || 0);
  const selfIntG = Number(after.self_intersection_count || 0);
  const sliverCount = Number(after.sliver_count || 0);
  let sliverRatio = after.sliver_ratio;
  if (sliverRatio === undefined && typeof aCnt === "number" && aCnt > 0 && sliverCount > 0) {
    sliverRatio = Number((sliverCount / aCnt).toFixed(4));
  }
  sliverRatio = Number(sliverRatio || 0);
  const sliverWarn = Number(op.sliver_warn_ratio ?? 0.05);
  const sliverFail = Number(op.sliver_fail_ratio ?? 0.15);

  if (emptyG > 0) {
    axis4 = "FAIL";
    record("geometry_sanity", "POST_RUN_EMPTY_GEOMETRIES", "FAIL", 35, `Output contains ${emptyG} empty geometry record(s).`, { empty_geometry_count: emptyG }, "Repair or filter empty geometries and verify overlay topology.");
  }
  if (invalidG > 0 || selfIntG > 0) {
    axis4 = "FAIL";
    record("geometry_sanity", "POST_RUN_INVALID_TOPOLOGY", "FAIL", 35, `Output contains topology errors (invalid=${invalidG}, self_intersections=${selfIntG}).`, { invalid_geometry_count: invalidG, self_intersection_count: selfIntG }, "Run Check/Repair Geometry or make_valid and re-validate.");
  }
  if (sliverRatio > sliverFail) {
    axis4 = "FAIL";
    record("geometry_sanity", "POST_RUN_EXCESSIVE_SLIVERS", "FAIL", 30, `Sliver polygon ratio reached ${(sliverRatio * 100).toFixed(1)}% (limit ${(sliverFail * 100).toFixed(1)}%).`, { sliver_count: sliverCount, sliver_ratio: sliverRatio, fail_threshold: sliverFail }, "Inspect XY cluster tolerance and apply documented sliver cleanup.");
  } else if (sliverRatio > sliverWarn) {
    if (axis4 !== "FAIL") axis4 = "WARN";
    record("geometry_sanity", "POST_RUN_SLIVERS_DETECTED", "WARN", 12, `Sliver polygon ratio is ${(sliverRatio * 100).toFixed(1)}% (warn threshold ${(sliverWarn * 100).toFixed(1)}%).`, { sliver_count: sliverCount, sliver_ratio: sliverRatio, warn_threshold: sliverWarn }, "Review boundary alignment and disclose minor sliver artifacts.");
  }

  // Axis 5: schema_and_domain_drift
  let axis5 = "PASS";
  const bFields = before.fields && typeof before.fields === "object" ? before.fields : {};
  const aFields = after.fields && typeof after.fields === "object" ? after.fields : {};
  const requiredFields = Array.isArray(op.required_fields) ? op.required_fields : [];
  const missingReq = requiredFields.filter(f => !Object.hasOwn(aFields, f));
  if (missingReq.length) {
    axis5 = "FAIL";
    record("schema_and_domain_drift", "POST_RUN_MISSING_REQUIRED_FIELDS", "FAIL", 35, `Required output field(s) missing: ${missingReq.join(", ")}.`, { missing_fields: missingReq }, "Verify field mappings and export driver field-name limits.");
  }
  const typeChanges = [];
  for (const [fname, btype] of Object.entries(bFields)) {
    if (Object.hasOwn(aFields, fname) && String(aFields[fname]).toLowerCase() !== String(btype).toLowerCase()) {
      typeChanges.push({ field: fname, before: btype, after: aFields[fname] });
    }
  }
  if (typeChanges.length) {
    if (axis5 !== "FAIL") axis5 = "WARN";
    record("schema_and_domain_drift", "POST_RUN_FIELD_TYPE_DRIFT", "WARN", 12, `Field type changed for ${typeChanges.length} field(s).`, { type_changes: typeChanges }, "Confirm numeric precision and string length preservation.");
  }
  const bDomains = new Set(before.domains || []);
  const aDomains = new Set(after.domains || []);
  const lostDomains = [...bDomains].filter(d => !aDomains.has(d)).sort();
  if (lostDomains.length) {
    if (axis5 !== "FAIL") axis5 = "WARN";
    record("schema_and_domain_drift", "POST_RUN_LOST_DOMAINS", "WARN", 10, `Coded-value domain(s) dropped: ${lostDomains.join(", ")}.`, { lost_domains: lostDomains }, "Reattach coded domains or export domain lookup table.");
  }

  const statuses = [axis1, axis2, axis3, axis4, axis5];
  let verdict = "PASS";
  let confidenceScore = Math.max(90, Math.min(100, score));
  if (statuses.includes("FAIL")) {
    verdict = "FAIL";
    confidenceScore = Math.max(0, Math.min(49, score));
  } else if (statuses.includes("WARN")) {
    verdict = "WARN";
    confidenceScore = Math.max(50, Math.min(89, score));
  }

  const result = {
    schema_version: "1.0.0",
    phase: "P17.04",
    verdict,
    status_v14: verdict,
    confidence_score: Math.trunc(confidenceScore),
    eligible_for_verified_citation_card: verdict !== "FAIL",
    axes: {
      count_delta: { status: axis1, before_count: bCnt ?? null, after_count: aCnt ?? null, delta: countDelta, ratio: countRatio },
      extent_and_crs: { status: axis2, expected_crs: expectedCrs || null, after_crs: afterCrs || null, expected_units: expectedUnits || null, after_units: afterUnits || null, bbox_overlap: overlap },
      null_and_id_spikes: { status: axis3, max_null_delta: Number(maxNullDelta.toFixed(4)), before_duplicate_ids: bDup, after_duplicate_ids: aDup },
      geometry_sanity: { status: axis4, empty_geometry_count: emptyG, invalid_geometry_count: invalidG, self_intersection_count: selfIntG, sliver_count: sliverCount, sliver_ratio: Number(sliverRatio.toFixed(4)) },
      schema_and_domain_drift: { status: axis5, missing_required_fields: missingReq, type_changes: typeChanges, lost_domains: lostDomains }
    },
    anomalies,
    limitations,
    next_actions: nextActions
  };
  result.receipt_sha256 = sha256Canonical(result);
  return result;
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

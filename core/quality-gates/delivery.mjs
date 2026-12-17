// Distinct structural, technical, scientific and host gates + Unified Delivery Finalizer (v1 & v2). Never auto-publish.
import { evaluateAcademicDeliveryGate } from "../documents/academic-document-intelligence-v10.mjs";
import { reviewVisualPlan } from "../role-router/visual-delivery-gate.mjs";

const LEGACY_STATUSES = new Set(["PASS", "PARTIAL", "FAIL", "BLOCKED", "NOT_RUN"]);
export const STATUS_V14_VALUES = Object.freeze([
  "PASS",
  "PARTIAL",
  "FAIL",
  "NOT_RUN",
  "BLOCKED_EXTERNAL",
  "DEFERRED_ROADMAP",
  "NOT_APPLICABLE",
  "SUPERSEDED",
]);
const ALL_VALID_STATUSES = new Set([...LEGACY_STATUSES, ...STATUS_V14_VALUES]);

export function normalizeStatusV14(status) {
  if (status === "BLOCKED") return "BLOCKED_EXTERNAL";
  if (status === "DELIVERED") return "PASS";
  if (status === "MISSING") return "FAIL";
  if (STATUS_V14_VALUES.includes(status)) return status;
  throw Error(`Unrecognized status value: ${status}`);
}

export function redactLocalPath(rawPath) {
  if (typeof rawPath !== "string" || !rawPath.trim()) return rawPath;
  const s = rawPath.replace(/\\/g, "/");
  if (/^[A-Za-z]:\/Users\/[^/]+\//i.test(s)) {
    return s.replace(/^[A-Za-z]:\/Users\/[^/]+\//i, "<USER_HOME>/");
  }
  if (/^\/(?:home|Users)\/[^/]+\//.test(s)) {
    return s.replace(/^\/(?:home|Users)\/[^/]+\//, "<USER_HOME>/");
  }
  return s;
}

export function deliveryGate({ artifacts, checks, scientificRequired = true, hostRequired = false } = {}) {
  if (!Array.isArray(artifacts) || !artifacts.length || !Array.isArray(checks) || typeof scientificRequired !== "boolean" || typeof hostRequired !== "boolean") {
    throw Error("Explicit artifacts and acceptance checks required");
  }
  const ids = new Set();
  for (const a of artifacts) {
    const st = a.status_v14 ?? a.status;
    if (typeof a.artifact_id !== "string" || !a.artifact_id || ids.has(a.artifact_id) || !ALL_VALID_STATUSES.has(st)) {
      throw Error("Unique artifact IDs and status required");
    }
    ids.add(a.artifact_id);
  }
  const required = ["integrity", "technical", ...(scientificRequired ? ["scientific"] : []), ...(hostRequired ? ["host"] : [])];
  const found = new Map();
  for (const c of checks) {
    const st = c.status_v14 ?? c.status;
    if ((!required.includes(c.gate) && !["scientific", "host"].includes(c.gate)) || found.has(c.gate) || !ALL_VALID_STATUSES.has(st)) {
      throw Error("Unique recognized gates required");
    }
    if (st === "PASS" && (typeof c.evidence !== "string" || !c.evidence.trim())) {
      throw Error("PASS requires evidence locator");
    }
    found.set(c.gate, { ...c, _normStatus: normalizeStatusV14(st) });
  }
  const pending = required.filter(x => found.get(x)?._normStatus !== "PASS");
  const failed = artifacts.some(a => normalizeStatusV14(a.status_v14 ?? a.status) === "FAIL") ||
    [...found.values()].some(c => c._normStatus === "FAIL");
  const nonPassArtifact = artifacts.some(a => {
    const norm = normalizeStatusV14(a.status_v14 ?? a.status);
    return norm !== "PASS" && norm !== "NOT_APPLICABLE" && norm !== "SUPERSEDED";
  });
  const finalStatus = failed ? "FAIL" : (pending.length || nonPassArtifact) ? "PARTIAL" : "ELIGIBLE_FOR_FINAL_REVIEW";
  return {
    status: finalStatus,
    status_v14: finalStatus === "ELIGIBLE_FOR_FINAL_REVIEW" ? "PASS" : finalStatus,
    pending,
    publication_allowed: false,
    limitations: "Structural gate only; evidence must be independently inspected.",
  };
}

/**
 * Backward-compatible adapter converting v1 / legacy research_project / geospatial_delivery /
 * native_workflow / school_project manifests into canonical schema_version 2.0.
 */
export function adaptManifestV1ToV2(raw) {
  if (!raw || typeof raw !== "object") throw Error("Manifest object required");
  if (raw.schema_version === "2.0" && Array.isArray(raw.artifacts)) {
    return {
      ...raw,
      artifacts: raw.artifacts.map(a => ({
        ...a,
        path: redactLocalPath(a.path),
        status_v14: normalizeStatusV14(a.status_v14 ?? a.status),
      })),
      redacted_paths: true,
    };
  }
  const rawItems = Array.isArray(raw.artifacts) ? raw.artifacts : (Array.isArray(raw.deliverables) ? raw.deliverables : []);
  const artifacts = rawItems.map((item, idx) => {
    const st = normalizeStatusV14(item.status_v14 ?? item.status ?? "PARTIAL");
    return {
      artifact_id: String(item.artifact_id || item.id || `A-${String(idx + 1).padStart(2, "0")}`),
      path: redactLocalPath(String(item.path || "")),
      media_type: item.media_type ?? null,
      purpose: item.purpose ?? item.kind ?? null,
      role_producer: item.role_producer ?? null,
      tool_version: item.tool_version ?? null,
      source_ids: Array.isArray(item.source_ids) ? [...item.source_ids] : [],
      run_id: item.run_id ?? raw.run_id ?? null,
      idempotency_key: item.idempotency_key ?? null,
      checksum: item.checksum ?? item.sha256 ?? null,
      companion_paths: Array.isArray(item.companion_paths) ? item.companion_paths.map(redactLocalPath) : [],
      version_link: item.version_link ?? null,
      status: st === "BLOCKED_EXTERNAL" ? "BLOCKED" : st,
      status_v14: st,
      evidence_tier: item.evidence_tier ?? "E-T0",
      evidence_locators: Array.isArray(item.evidence_locators) ? item.evidence_locators : [],
      limitations: Array.isArray(item.limitations) ? item.limitations : [],
      open_instructions: item.open_instructions ?? null,
    };
  });
  const topStatus = normalizeStatusV14(raw.status_v14 ?? raw.status ?? (artifacts.some(a => a.status_v14 === "FAIL") ? "FAIL" : "PARTIAL"));
  return {
    schema_version: "2.0",
    adapted_from: raw.schema_version ?? (Array.isArray(raw.deliverables) ? "gri_manifest_v1" : "delivery_manifest_v1"),
    run_id: raw.run_id ?? null,
    status_v14: topStatus,
    publication_allowed: false,
    redacted_paths: true,
    artifacts,
    limitations: Array.isArray(raw.limitations) ? raw.limitations : (raw.limitations ? [String(raw.limitations)] : []),
  };
}

/**
 * Unified Delivery Finalizer wiring deliveryGate + evaluateAcademicDeliveryGate +
 * reviewVisualPlan + GIS delivery_checks into one canonical status_v14 verdict.
 */
export function finalizeDelivery({
  manifest,
  checks = [],
  academicGateInput = null,
  visualPlanInput = null,
  gisDeliveryChecks = null,
  scientificRequired = true,
  hostRequired = false,
} = {}) {
  const v2 = adaptManifestV1ToV2(manifest);
  const effectiveChecks = [...checks];
  const domainReports = {};

  if (academicGateInput) {
    const ac = evaluateAcademicDeliveryGate(academicGateInput);
    domainReports.academic = ac;
    if (!effectiveChecks.some(c => c.gate === "technical")) {
      effectiveChecks.push({
        gate: "technical",
        status: ac.status === "PASS" || ac.eligible === true ? "PASS" : "FAIL",
        evidence: "evaluateAcademicDeliveryGate",
      });
    }
  }
  if (visualPlanInput) {
    const vp = reviewVisualPlan(visualPlanInput);
    domainReports.visuals = vp;
    if (vp.status === "FAIL") {
      const idx = effectiveChecks.findIndex(c => c.gate === "scientific");
      const rec = { gate: "scientific", status: "FAIL", evidence: "reviewVisualPlan" };
      if (idx >= 0) effectiveChecks[idx] = rec;
      else effectiveChecks.push(rec);
    }
  }
  if (gisDeliveryChecks) {
    domainReports.gis = gisDeliveryChecks;
    const gisFailed = gisDeliveryChecks.step_output_hashes === "FAIL" || gisDeliveryChecks.artifact_structure === "FAIL";
    if (!effectiveChecks.some(c => c.gate === "integrity")) {
      effectiveChecks.push({
        gate: "integrity",
        status: gisFailed ? "FAIL" : (gisDeliveryChecks.artifact_structure === "PASS" ? "PASS" : "PARTIAL"),
        evidence: "geospatial_delivery.delivery_checks",
      });
    }
  }

  const gate = deliveryGate({
    artifacts: v2.artifacts,
    checks: effectiveChecks,
    scientificRequired,
    hostRequired,
  });
  return {
    schema_version: "2.0",
    manifest: { ...v2, status_v14: gate.status_v14 },
    gate,
    domain_reports: domainReports,
    publication_allowed: false,
  };
}

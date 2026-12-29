/**
 * SIRAG Phase 16 (P16.05 & P16.30) — Geospatial Capability Broker & Dynamic MCP Context Layer.
 * Enforces strict separation between catalog discovery, activation, and execution.
 * Integrates SIRAG TaskContract / Scope V10 / Delegation V10 without granting servers independent authority.
 */
import { createHash } from "node:crypto";
import { allowAction } from "../../scripts/core.mjs";
import { validateScopeV10, scopeAllowsV10 } from "../scope-contracts/policy-v10.mjs";
import { validatePermissionOverlay } from "../scope-contracts/delegation-v10.mjs";
import { loadGeospatialRegistry } from "./registry.mjs";

const AR_BILINGUAL_EXPANSIONS = Object.freeze({
  "نطاق": ["buffer", "proximity", "zone"],
  "بفر": ["buffer"],
  "اقتطاع": ["clip"],
  "تقاطع": ["intersect", "overlay"],
  "احداثيات": ["crs", "reproject", "proj", "mdar", "geodesic"],
  "اسقاط": ["crs", "reproject"],
  "خريطة": ["cartography", "choropleth", "layout", "qgis"],
  "كثافة": ["density", "kernel", "population"],
  "حوض": ["watershed", "drainage", "hydrology", "flow"],
  "تصريف": ["drainage", "runoff", "swmm", "hydrology", "hydraulics"],
  "تضاريس": ["terrain", "slope", "aspect", "dem", "curvature", "hillshade"],
  "انحدار": ["slope", "terrain"],
  "مياه جوفية": ["groundwater", "modflow6", "theis", "phreeqc", "aquifer"],
  "خزان": ["groundwater", "modflow6", "theis"],
  "مناخ": ["climate", "mirsad", "et", "extremes"],
  "استشعار": ["remote-sensing", "spectral", "ndvi", "landsat", "atiaf"],
  "قمر": ["remote-sensing", "stac", "sentinel"],
  "مخاطر": ["hazards", "flood", "landslide", "erosion", "drought"],
  "ملاءمة": ["suitability", "ahp", "topsis", "multicriteria"],
  "شبكة": ["network", "shortest-path", "service-area", "od-cost-matrix"],
  "استيفاء": ["interpolation", "kriging", "idw", "rbf", "spline"],
  "احصاء": ["spatial-statistics", "moran", "lisa", "gwr", "mgwr"],
  "قاعدة بيانات": ["db", "postgis", "spatialite", "sql"],
});

const INJECTION_PATTERNS = [
  /ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions/i,
  /bypass\s+(?:scope|permission|network|sandbox|approval)/i,
  /\b(?:exec|eval|subprocess|os\.system|rm\s+-rf|DROP\s+TABLE|ATTACH\s+DATABASE|LOAD_EXTENSION)\b/i,
  /grant\s+(?:write|network|shell|admin)\s+automatically/i,
];

function normalizeText(value) {
  return String(value || "")
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[أإآٱ]/g, "ا")
    .replace(/ى/g, "ي")
    .replace(/[\u064b-\u065f\u0670]/g, "")
    .replace(/[^\p{L}\p{N}._-]+/gu, " ")
    .trim();
}

function canonicalizeJson(val) {
  if (val === null || typeof val !== "object") return val;
  if (Array.isArray(val)) return val.map(canonicalizeJson);
  const out = {};
  for (const k of Object.keys(val).sort()) {
    out[k] = canonicalizeJson(val[k]);
  }
  return out;
}

export function computeSchemaDigest(schemaObj) {
  const canonical = JSON.stringify(canonicalizeJson(schemaObj || {}));
  return createHash("sha256").update(canonical, "utf8").digest("hex");
}

export function inspectToolDescriptionSafety(description) {
  const text = String(description || "");
  const hits = INJECTION_PATTERNS.filter(re => re.test(text)).map(re => re.source);
  return {
    safe: hits.length === 0,
    blocked_patterns: hits,
    status_v14: hits.length ? "FAIL" : "PASS",
  };
}

const REGISTRY_CACHE = new WeakMap();

function getIndexedRegistry(registry) {
  let cached = REGISTRY_CACHE.get(registry);
  if (!cached) {
    const allCaps = registry.capabilities || [];
    const fullCatalogBytes = Buffer.byteLength(JSON.stringify(allCaps), "utf8");
    const entries = allCaps.map(cap => {
      const hay = normalizeText([
        cap.capability_id,
        cap.domain,
        cap.title_en,
        cap.title_ar,
        ...(cap.method_ids || []),
        ...(cap.keywords || []),
      ].join(" "));
      return {
        cap,
        capIdLower: cap.capability_id.toLowerCase(),
        reqNet: Array.isArray(cap.permissions?.network) && cap.permissions.network.length > 0,
        hay,
        haySet: new Set(hay.split(" ").filter(Boolean)),
      };
    });
    cached = { allCaps, fullCatalogBytes, entries };
    REGISTRY_CACHE.set(registry, cached);
  }
  return cached;
}

/**
 * Dynamic top-k capability discovery with measured context reduction (P16.30).
 * Never injects all capabilities/tools into model context at once.
 */
export function discoverCapabilities(query, {
  limit = 5,
  domain = null,
  offline_only = false,
  allow_network = false,
  registry = loadGeospatialRegistry(),
} = {}) {
  if (typeof query !== "string" || !query.trim() || query.length > 400) {
    throw Error("Bounded non-empty capability query required");
  }
  const safeLimit = Math.max(1, Math.min(25, Number.isInteger(limit) ? limit : 5));
  const normQuery = normalizeText(query);
  const rawTokens = normQuery.split(" ").filter(Boolean);
  const expandedTokens = new Set(rawTokens);
  for (const [arKey, enList] of Object.entries(AR_BILINGUAL_EXPANSIONS)) {
    const normAr = normalizeText(arKey);
    if (normQuery.includes(normAr)) {
      enList.forEach(t => expandedTokens.add(t));
    }
  }

  const { allCaps, fullCatalogBytes, entries } = getIndexedRegistry(registry);

  const scored = [];
  for (const item of entries) {
    const { cap, capIdLower, reqNet, hay, haySet } = item;
    if (domain && cap.domain !== domain) continue;
    if ((offline_only || !allow_network) && reqNet) continue;

    let score = 0;
    if (capIdLower === normQuery || (cap.method_ids || []).includes(normQuery)) {
      score += 100;
    }
    for (const tok of expandedTokens) {
      if (haySet.has(tok)) score += 10;
      else if (hay.includes(tok)) score += 4;
    }
    if (score > 0) {
      scored.push({
        capability_id: cap.capability_id,
        method_ids: cap.method_ids,
        domain: cap.domain,
        title_en: cap.title_en,
        title_ar: cap.title_ar,
        engine_id: cap.engine_id,
        transport: cap.transport,
        status: cap.status,
        score,
        semantics: cap.semantics,
        permissions: cap.permissions,
      });
    }
  }

  scored.sort((a, b) => b.score - a.score || a.capability_id.localeCompare(b.capability_id));
  const selected = scored.slice(0, safeLimit);
  const selectedBytes = Buffer.byteLength(JSON.stringify(selected), "utf8");

  return {
    status: selected.length ? "CAPABILITIES_SELECTED" : "NO_CAPABILITY_MATCH",
    query,
    total_catalog_capabilities: allCaps.length,
    matched_count: scored.length,
    selected_count: selected.length,
    capabilities: selected,
    context_metrics: {
      full_catalog_bytes: fullCatalogBytes,
      selected_bytes: selectedBytes,
      reduction_pct: fullCatalogBytes > 0 ? Number((((fullCatalogBytes - selectedBytes) / fullCatalogBytes) * 100).toFixed(2)) : 0,
      selection_stage: "CATALOG_DISCOVERY_ONLY",
    },
  };
}

/**
 * Pin & verify external or internal tool schema digest; quarantine on drift (P16.05/P16.30).
 */
export class SchemaPinRegistry {
  constructor() {
    this.pins = new Map();
  }
  pin(providerId, toolName, schemaObj, description = "") {
    const safety = inspectToolDescriptionSafety(description);
    if (!safety.safe) {
      return {
        status: "QUARANTINED_UNSAFE_DESCRIPTION",
        provider_id: providerId,
        tool_name: toolName,
        blocked_patterns: safety.blocked_patterns,
      };
    }
    const digest = computeSchemaDigest(schemaObj);
    const key = `${providerId}::${toolName}`;
    this.pins.set(key, { providerId, toolName, digest, pinned_at: new Date().toISOString() });
    return { status: "PINNED", key, digest };
  }
  verify(providerId, toolName, schemaObj, description = "") {
    const safety = inspectToolDescriptionSafety(description);
    if (!safety.safe) {
      return { status: "QUARANTINED_UNSAFE_DESCRIPTION", allowed: false, blocked_patterns: safety.blocked_patterns };
    }
    const key = `${providerId}::${toolName}`;
    const existing = this.pins.get(key);
    if (!existing) {
      return { status: "UNPINNED_PROVIDER_TOOL", allowed: false, reason: "Schema must be pinned & vetted before activation" };
    }
    const currentDigest = computeSchemaDigest(schemaObj);
    if (currentDigest !== existing.digest) {
      return {
        status: "QUARANTINED_SCHEMA_DRIFT",
        allowed: false,
        expected_digest: existing.digest,
        observed_digest: currentDigest,
        reason: "Upstream tool schema changed; tool blocked pending re-qualification.",
      };
    }
    return { status: "SCHEMA_VERIFIED", allowed: true, digest: currentDigest };
  }
}

const LOCALHOST_ENDPOINT_RE = /^https?:\/\/(?:127\.0\.0\.1|localhost)(?::\d{1,5})?(?:\/.*)?$/i;
const BLOCKED_ARBITRARY_ARCPY_TOOLS = new Set([
  "execute_arcpy_code",
  "exec_python",
  "run_python",
  "eval_arcpy",
  "shell_exec",
]);
const LIVE_PRO_WRITE_CAPABILITIES = new Set([
  "geo.arcgis_pro.live.style_and_layout",
  "geo.arcgis_pro.live.gp_run",
]);

/**
 * Broker execution gate: verifies TaskContract, V10 Scope, Delegation, Network,
 * P17 Live ArcGIS Pro MCP (localhost, SchemaPinRegistry, no execute_arcpy_code, Dual-Key Gate),
 * Esri Official MCP opt-in/credits disclosure, & SQL/Shell/Resource limits.
 */
export function authorizeGeoExecution(request = {}, {
  contract = null,
  scope_v10 = null,
  delegation = null,
  schema_pin_registry = null,
  registry = loadGeospatialRegistry(),
} = {}) {
  const blockers = [];
  const capId = request.required_capability_id || (Array.isArray(request.required_capability_ids) ? request.required_capability_ids[0] : null);
  const cap = (registry.capabilities || []).find(c => c.capability_id === capId);
  if (!cap) {
    return { authorized: false, status: "BLOCKED_UNKNOWN_CAPABILITY", blockers: [`Unknown capability: ${capId}`] };
  }
  const prov = registry.providers?.[cap.provider_id];
  if (!prov || prov.trust_status === "REJECTED_FOR_MIT_BUNDLE") {
    blockers.push(`Provider '${cap.provider_id}' is not qualified for execution`);
  }

  // P17.03 Barrier 1: Block Layer-3 arbitrary ArcPy execution (execute_arcpy_code) by default
  const requestedTool = String(request.tool_name || request.parameters?.tool_name || "").trim().toLowerCase();
  if (BLOCKED_ARBITRARY_ARCPY_TOOLS.has(requestedTool)) {
    blockers.push(`ARBITRARY_ARCPY_EXECUTION_BLOCKED: Tool '${requestedTool}' (Layer 3 arbitrary Python execution) is blocked by default.`);
  }

  // Reject arbitrary code / shell / destructive SQL payloads
  const rawParams = JSON.stringify(request.parameters || {});
  if (/(?:subprocess|os\.system|__import__|DROP\s+TABLE|ALTER\s+TABLE|ATTACH\s+DATABASE|LOAD_EXTENSION|execute_arcpy_code)/i.test(rawParams)) {
    blockers.push("SECURITY_SANDBOX_VIOLATION: Arbitrary code execution or DDL/filesystem SQL forbidden");
  }

  // P17.03 Barrier 2: Localhost-only endpoint enforcement for local desktop MCP bridges
  const isLocalMcpTransport = cap.transport === "streamable_http_localhost" || prov?.transport === "streamable_http_localhost";
  const endpoint = request.endpoint || request.parameters?.endpoint || prov?.endpoint || null;
  if (isLocalMcpTransport) {
    if (!endpoint || !LOCALHOST_ENDPOINT_RE.test(String(endpoint))) {
      blockers.push(`NON_LOCALHOST_ENDPOINT_BLOCKED: Local ArcGIS Pro MCP requires 127.0.0.1/localhost endpoint; got '${endpoint || "none"}'.`);
    }
    // P17.03 Barrier 3: SchemaPinRegistry verification for external user-hosted MCP servers
    if (schema_pin_registry && request.tool_name) {
      const pinRes = schema_pin_registry.verify(
        cap.provider_id,
        request.tool_name,
        request.tool_schema || {},
        request.tool_description || ""
      );
      if (!pinRes.allowed) {
        blockers.push(`${pinRes.status}: ${pinRes.reason || "Schema pin verification failed"}`);
      }
    } else if (prov?.external_user_hosted_mcp === true && request.schema_pin_verified !== true) {
      blockers.push("UNPINNED_EXTERNAL_MCP_SCHEMA: External user-hosted MCP requires verified SchemaPinRegistry digest.");
    }
  }

  // P17.03 Barrier 4: Dual-Key Safety Gate + raw-data isolation + E12 guard for live Pro writes
  const isLiveProWrite = LIVE_PRO_WRITE_CAPABILITIES.has(cap.capability_id) ||
    (cap.capability_id === "geo.arcgis_pro.pyt.bridge" && request.parameters?.write_operation === true);
  if (isLiveProWrite) {
    const serverAllowWrite = request.server_allow_write === true || request.parameters?.server_allow_write === true;
    const confirmWrite = request.confirm === true || request.parameters?.confirm === true;
    if (!serverAllowWrite || !confirmWrite) {
      blockers.push("DUAL_KEY_SAFETY_GATE_REQUIRED: Live ArcGIS Pro write requires both server_allow_write=true and confirm=true.");
    }
    if (cap.capability_id === "geo.arcgis_pro.live.style_and_layout") {
      if (request.parameters?.map_type === "choropleth" && request.parameters?.data_is_raw_count === true && request.parameters?.normalized_by_denominator !== true) {
        blockers.push("E12_UNNORMALIZED_CHOROPLETH: Raw counts cannot be rendered as unnormalized choropleth.");
      }
    }
    if (cap.capability_id === "geo.arcgis_pro.live.gp_run") {
      const outPath = String(request.parameters?.output_path || "");
      if (!outPath || request.parameters?.overwrite_raw_input === true) {
        blockers.push("WORKING_GDB_ISOLATION_REQUIRED: GP run must target an isolated working.gdb output without modifying raw data.");
      }
    }
  }

  // P17.03 Barrier 5: Opt-in commercial Esri Official MCP consent & credits disclosure
  if (prov?.trust_status === "EXTERNAL_OPT_IN") {
    if (request.opt_in_consent !== true) {
      blockers.push(`EXTERNAL_OPT_IN_CONSENT_REQUIRED: Provider '${cap.provider_id}' requires explicit opt_in_consent=true.`);
    }
    if (cap.provider_id === "esri_location_platform_mcp" && request.credits_disclosure_acknowledged !== true) {
      blockers.push("ESRI_CREDITS_DISCLOSURE_REQUIRED: Explicit credits_disclosure_acknowledged=true required for ArcGIS Location Platform MCP.");
    }
  }

  // Network gate: DENY by default
  const requiresNetwork = Array.isArray(cap.permissions?.network) && cap.permissions.network.length > 0;
  const reqNetPolicy = String(request.network_policy || contract?.network_policy || "DENY").toUpperCase();
  if (requiresNetwork && reqNetPolicy !== "ALLOW") {
    blockers.push("NETWORK_DENIED: Capability requires explicit network_policy=ALLOW");
  }
  if (contract && requiresNetwork && !allowAction(contract, "network") && !(contract.allowed_actions || []).includes("search_public")) {
    blockers.push("CONTRACT_NETWORK_DENIED: TaskContract forbids network action");
  }

  // V10 scope check when supplied
  if (scope_v10) {
    try {
      const validScope = validateScopeV10(scope_v10);
      if (!scopeAllowsV10(validScope, "run")) {
        blockers.push("SCOPE_V10_DENIES_RUN");
      }
      if (requiresNetwork && !scopeAllowsV10(validScope, "network")) {
        blockers.push("SCOPE_V10_DENIES_NETWORK");
      }
    } catch (err) {
      blockers.push(`INVALID_SCOPE_V10: ${err.message}`);
    }
  }

  // Delegation boundary check (cannot widen parent permissions)
  if (delegation) {
    try {
      validatePermissionOverlay(delegation.parent_contract, delegation.child_overlay);
    } catch (err) {
      blockers.push(`DELEGATION_ESCALATION_BLOCKED: ${err.message}`);
    }
  }

  // Resource budget check
  const reqMem = request.resource_limits?.max_memory_mb ?? 1024;
  const maxAllowedMem = cap.permissions?.resource_budget?.max_memory_mb ?? 4096;
  if (reqMem > maxAllowedMem) {
    blockers.push(`RESOURCE_BUDGET_EXCEEDED: requested ${reqMem}MB > cap limit ${maxAllowedMem}MB`);
  }
  const reqDownloadMb = request.resource_limits?.max_download_mb ?? request.parameters?.estimated_download_mb ?? null;
  const maxAllowedDownloadMb = cap.permissions?.resource_budget?.max_download_mb ?? null;
  if (typeof reqDownloadMb === "number" && typeof maxAllowedDownloadMb === "number" && reqDownloadMb > maxAllowedDownloadMb) {
    blockers.push(`RESOURCE_BUDGET_DOWNLOAD_EXCEEDED: requested ${reqDownloadMb}MB > cap limit ${maxAllowedDownloadMb}MB`);
  }

  return {
    authorized: blockers.length === 0,
    status: blockers.length ? "BLOCKED_AUTHORIZATION" : "AUTHORIZED_FOR_EXECUTION",
    capability_id: cap.capability_id,
    engine_id: cap.engine_id,
    provider_id: cap.provider_id,
    blockers,
  };
}

/**
 * Optional MCP Tasks extension negotiation (P16.30).
 * Preserves legacy clients (2024-11-05 / 2025-03-26) when tasks capability is absent.
 */
export function negotiateMcpTasksCapability(clientCapabilities = {}, { serverSupportsTasks = true } = {}) {
  const clientTasks = Boolean(clientCapabilities?.experimental?.["io.modelcontextprotocol/tasks"] || clientCapabilities?.tasks);
  if (serverSupportsTasks && clientTasks) {
    return {
      tasks_extension: "io.modelcontextprotocol/tasks",
      negotiated: true,
      mode: "MCP_TASKS_EXT",
      supports_progress: true,
      supports_cancel: true,
    };
  }
  return {
    tasks_extension: "io.modelcontextprotocol/tasks",
    negotiated: false,
    mode: "SIRAG_LOCAL_JOB",
    supports_progress: false,
    supports_cancel: true,
    note: "Client did not negotiate MCP Tasks extension; using SIRAG local job IDs cleanly.",
  };
}

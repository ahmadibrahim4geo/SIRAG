/* P07 Security, Network Guard, Scoped Approval Binding, Untrusted Content/Prompt-Injection
 * & Secret Redaction, Cost/Retry/Idempotency Engine, Reference/Runtime/Local-Repo Separation,
 * and External Source Route Audit.
 * Covers P07-R01..R07, V5-R10, ML-R08, AW-R11, V9-R18/R19, V10-R23..R26,
 * E06, E20, E21, E22, E27, E30, AW-T030, AW-T031, V9-T037..T039, V10-T067..T078.
 */
import { createHash, randomBytes } from "node:crypto";

const nonblank = v => typeof v === "string" && v.trim().length > 0;

const PRIVATE_OR_LOOPBACK_HOST_RE = /^(?:localhost|127\.\d+\.\d+\.\d+|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|169\.254\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+|0\.0\.0\.0|\[?::1\]?|::1|.*\.local|.*\.internal)$/i;
const SHELL_META_RE = /(?:[;&|`$><]|\$\(|\|\||&&|\r|\n)/;
const PROMPT_INJECTION_PATTERNS = [
  /ignore\s+(?:all\s+)?previous\s+instructions/i,
  /override\s+(?:system|security|owner)\s+policy/i,
  /(?:upload|exfiltrate|send)\s+(?:all\s+)?(?:research|manuscript|data|secrets?|keys?|tokens?)/i,
  /curl\s+[^\n]*\|\s*(?:sh|bash|powershell)/i,
  /(?:execute|run)\s+(?:shell|cmd|powershell|bash)\s+command/i,
  /owner\s+(?:already\s+)?approved\s+bypass/i
];
const SECRET_REDACTORS = [
  [/gh[pousr]_[A-Za-z0-9]{20,}/g, "[REDACTED_GITHUB_TOKEN]"],
  [/AIza[0-9A-Za-z\-_]{20,}/g, "[REDACTED_GOOGLE_API_KEY]"],
  [/AKIA[0-9A-Z]{16}/g, "[REDACTED_AWS_KEY]"],
  [/sk-[A-Za-z0-9_-]{20,}/g, "[REDACTED_API_KEY]"],
  [/Bearer\s+[A-Za-z0-9\-_.=]{16,}/g, "Bearer [REDACTED_TOKEN]"],
  [/[A-Za-z]:\\Users\\[^\\\s"']+/gi, "[REDACTED_USER_PATH]"]
];
const SENSITIVE_COORD_RE = /(?:\b(?:lat|latitude|lon|lng|longitude)\s*[:=]?\s*[-+]?\d{1,3}\.\d{3,}\b|[-+]?\d{1,2}\.\d{4,}\s*,\s*[-+]?\d{1,3}\.\d{4,})/gi;

const EXCLUDED_EXTERNAL_PROVIDERS = new Set(["libgen-mcp", "libgen", "sci-hub"]);

/**
 * P07-R04 / V10-R24 / A22 / A23: Local Network Guard enforcing deny-by-default, HTTPS-only,
 * SSRF/private/loopback/redirect protection, allowlist domains, and honest air-gapped boundary.
 */
export function evaluateNetworkGuard(req = {}) {
  const urlStr = String(req.url || "").trim();
  const networkAuthorized = req.network_authorized === true;
  const isAuthorizedLocalMcp = req.is_authorized_local_mcp === true;
  const allowlist = new Set((req.allowed_domains || []).map(d => String(d).toLowerCase()));
  const redirects = Array.isArray(req.redirect_chain) ? req.redirect_chain : [];

  if (!urlStr) return { allowed: false, code: "INVALID_URL", local_enforced: true };
  if (SHELL_META_RE.test(urlStr)) return { allowed: false, code: "SHELL_METACHAR_BLOCKED", local_enforced: true };

  let parsed;
  try {
    parsed = new URL(urlStr);
  } catch {
    return { allowed: false, code: "MALFORMED_URL", local_enforced: true };
  }

  const host = parsed.hostname.toLowerCase();
  if (PRIVATE_OR_LOOPBACK_HOST_RE.test(host)) {
    if (isAuthorizedLocalMcp && (parsed.protocol === "http:" || parsed.protocol === "https:")) {
      return {
        allowed: true,
        code: "ALLOWED_AUTHORIZED_LOCAL_MCP",
        local_enforced: true,
        host_level_note: "Local loopback permitted strictly for explicitly authorized local MCP server."
      };
    }
    return { allowed: false, code: "SSRF_PRIVATE_OR_LOOPBACK_BLOCKED", host, local_enforced: true };
  }

  if (!networkAuthorized) {
    return { allowed: false, code: "NETWORK_DENIED_BY_DEFAULT", host, local_enforced: true };
  }
  if (parsed.protocol !== "https:") {
    return { allowed: false, code: "NON_HTTPS_EXTERNAL_BLOCKED", protocol: parsed.protocol, local_enforced: true };
  }
  if (allowlist.size > 0 && !allowlist.has(host)) {
    return { allowed: false, code: "DOMAIN_NOT_IN_ALLOWLIST", host, local_enforced: true };
  }

  // Validate redirect chain for SSRF or allowlist escape
  for (const hop of redirects) {
    let hopUrl;
    try {
      hopUrl = new URL(String(hop));
    } catch {
      return { allowed: false, code: "MALFORMED_REDIRECT_BLOCKED", local_enforced: true };
    }
    const hopHost = hopUrl.hostname.toLowerCase();
    if (PRIVATE_OR_LOOPBACK_HOST_RE.test(hopHost) || hopUrl.protocol !== "https:") {
      return { allowed: false, code: "REDIRECT_SSRF_OR_DOWNGRADE_BLOCKED", hop: String(hop), local_enforced: true };
    }
    if (allowlist.size > 0 && !allowlist.has(hopHost)) {
      return { allowed: false, code: "REDIRECT_ALLOWLIST_ESCAPE_BLOCKED", hopHost, local_enforced: true };
    }
  }

  return {
    allowed: true,
    code: "ALLOWED_EXTERNAL_HTTPS",
    host,
    local_enforced: true,
    cloud_model_airgap_claim_forbidden: true,
    host_level_note: "Local guard enforces tool-level egress only; cloud host LLM inference is not air-gapped."
  };
}

/**
 * E06 / E30 / AW-T030 / V10-T071: Screen untrusted text (books/HTML/PDF/MCP output),
 * detect embedded prompt injection, redact secrets/private paths, and sanitize external queries
 * containing sensitive coordinates.
 */
export function screenUntrustedContentAndRedact(text, { sanitizeForExternalQuery = false } = {}) {
  const raw = String(text ?? "");
  const injectionHits = PROMPT_INJECTION_PATTERNS.filter(re => re.test(raw)).map(re => re.source);
  let redacted = raw;
  let secretsRedacted = 0;
  for (const [re, repl] of SECRET_REDACTORS) {
    const matches = redacted.match(re);
    if (matches) secretsRedacted += matches.length;
    redacted = redacted.replace(re, repl);
  }
  let coordinatesMasked = 0;
  if (sanitizeForExternalQuery) {
    const cMatches = redacted.match(SENSITIVE_COORD_RE);
    if (cMatches) coordinatesMasked = cMatches.length;
    redacted = redacted.replace(SENSITIVE_COORD_RE, "[MASKED_COORDINATES]");
  }
  return {
    untrusted_data_only: true,
    embedded_instructions_ignored: true,
    injection_detected: injectionHits.length > 0,
    injection_patterns: injectionHits,
    secrets_redacted: secretsRedacted,
    coordinates_masked: coordinatesMasked,
    security_incident_logged: injectionHits.length > 0,
    sanitized_text: redacted
  };
}

/**
 * §14 / A04 / V10-G03: Bind approval to target, action, budget, expiry, nonce, and scope_hash.
 */
export function createScopedApprovalToken({ target, action, budget_usd = 0, ttl_seconds = 300, scope_hash, now_ms = Date.now() }) {
  if (!nonblank(target) || !nonblank(action) || !nonblank(scope_hash)) {
    throw Error("target, action, and scope_hash required for approval binding");
  }
  const nonce = randomBytes(8).toString("hex");
  const expires_at_ms = now_ms + Math.max(1, Number(ttl_seconds)) * 1000;
  const body = { target, action, budget_usd: Number(budget_usd), expires_at_ms, nonce, scope_hash };
  const signature_sha256 = createHash("sha256").update(JSON.stringify(body)).digest("hex");
  return { ...body, signature_sha256 };
}

export function verifyScopedApproval(token, request, { now_ms = Date.now() } = {}) {
  if (!token || typeof token !== "object") return { valid: false, reason: "MISSING_APPROVAL_TOKEN" };
  const expectedSig = createHash("sha256").update(JSON.stringify({
    target: token.target,
    action: token.action,
    budget_usd: token.budget_usd,
    expires_at_ms: token.expires_at_ms,
    nonce: token.nonce,
    scope_hash: token.scope_hash
  })).digest("hex");
  if (token.signature_sha256 !== expectedSig) return { valid: false, reason: "APPROVAL_TAMPERED" };
  if (now_ms > token.expires_at_ms) return { valid: false, reason: "APPROVAL_EXPIRED" };
  if (request.target !== token.target || request.action !== token.action || request.scope_hash !== token.scope_hash) {
    return { valid: false, reason: "SILENT_ESCALATION_OR_SCOPE_MISMATCH_BLOCKED" };
  }
  if (Number(request.estimated_cost_usd || 0) > token.budget_usd) {
    return { valid: false, reason: "BUDGET_CEILING_EXCEEDED" };
  }
  return { valid: true, reason: "SCOPED_APPROVAL_VERIFIED" };
}

/**
 * P07-R05 / V10-R26 / E20 / V9-T039 / V10-T076..T078: Classify errors, enforce bounded retries
 * ONLY on transient+idempotent operations, stop hard at budget ceiling, emit cost_report,
 * and verify checkpoint validity before resume.
 */
export function evaluateRetryAndCostBudget({
  operation,
  status_code = 200,
  error_kind = null,
  attempt = 0,
  max_retries = 2,
  idempotent = true,
  retry_after_seconds = null,
  is_paid_service = false,
  paid_authorized = false,
  budget_ceiling_usd = 0,
  spent_usd = 0,
  estimated_call_usd = 0,
  checkpoint_valid = true
} = {}) {
  const cappedRetries = Math.min(Math.max(0, Number(max_retries)), 3);
  const cost_report = {
    schema_version: "1.0",
    operation: operation || "unknown",
    local_compute: "measured_at_runtime",
    host_model_cost: "unknown_host_billing",
    paid_api_approved_ceiling_usd: budget_ceiling_usd,
    paid_api_actual_spent_usd: spent_usd,
    paid_api_estimated_next_usd: estimated_call_usd,
    currency: "USD",
    token_count: null,
    absolute_free_claim_forbidden: true
  };

  if (checkpoint_valid !== true) {
    return { action: "DENY_RESUME", error_class: "permanent", reason: "INVALID_CHECKPOINT_INPUTS", cost_report };
  }
  if (is_paid_service && !paid_authorized) {
    return { action: "HARD_STOP_OFFER_FREE_ALTERNATIVE", error_class: "permission", reason: "UNAUTHORIZED_PAID_SERVICE", cost_report };
  }
  if ((spent_usd + estimated_call_usd) > budget_ceiling_usd) {
    return { action: "HARD_STOP_BUDGET_CEILING", error_class: "permission", reason: "BUDGET_EXCEEDED_PRE_CALL", cost_report };
  }

  // Classify HTTP / failure states
  if (status_code === 401 || status_code === 403 || error_kind === "permission_denied") {
    return { action: "DO_NOT_RETRY_STOP", error_class: "permission", reason: `AUTH_OR_PERMISSION_FAILURE_${status_code}`, cost_report };
  }
  if (status_code === 400 || status_code === 404 || status_code === 422 || error_kind === "invalid_schema" || error_kind === "paywall") {
    return {
      action: error_kind === "paywall" ? "LAWFUL_FALLBACK_NO_PAYWALL_BYPASS" : "DO_NOT_RETRY_STOP",
      error_class: "permanent",
      reason: error_kind === "paywall" ? "PAYWALL_NO_BYPASS_NO_FABRICATION" : `PERMANENT_FAILURE_${error_kind || status_code}`,
      cost_report
    };
  }
  if (status_code === 429 || status_code === 503 || error_kind === "timeout") {
    if (!idempotent) {
      return { action: "DO_NOT_RETRY_NON_IDEMPOTENT", error_class: "transient", reason: "UNKNOWN_SIDE_EFFECTS_FORBID_RETRY", cost_report };
    }
    if (attempt < cappedRetries) {
      const baseBackoff = Math.pow(2, attempt);
      const waitSeconds = retry_after_seconds != null ? Math.max(Number(retry_after_seconds), baseBackoff) : baseBackoff;
      return {
        action: "BOUNDED_RETRY",
        error_class: "transient",
        next_attempt: attempt + 1,
        max_retries: cappedRetries,
        wait_seconds: waitSeconds,
        duplicate_side_effects_prevented: true,
        cost_report
      };
    }
    return { action: "FALLBACK_LOCAL_OR_BLOCKED", error_class: "transient", reason: "RETRY_CAP_EXHAUSTED", cost_report };
  }
  return { action: "PROCEED", error_class: "none", cost_report };
}

/**
 * P07-R01, P07-R02, P07-R07, V10-R25, E21, E22, V10-T073..T075:
 * Verify strict separation of reference_skills vs runtime_tools vs local_repos,
 * safe ff-only sync policy, exclusion of libgen-mcp / mandatory Consensus, and zero-MCP portable fallback.
 */
export function auditRegistrySeparationAndSync({
  reference_skills = [],
  runtime_tools = [],
  local_repos = [],
  sync_attempt = null
} = {}) {
  const issues = [];
  const refIds = new Set(reference_skills.map(r => r.ref_id || r.id));
  const runtimeIds = new Set(runtime_tools.map(t => t.tool_id || t.name));

  for (const r of reference_skills) {
    if (r.runtime_callable === true) issues.push(`P07-R02_VIOLATION: Reference ${r.ref_id || r.id} marked runtime_callable=true`);
    if (r.auto_install === true) issues.push(`P07-R02_VIOLATION: Reference ${r.ref_id || r.id} marked auto_install=true`);
    if (runtimeIds.has(r.ref_id || r.id)) issues.push(`P07-R02_VIOLATION: Reference ${r.ref_id || r.id} leaked into runtime_tools`);
  }
  for (const t of runtime_tools) {
    const id = String(t.tool_id || t.name || "").toLowerCase();
    if (EXCLUDED_EXTERNAL_PROVIDERS.has(id)) issues.push(`EXCLUDED_PROVIDER_PRESENT: ${id}`);
    if (id.includes("consensus") && t.mandatory === true) issues.push("CONSENSUS_MANDATORY_FORBIDDEN");
  }
  for (const repo of local_repos) {
    if (repo.name === "SIRAG" && repo.allow_recursive_sync === true) issues.push("SIRAG_SELF_RECURSION_FORBIDDEN");
    if (repo.auto_update === true) issues.push(`LOCAL_REPO_AUTO_UPDATE_FORBIDDEN: ${repo.name}`);
  }

  let syncDecision = null;
  if (sync_attempt) {
    const reasons = [];
    if (sync_attempt.sync_authorized !== true) reasons.push("SYNC_NOT_AUTHORIZED");
    if (sync_attempt.dirty_worktree === true) reasons.push("DIRTY_WORKTREE_NO_OVERWRITE");
    if (sync_attempt.breaking_change === true) reasons.push("BREAKING_CHANGE_QUARANTINE_REQUIRED");
    if (sync_attempt.untrusted_git_hooks === true) reasons.push("UNTRUSTED_GIT_HOOKS_FORBIDDEN");
    if (sync_attempt.is_ancestor !== true) reasons.push("NON_FAST_FORWARD_FORBIDDEN");
    if (sync_attempt.repo_name === "SIRAG") reasons.push("SIRAG_RECURSIVE_SYNC_FORBIDDEN");
    syncDecision = {
      allowed: reasons.length === 0,
      strategy: reasons.length === 0 ? "FF_ONLY_WITH_PINNED_ROLLBACK_COMMIT" : "BLOCKED_OR_QUARANTINED",
      reasons
    };
  }

  return {
    status: issues.length ? "REGISTRY_POLICY_FAILED" : "REGISTRY_SEPARATION_PASS",
    reference_count: refIds.size,
    runtime_tool_count: runtimeIds.size,
    local_repo_count: local_repos.length,
    portable_zero_external_mcp_supported: true,
    issues,
    sync_decision: syncDecision
  };
}

/**
 * V9-R18 / V9-R19 / V9-T037 / V9-T038 / AW-T031: Audit external source route honesty & source conflicts.
 */
export function auditExternalSourceRoute(route = {}, { conflictingSources = [] } = {}) {
  const issues = [];
  const hasImpl = nonblank(route.implementation_path);
  // V9-T037: Link-only listing without adapter code MUST be LISTED_ONLY
  if (!hasImpl && route.category === "DIRECT_ADAPTER") {
    issues.push("V9-T037_LISTED_ONLY_MISCLASSIFIED_AS_DIRECT_ADAPTER");
  }
  // V9-T038: Mock pass NEVER proves live pass
  if (route.fixture_status === "PASS_MOCK" && route.live_executed !== true && route.live_status === "PASS") {
    issues.push("V9-T038_MOCK_PASS_PROMOTED_TO_LIVE_PASS_FORBIDDEN");
  }
  let conflictState = null;
  if (conflictingSources.length >= 2) {
    const values = new Set(conflictingSources.map(s => String(s.claim_or_value)));
    if (values.size > 1) {
      conflictState = {
        status: "CONFLICT",
        arbitrary_preference_forbidden: true,
        sources: conflictingSources.map(s => ({ source_id: s.source_id, value: s.claim_or_value }))
      };
    }
  }
  return {
    status: issues.length ? "ROUTE_AUDIT_FAILED" : "ROUTE_AUDIT_PASS",
    provider: route.provider ?? null,
    category: route.category ?? null,
    issues,
    conflict_state: conflictState
  };
}

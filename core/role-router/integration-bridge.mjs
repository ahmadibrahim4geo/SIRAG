/**
 * SIRAG Unified Integration Bridge — Reuses Existing Skill Control Plane & Activation Ledger.
 *
 * Strictly distinguishes:
 *  - instruction_file (61 internal skills/<id>/SKILL.md)
 *  - executable_tool (3 runnable local integrations: literature-review-assistant,
 *    compatibility-checks, repository-discovery)
 *  - reference_only (13 external/descriptor directories + registry.json candidates;
 *    NEVER auto-executed!)
 *
 * Binds `literature-review-assistant` to the `data_and_evidence_gate` stage of `Research`
 * mode AFTER `plan_approval` when literature is within scope, preserving 100% standalone
 * invocation of LRA and emitting honest `BLOCKED_EXTERNAL` receipts (never phantom success)
 * when LRA is unavailable or network permission is withheld.
 */
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

import { auditActivationCompleteness } from "./skill-control-plane.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = path.resolve(HERE, "..", "..");
const MAP_PATH = path.join(HERE, "skill-integration-map.json");

function sha256Json(value) {
  return createHash("sha256").update(JSON.stringify(value)).digest("hex");
}

export function loadSkillIntegrationMap() {
  return JSON.parse(readFileSync(MAP_PATH, "utf8"));
}

/**
 * Inspect the canonical inventory of all 61 internal skills + 16 integrations
 * with live disk-availability status for executable integrations.
 */
export function inspectSkillAndIntegrationInventory({ repo_root = REPO_ROOT } = {}) {
  const map = loadSkillIntegrationMap();
  const integrations = map.integrations.map(entry => {
    if (entry.artifact_kind === "executable_tool") {
      const absEntry = path.resolve(repo_root, entry.entrypoint);
      const available = existsSync(absEntry);
      return {
        ...entry,
        runtime_status: available ? "AVAILABLE" : "UNAVAILABLE_ON_HOST",
      };
    }
    return {
      ...entry,
      runtime_status: "REFERENCE_ONLY_NOT_EXECUTABLE",
    };
  });

  return {
    schema_version: map.schema_version,
    counts: map.counts,
    artifact_kind_definitions: map.artifact_kind_definitions,
    internal_skills: map.internal_skills,
    integrations,
  };
}

/**
 * Resolve which stage integrations are bound for a Research handoff after Plan approval.
 * Strictly excludes all `reference_only` integrations from execution.
 */
export function resolveResearchStageIntegrations(blueprint, options = {}) {
  const map = loadSkillIntegrationMap();
  const policy = blueprint?.data_strategy?.policy || "local_only";
  const includeLiterature = options.include_literature !== false && policy !== "none";
  const lraMeta = map.integrations.find(x => x.id === "literature-review-assistant");
  const preflightMeta = map.integrations.find(x => x.id === "compatibility-checks");
  const repoDiscMeta = map.integrations.find(x => x.id === "repository-discovery");

  const bindings = [];
  if (includeLiterature && lraMeta) {
    bindings.push({
      stage_id: "data_and_evidence_gate",
      integration_id: lraMeta.id,
      artifact_kind: lraMeta.artifact_kind,
      entrypoint: lraMeta.entrypoint,
      requires_prior_stage: "plan_approval",
      in_scope: true,
      network_policy: blueprint?.data_strategy?.network_approved === true ? "ALLOW" : "DENY",
      standalone_preserved: true,
      auto_execute: false,
    });
  }
  if (options.include_compatibility_preflight !== false && preflightMeta) {
    bindings.push({
      stage_id: "data_and_evidence_gate",
      integration_id: preflightMeta.id,
      artifact_kind: preflightMeta.artifact_kind,
      entrypoint: preflightMeta.entrypoint,
      requires_prior_stage: "plan_approval",
      in_scope: true,
      network_policy: "DENY",
      auto_execute: false,
    });
  }
  if (options.include_repository_discovery === true && repoDiscMeta) {
    bindings.push({
      stage_id: "data_and_evidence_gate",
      integration_id: repoDiscMeta.id,
      artifact_kind: repoDiscMeta.artifact_kind,
      entrypoint: repoDiscMeta.entrypoint,
      requires_prior_stage: "plan_approval",
      in_scope: true,
      network_policy: "DENY",
      auto_execute: false,
    });
  }

  return {
    schema_version: "1.0",
    literature_in_scope: includeLiterature,
    bound_executable_integrations: bindings,
    excluded_reference_only_ids: map.integrations.filter(x => x.artifact_kind === "reference_only").map(x => x.id),
    reference_auto_execution_forbidden: true,
  };
}

/**
 * Guard: explicitly block any attempt to auto-execute a `reference_only` integration.
 */
export function assertExecutableIntegration(integrationId) {
  const map = loadSkillIntegrationMap();
  const entry = map.integrations.find(x => x.id === integrationId);
  if (!entry) {
    throw Error(`Unknown integration id: ${integrationId}`);
  }
  if (entry.artifact_kind !== "executable_tool") {
    throw Error(`REFERENCE_ONLY_EXECUTION_FORBIDDEN: Integration '${integrationId}' is classified as '${entry.artifact_kind}' and must never be auto-executed.`);
  }
  return entry;
}

/**
 * Execute the `data_and_evidence_gate` literature stage inside `Research` mode via
 * `integrations/literature-review-assistant` AFTER `plan_approval`.
 *
 * Reuses `handoff.activation_ledger` directly (no parallel ledger) and returns a
 * standard Activation Ledger receipt (`EXECUTED_PASS` | `SKIPPED_BY_USER` | `BLOCKED_EXTERNAL`)
 * plus raw LRA output and accountability trace.
 */
export async function executeResearchLiteratureWithLra(handoff, request = {}, runtimeOptions = {}) {
  if (!handoff || handoff.target_mode !== "research" || !handoff.approved_blueprint_sha256 || !handoff.activation_ledger) {
    throw Error("Approved Research handoff with activation_ledger required before running literature stage");
  }
  const hasPlanReceipt = Array.isArray(handoff.initial_receipts)
    && handoff.initial_receipts.some(r => r.stage_id === "plan_approval" && r.status === "EXECUTED_PASS");
  if (!hasPlanReceipt) {
    throw Error("plan_approval EXECUTED_PASS receipt required before executing data_and_evidence_gate");
  }

  const ledger = handoff.activation_ledger;
  const stageId = "data_and_evidence_gate";
  const baseReceiptFields = {
    stage_id: stageId,
    ledger_sha256: ledger.ledger_sha256,
    mode_id: ledger.mode_id,
    integration_id: "literature-review-assistant",
    artifact_kind: "executable_tool",
  };

  // Explicit user skip (out of scope)
  if (request.skip_by_user === true || handoff.stage_integrations?.literature_in_scope === false) {
    const receipt = {
      ...baseReceiptFields,
      status: "SKIPPED_BY_USER",
      decision_id: request.decision_id || "USER_EXCLUDED_LITERATURE_STAGE",
      reason: request.reason || "Literature stage excluded from approved blueprint scope",
    };
    return { status: "SKIPPED_BY_USER", selected: ["literature-review-assistant"], loaded: [], executed: [], receipt, lra_output: null };
  }

  // Verify real availability of LRA on disk — NEVER emit phantom success if unavailable!
  const lraRoot = runtimeOptions.lra_root
    ? path.resolve(runtimeOptions.lra_root)
    : path.join(REPO_ROOT, "integrations", "literature-review-assistant");
  const lraCliPath = path.join(lraRoot, "scripts", "lra.mjs");
  const lraDiscoveryPath = path.join(lraRoot, "scripts", "discovery.mjs");

  if (!existsSync(lraCliPath) || !existsSync(lraDiscoveryPath)) {
    const receipt = {
      ...baseReceiptFields,
      status: "BLOCKED_EXTERNAL",
      reason: `literature-review-assistant runtime unavailable at ${lraRoot}`,
      remedy: "Install or restore integrations/literature-review-assistant, or run SIRAG core local literature tools explicitly.",
      impact: "SUBSTANTIVE",
    };
    return {
      status: "BLOCKED_EXTERNAL",
      selected: ["literature-review-assistant"],
      loaded: [],
      executed: [],
      receipt,
      lra_output: null,
    };
  }

  const mode = String(request.action || "local_inventory");

  // 1) Local offline review of authorized folder (ZERO network calls)
  if (mode === "local_inventory") {
    const folderRaw = typeof request.folder === "string" && request.folder.trim() ? path.resolve(request.folder) : null;
    const folder = folderRaw && existsSync(folderRaw) ? realpathSync(folderRaw) : folderRaw;
    if (!folder || request.read_authorized !== true) {
      const receipt = {
        ...baseReceiptFields,
        status: "BLOCKED_EXTERNAL",
        reason: "Explicit local folder path and read_authorized=true required for offline LRA inventory.",
        remedy: "Supply an authorized absolute local folder path with read_authorized=true.",
        impact: "SUBSTANTIVE",
      };
      return { status: "BLOCKED_EXTERNAL", selected: ["literature-review-assistant"], loaded: [lraCliPath], executed: [], receipt, lra_output: null };
    }

    const payload = {
      contract: {
        source_policy: "PROVIDED_ONLY",
        network_policy: "DENY",
        mode: "EXECUTE_LOCAL",
        permissions: { read: true, extract: request.include_text === true },
        source_root: folder,
      },
      spec: {
        root: folder,
        custody_id: request.custody_id || `sirag-blueprint-${handoff.approved_blueprint_sha256.slice(0, 12)}`,
        include_text: request.include_text === true,
      },
    };

    const tmpDir = realpathSync(mkdtempSync(path.join(os.tmpdir(), "sirag-lra-bridge-")));
    const inputPath = path.join(tmpDir, "inventory-input.json");
    try {
      writeFileSync(inputPath, JSON.stringify(payload), "utf8");
      const proc = spawnSync(process.execPath, [lraCliPath, "inventory", inputPath], {
        encoding: "utf8",
        timeout: 55_000,
        windowsHide: true,
      });
      if (proc.error || proc.status !== 0 || !proc.stdout?.trim()) {
        const receipt = {
          ...baseReceiptFields,
          status: "BLOCKED_EXTERNAL",
          reason: `LRA local inventory failed: ${(proc.stderr || proc.error?.message || "no output").trim().slice(0, 300)}`,
          remedy: "Verify Python runtime and authorized local folder readability.",
          impact: "SUBSTANTIVE",
        };
        return { status: "BLOCKED_EXTERNAL", selected: ["literature-review-assistant"], loaded: [lraCliPath], executed: [], receipt, lra_output: null };
      }
      const lraOut = JSON.parse(proc.stdout);
      if (lraOut.status === "BLOCKED_EXTERNAL") {
        const receipt = {
          ...baseReceiptFields,
          status: "BLOCKED_EXTERNAL",
          reason: lraOut.reason || "LRA reported BLOCKED_EXTERNAL during local inventory",
          remedy: "Ensure Python and the authorized local folder are accessible on this host.",
          impact: "SUBSTANTIVE",
        };
        return { status: "BLOCKED_EXTERNAL", selected: ["literature-review-assistant"], loaded: [lraCliPath], executed: [], receipt, lra_output: lraOut };
      }
      const outHash = sha256Json(lraOut);
      const receipt = {
        ...baseReceiptFields,
        status: "EXECUTED_PASS",
        tool_receipt_id: `lra:inventory:${outHash.slice(0, 12)}`,
        artifact_sha256: outHash,
        evidence_ref: `lra:local_inventory:${folder}`,
      };
      return {
        status: "EXECUTED_PASS",
        selected: ["literature-review-assistant"],
        loaded: [lraCliPath],
        executed: ["lra:inventory (offline PROVIDED_ONLY / network DENY)"],
        receipt,
        lra_output: lraOut,
      };
    } finally {
      rmSync(tmpDir, { recursive: true, force: true });
    }
  }

  // 2) External public discovery via LRA (strictly gated on blueprint + per-request network approval!)
  if (mode === "external_search") {
    const blueprintNetApproved = handoff.data_strategy?.network_approved === true;
    const reqNetApproved = request.network_approved === true && request.query_contains_private_data === false;
    const providerId = String(request.provider_id || "crossref");
    const query = typeof request.query === "string" ? request.query.trim() : "";

    if (!blueprintNetApproved || !reqNetApproved || !query) {
      const receipt = {
        ...baseReceiptFields,
        status: "BLOCKED_EXTERNAL",
        reason: "External search blocked: requires blueprint network_approved=true, request network_approved=true, query_contains_private_data=false, and an explicit public query.",
        remedy: "Approve network policy in the Plan blueprint and supply an explicit non-private public query, or switch to offline local_inventory.",
        impact: "SUBSTANTIVE",
      };
      return {
        status: "BLOCKED_EXTERNAL",
        selected: ["literature-review-assistant"],
        loaded: [lraDiscoveryPath],
        executed: [],
        network_calls_made: 0,
        receipt,
        lra_output: null,
      };
    }

    const discoveryMod = await import(pathToFileURL(lraDiscoveryPath).href);
    const [plan] = discoveryMod.planSearch({
      query,
      language: request.language || "en",
      provider_ids: [providerId],
      limit: request.limit ?? 10,
      max_pages: request.max_pages ?? 1,
      filters: request.filters ?? {},
      protocol_sha256: handoff.approved_blueprint_sha256,
    });
    const lraContract = {
      source_policy: "PUBLIC_DISCOVERY",
      network_policy: "ALLOW",
      mode: "EXECUTE_AUTHORIZED_REMOTE",
      permissions: { public_discovery: true, send_query: true },
      public_query: query,
      query_contains_private_data: false,
      approved_providers: [providerId],
    };

    const run = await discoveryMod.discover(plan, lraContract, {
      fetcher: runtimeOptions.fetcher ?? fetch,
      wait: runtimeOptions.wait ?? (async () => {}),
      now: runtimeOptions.now ?? Date.now,
    });

    if (run.status === "BLOCKED_EXTERNAL") {
      const receipt = {
        ...baseReceiptFields,
        status: "BLOCKED_EXTERNAL",
        reason: run.failure_reason || run.reason || "LRA external discovery blocked or provider failed",
        remedy: "Verify provider connectivity/rate-limits or supply authorized RIS/BibTeX exports.",
        impact: "SUBSTANTIVE",
      };
      return { status: "BLOCKED_EXTERNAL", selected: ["literature-review-assistant"], loaded: [lraDiscoveryPath], executed: [`lra:discover(${providerId})`], receipt, lra_output: run };
    }

    const outHash = sha256Json(run);
    const receipt = {
      ...baseReceiptFields,
      status: "EXECUTED_PASS",
      tool_receipt_id: `lra:discover:${plan.search_id.slice(0, 18)}`,
      artifact_sha256: outHash,
      evidence_ref: `lra:discover:${providerId}:${plan.request_digest.slice(0, 12)}`,
    };
    return {
      status: "EXECUTED_PASS",
      selected: ["literature-review-assistant"],
      loaded: [lraDiscoveryPath],
      executed: [`lra:discover(${providerId}, ${run.records.length} candidates)`],
      receipt,
      lra_output: run,
    };
  }

  throw Error(`UNSUPPORTED_ACTION: ${mode}`);
}

/**
 * Execute the real local `integrations/compatibility-checks/preflight.mjs` tool through
 * the same control plane, guaranteeing `REFERENCE_ONLY` entries never auto-execute.
 */
export async function executeCompatibilityPreflight(record, review = {}, { preflight_path = null } = {}) {
  const targetPath = preflight_path || path.join(REPO_ROOT, "integrations", "compatibility-checks", "preflight.mjs");
  if (!existsSync(targetPath)) {
    return { status: "BLOCKED_EXTERNAL", reason: `compatibility-checks unavailable at ${targetPath}`, remedy: "Restore integrations/compatibility-checks/preflight.mjs." };
  }
  const mod = await import(pathToFileURL(targetPath).href);
  const result = mod.integrationPreflight(record, review);
  return {
    status: "EXECUTED_PASS",
    integration_id: "compatibility-checks",
    artifact_kind: "executable_tool",
    artifact_sha256: sha256Json(result),
    result,
  };
}

/**
 * Execute the real local `integrations/repository-discovery/resolve.mjs` tool (read-only catalog search).
 */
export async function executeRepositoryCatalogDiscovery(query, { registry_path = null, resolve_path = null } = {}) {
  const targetResolve = resolve_path || path.join(REPO_ROOT, "integrations", "repository-discovery", "resolve.mjs");
  const targetReg = registry_path || path.join(REPO_ROOT, "integrations", "registry.json");
  if (!existsSync(targetResolve) || !existsSync(targetReg)) {
    return { status: "BLOCKED_EXTERNAL", reason: "repository-discovery or integrations/registry.json unavailable on host", remedy: "Restore integrations/repository-discovery/resolve.mjs and registry.json." };
  }
  const mod = await import(pathToFileURL(targetResolve).href);
  const registry = JSON.parse(readFileSync(targetReg, "utf8"));
  const matches = mod.findCandidates(registry, String(query || ""));
  const out = {
    query: String(query || ""),
    total_registry_entries: registry.length,
    matched_count: matches.length,
    matches: matches.slice(0, 25).map(m => ({
      id: m.id,
      canonical_url: m.canonical_url,
      license: m.license ?? null,
      integration_mode: m.integration_mode ?? "REFERENCE_ONLY",
      auto_execute: false,
    })),
  };
  return {
    status: "EXECUTED_PASS",
    integration_id: "repository-discovery",
    artifact_kind: "executable_tool",
    artifact_sha256: sha256Json(out),
    result: out,
  };
}

/**
 * Build the transparent 4-column accountability table directly from the existing
 * Activation Ledger and `auditActivationCompleteness` (zero parallel tracking).
 */
export function buildExecutionAccountabilityReport(ledger, receipts = []) {
  const audit = auditActivationCompleteness(ledger, receipts);
  const byStage = new Map(receipts.filter(r => r?.stage_id).map(r => [r.stage_id, r]));
  const rows = ledger.required_stages.map(st => {
    const rec = byStage.get(st.stage_id) || null;
    const executed = rec?.status === "EXECUTED_PASS";
    return {
      stage_id: st.stage_id,
      selected: st.title,
      loaded: rec?.integration_id || (executed ? "sirag_core" : "not_loaded"),
      actually_executed: executed ? (rec.evidence_ref || rec.tool_receipt_id || "EXECUTED_PASS") : "NO",
      remaining_and_why: executed
        ? "Completed with verifiable receipt"
        : rec?.status === "SKIPPED_BY_USER"
          ? `Skipped by user (${rec.reason || rec.decision_id})`
          : rec?.status === "BLOCKED_EXTERNAL"
            ? `Blocked: ${rec.reason} | Remedy: ${rec.remedy}`
            : "Pending execution (not yet run)",
    };
  });
  return {
    schema_version: "1.0",
    ledger_sha256: ledger.ledger_sha256,
    completeness_status: audit.status,
    audit,
    rows,
  };
}

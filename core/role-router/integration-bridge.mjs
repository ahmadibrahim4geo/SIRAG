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

import { INTERACTION_MODES_REGISTRY, auditActivationCompleteness } from "./skill-control-plane.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = path.resolve(HERE, "..", "..");
const MAP_PATH = path.join(HERE, "skill-integration-map.json");
const LRA_ROOT = path.join(REPO_ROOT, "integrations", "literature-review-assistant");

function sha256Json(value) {
  return createHash("sha256").update(JSON.stringify(value)).digest("hex");
}

export async function runLiteratureTheme(spec, lraRoot = LRA_ROOT, delivery, dependencies) {
  const entrypoint = path.join(lraRoot, "scripts", "research-package.mjs");
  if (!existsSync(entrypoint)) return { status: "BLOCKED_EXTERNAL", reason: "LRA evidence runtime is unavailable" };
  const { completeLiteratureTheme } = await import(pathToFileURL(entrypoint).href);
  return completeLiteratureTheme(spec, delivery, dependencies);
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

  const localModules = (map.local_executable_modules || []).map(entry => {
    const absEntry = path.resolve(repo_root, entry.entrypoint);
    const available = existsSync(absEntry);
    return {
      ...entry,
      runtime_status: available ? "AVAILABLE" : "UNAVAILABLE_ON_HOST",
    };
  });

  return {
    schema_version: map.schema_version,
    counts: map.counts,
    artifact_kind_definitions: map.artifact_kind_definitions,
    internal_skills: map.internal_skills,
    integrations,
    local_executable_modules: localModules,
  };
}

/**
 * Resolve all executable integrations and local executable modules bound to any of the
 * 7 canonical SIRAG interaction modes (`research`, `plan`, `mix`, `quick`, `guided`,
 * `expert`, `delegated`), directly keyed to `INTERACTION_MODES_REGISTRY[modeId].required_stages`.
 * Strictly excludes all 13 `reference_only` integrations from auto-execution.
 */
export function resolveModeStageExecutables(modeId, options = {}) {
  const key = String(modeId || "").toLowerCase();
  const modeSpec = INTERACTION_MODES_REGISTRY[key];
  if (!modeSpec) {
    throw Error(`UNKNOWN_INTERACTION_MODE: ${modeId}`);
  }
  const repoRoot = options.repo_root || REPO_ROOT;
  const inv = inspectSkillAndIntegrationInventory({ repo_root: repoRoot });
  const networkApproved = options.network_approved === true;
  const ownerOptIn = options.owner_opt_in === true;

  const execIntegrations = inv.integrations.filter(x => x.artifact_kind === "executable_tool" && Array.isArray(x.modes) && x.modes.includes(key));
  const localMods = inv.local_executable_modules.filter(x => Array.isArray(x.modes) && x.modes.includes(key));

  const stageBindings = modeSpec.required_stages.map(st => {
    const boundIntegrations = execIntegrations
      .filter(x => !x.stage_id || x.stage_id === st.stage_id || key !== "research")
      .map(x => ({
        id: x.id,
        artifact_kind: x.artifact_kind,
        entrypoint: x.entrypoint,
        runtime_status: x.runtime_status,
        network_policy: x.id === "literature-review-assistant" ? (networkApproved ? "ALLOW" : "DENY") : "DENY",
        auto_execute: false,
      }));
    const boundLocalModules = localMods
      .filter(m => Array.isArray(m.stages) && m.stages.includes(st.stage_id))
      .map(m => ({
        id: m.id,
        artifact_kind: m.artifact_kind,
        entrypoint: m.entrypoint,
        runtime_status: m.runtime_status,
        network_policy: m.network_policy === "OPT_IN" ? (networkApproved ? "ALLOW" : "DENY") : "DENY",
        requires_explicit_owner_opt_in: m.requires_explicit_owner_opt_in === true,
        owner_opt_in_granted: m.requires_explicit_owner_opt_in === true ? ownerOptIn : null,
        auto_execute: false,
      }));
    return {
      stage_id: st.stage_id,
      title: st.title,
      executable_integrations: boundIntegrations,
      local_executable_modules: boundLocalModules,
    };
  });

  return {
    schema_version: "1.0",
    mode_id: key,
    canonical_name: modeSpec.canonical_name,
    stage_bindings: stageBindings,
    excluded_reference_only_ids: inv.integrations.filter(x => x.artifact_kind === "reference_only").map(x => x.id),
    reference_auto_execution_forbidden: true,
  };
}

/**
 * Execute a registered local executable module/adapter (e.g. `local-ocr-router`,
 * `ecmwf-climate-eo-suite`, `citation-verification-and-prisma-suite`, or opt-in
 * `owner-project-file-validators`) bound to an existing Activation Ledger stage,
 * emitting a standard Activation Ledger receipt (`EXECUTED_PASS` | `BLOCKED_EXTERNAL` | `SKIPPED_BY_USER`).
 */
export function executeLocalAdapterStage(ledger, request = {}, runtimeOptions = {}) {
  if (!ledger || !ledger.ledger_sha256 || !ledger.mode_id) {
    throw Error("Valid Activation Ledger required before executing local adapter stage");
  }
  const moduleId = String(request.module_id || "");
  const stageId = String(request.stage_id || "");
  const action = String(request.action || "probe");
  const repoRoot = runtimeOptions.repo_root ? path.resolve(runtimeOptions.repo_root) : REPO_ROOT;
  const map = loadSkillIntegrationMap();

  // Never allow reference_only integration IDs through this executor
  const refMatch = map.integrations.find(x => x.id === moduleId && x.artifact_kind === "reference_only");
  if (refMatch) {
    throw Error(`REFERENCE_ONLY_EXECUTION_FORBIDDEN: '${moduleId}' is reference_only and cannot be executed.`);
  }

  const modMeta = (map.local_executable_modules || []).find(m => m.id === moduleId);
  if (!modMeta) {
    throw Error(`UNKNOWN_LOCAL_MODULE: ${moduleId}`);
  }

  const baseReceipt = {
    stage_id: stageId || modMeta.stages[0],
    ledger_sha256: ledger.ledger_sha256,
    mode_id: ledger.mode_id,
    integration_id: moduleId,
    artifact_kind: "executable_tool",
  };

  if (request.skip_by_user === true) {
    return {
      status: "SKIPPED_BY_USER",
      receipt: { ...baseReceipt, status: "SKIPPED_BY_USER", decision_id: request.decision_id || "USER_SKIPPED_ADAPTER", reason: request.reason || "Skipped by user" },
      output: null,
    };
  }

  const absEntry = path.resolve(repoRoot, modMeta.entrypoint);
  if (!existsSync(absEntry)) {
    return {
      status: "BLOCKED_EXTERNAL",
      receipt: {
        ...baseReceipt,
        status: "BLOCKED_EXTERNAL",
        reason: `Local module entrypoint unavailable at ${absEntry}`,
        remedy: `Restore ${modMeta.entrypoint} before executing ${moduleId}.`,
        impact: "SUBSTANTIVE",
      },
      output: null,
    };
  }

  if (modMeta.requires_explicit_owner_opt_in === true && request.owner_opt_in !== true) {
    return {
      status: "BLOCKED_EXTERNAL",
      receipt: {
        ...baseReceipt,
        status: "BLOCKED_EXTERNAL",
        reason: `Explicit owner_opt_in=true required before running ${moduleId}.`,
        remedy: "Obtain explicit researcher/owner opt-in before invoking non-invasive file-exchange validators.",
        impact: "SUBSTANTIVE",
      },
      output: null,
    };
  }

  const pyExe = runtimeOptions.python_exe || (process.platform === "win32" ? "python" : "python3");

  if (moduleId === "local-ocr-router" && action === "probe") {
    const code = "import json; from adapters.ocr.ocr_router import list_available_ocr_engines; print(json.dumps(list_available_ocr_engines()))";
    const proc = spawnSync(pyExe, ["-c", code], { cwd: repoRoot, encoding: "utf8", timeout: 30_000, windowsHide: true });
    if (proc.error || proc.status !== 0 || !proc.stdout?.trim()) {
      return {
        status: "BLOCKED_EXTERNAL",
        receipt: { ...baseReceipt, status: "BLOCKED_EXTERNAL", reason: `OCR router probe failed: ${(proc.stderr || proc.error?.message || "no output").trim().slice(0, 240)}`, remedy: "Verify Python and adapters/ocr/ocr_router.py.", impact: "SUBSTANTIVE" },
        output: null,
      };
    }
    const out = JSON.parse(proc.stdout);
    const digest = sha256Json(out);
    return {
      status: "EXECUTED_PASS",
      receipt: { ...baseReceipt, status: "EXECUTED_PASS", tool_receipt_id: `ocr_probe:${digest.slice(0, 12)}`, artifact_sha256: digest, evidence_ref: `local-ocr-router:probe:ready=${out.engines_ready?.length ?? 0}` },
      output: out,
    };
  }

  if (moduleId === "ecmwf-climate-eo-suite" && (action === "list_products" || action === "search")) {
    const proc = spawnSync(pyExe, [absEntry, "--stdin-json"], {
      cwd: repoRoot,
      input: JSON.stringify({ action: "search", query: String(request.payload?.query || "") }),
      encoding: "utf8",
      timeout: 30_000,
      windowsHide: true,
    });
    if (proc.error || proc.status !== 0 || !proc.stdout?.trim()) {
      return {
        status: "BLOCKED_EXTERNAL",
        receipt: { ...baseReceipt, status: "BLOCKED_EXTERNAL", reason: `ECMWF adapter failed: ${(proc.stderr || proc.error?.message || "no output").trim().slice(0, 240)}`, remedy: "Verify Python and scripts/ecmwf_climate_adapter.py.", impact: "SUBSTANTIVE" },
        output: null,
      };
    }
    const out = JSON.parse(proc.stdout);
    const digest = sha256Json(out);
    return {
      status: "EXECUTED_PASS",
      receipt: { ...baseReceipt, status: "EXECUTED_PASS", tool_receipt_id: `ecmwf:${digest.slice(0, 12)}`, artifact_sha256: digest, evidence_ref: `ecmwf-climate-eo-suite:list_products` },
      output: out,
    };
  }

  if (moduleId === "owner-project-file-validators" && action === "climate_qc") {
    const records = Array.isArray(request.payload?.records) ? request.payload.records : [];
    const code = "import json, sys; from adapters.owner_projects.owner_adapters import run_mirsad_climate_qc_adapter; print(json.dumps(run_mirsad_climate_qc_adapter(json.loads(sys.stdin.read()))))";
    const proc = spawnSync(pyExe, ["-c", code], { cwd: repoRoot, input: JSON.stringify(records), encoding: "utf8", timeout: 30_000, windowsHide: true });
    if (proc.error || proc.status !== 0 || !proc.stdout?.trim()) {
      return {
        status: "BLOCKED_EXTERNAL",
        receipt: { ...baseReceipt, status: "BLOCKED_EXTERNAL", reason: `Owner climate QC validator failed: ${(proc.stderr || proc.error?.message || "no output").trim().slice(0, 240)}`, remedy: "Verify payload records and adapters/owner_projects/owner_adapters.py.", impact: "SUBSTANTIVE" },
        output: null,
      };
    }
    const out = JSON.parse(proc.stdout);
    const digest = sha256Json(out);
    return {
      status: "EXECUTED_PASS",
      receipt: { ...baseReceipt, status: "EXECUTED_PASS", tool_receipt_id: `owner_qc:${digest.slice(0, 12)}`, artifact_sha256: digest, evidence_ref: `owner-project-file-validators:climate_qc` },
      output: out,
    };
  }

  throw Error(`UNSUPPORTED_ACTION: ${moduleId}:${action}`);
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
    : LRA_ROOT;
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

  if (mode === "theme") {
    const spec = request.spec;
    if (!handoff.objective_matrix?.some(objective => objective.objective_id === spec?.objective_id) ||
        !handoff.outline?.some(section => section.id === spec?.section_id)) {
      throw Error("Literature theme must use an approved Research objective and section");
    }
    const delivery = request.package;
    const scopedDelivery = delivery?.contract && handoff.data_strategy?.network_approved !== true
      ? { ...delivery, contract: { ...delivery.contract, network_policy: "DENY" } } : delivery;
    const result = await runLiteratureTheme(spec, lraRoot, scopedDelivery, { fetchPdf: runtimeOptions.fetchPdf });
    const passed = result.status === "PASS";
    const output = { ...result, blueprint_sha256: handoff.approved_blueprint_sha256 };
    const artifact_sha256 = sha256Json(output);
    const receipt = passed ? {
      ...baseReceiptFields,
      status: "EXECUTED_PASS",
      tool_receipt_id: `lra:theme:${artifact_sha256.slice(0, 12)}`,
      artifact_sha256,
      evidence_ref: `lra:theme:${result.input_sha256}`,
    } : null;
    return { status: passed ? "EXECUTED_PASS" : result.status, selected: ["literature-review-assistant"],
      loaded: [lraCliPath], executed: result.status === "BLOCKED_EXTERNAL" ? [] : ["lra:theme"], receipt, lra_output: output };
  }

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

/**
 * INT01: Scoped LRA lookup for Tutor (Mode 8) and Writing Coach (Mode 9) WITHOUT forcing
 * full Research mode or Plan-approval rerun. Produces honest local receipts (`EXECUTED_PASS`
 * or `BLOCKED_EXTERNAL`) and never enables network without explicit authorization.
 */
export async function executeScopedLiteratureLookupWithLra({ mode = "writing_coach", query = "", folder = null, read_authorized = false, network_approved = false, lra_root = null } = {}) {
  if (!["tutor", "writing_coach"].includes(mode)) {
    throw Error("executeScopedLiteratureLookupWithLra is scoped to 'tutor' or 'writing_coach'");
  }
  const lraRoot = lra_root ? path.resolve(lra_root) : path.join(REPO_ROOT, "integrations", "literature-review-assistant");
  const lraCliPath = path.join(lraRoot, "scripts", "lra.mjs");
  const baseReceipt = {
    parent_mode: mode,
    integration_id: "literature-review-assistant",
    forced_research_mode: false,
    network_performed: false,
  };
  if (!existsSync(lraCliPath)) {
    return {
      status: "BLOCKED_EXTERNAL",
      receipt: {
        ...baseReceipt,
        status: "BLOCKED_EXTERNAL",
        reason: `LRA runtime unavailable at ${lraRoot}`,
        remedy: "Install/restore integrations/literature-review-assistant or supply authorized local source files directly.",
      },
      results: [],
    };
  }
  if (folder) {
    const resolved = path.resolve(folder);
    if (!read_authorized || !existsSync(resolved)) {
      return {
        status: "BLOCKED_EXTERNAL",
        receipt: {
          ...baseReceipt,
          status: "BLOCKED_EXTERNAL",
          reason: "Local folder requires read_authorized=true and an existing local directory.",
          remedy: "Confirm directory path and explicit read_authorized=true.",
        },
        results: [],
      };
    }
    try {
      const out = execFileSync(process.execPath, [lraCliPath, "inventory", resolved, "--json"], {
        encoding: "utf8",
        timeout: 15000,
      });
      const parsed = JSON.parse(out);
      return {
        status: "EXECUTED_PASS",
        receipt: { ...baseReceipt, status: "EXECUTED_PASS", action: "local_inventory", folder: resolved },
        results: parsed,
      };
    } catch (err) {
      return {
        status: "BLOCKED_EXTERNAL",
        receipt: {
          ...baseReceipt,
          status: "BLOCKED_EXTERNAL",
          reason: `LRA local inventory failed: ${err?.message || "unknown error"}`,
          remedy: "Inspect local folder readability or run sirag_read_source_folder.",
        },
        results: [],
      };
    }
  }
  if (!network_approved) {
    return {
      status: "BLOCKED_EXTERNAL",
      receipt: {
        ...baseReceipt,
        status: "BLOCKED_EXTERNAL",
        reason: "No local folder provided and network_approved=false; refusing unauthorized external lookup.",
        remedy: "Supply an authorized local folder path or set network_approved=true for open-access metadata discovery.",
      },
      results: [],
    };
  }
  return {
    status: "READY_FOR_AUTHORIZED_QUERY",
    receipt: { ...baseReceipt, status: "READY_FOR_AUTHORIZED_QUERY", query, network_approved: true },
    results: [],
  };
}

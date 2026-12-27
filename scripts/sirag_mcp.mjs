import {allowAction,allowPublicOperation} from "./core.mjs";
import { existsSync, lstatSync, mkdtempSync, readFileSync, realpathSync, rmdirSync, rmSync, writeFileSync } from "node:fs";
import { spawn, spawnSync } from "node:child_process";
import os from "node:os";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";

import { catalogCandidates } from "./geodata_discovery.mjs";
import { dataSourceProduct, discoverDataSourceProduct } from "./source_products.mjs";
import { buildCorpusHandoff, buildThreeWayLiteratureScan, discoverLiteratureMulti, planDeepSearchStrategy } from "./literature_discovery.mjs";
import { buildLocalReadingMap, expandCitationNetworkBounded } from "./citation_expansion.mjs";
import { ACADEMIC_GENRES, auditSourceReport, auditAcademicText, detectRhetoricAndSyntaxAlerts, planPageBudget, buildSourceLearningMatrix } from "./academic_rigor.mjs";
import { queryAcademicAndGeoKnowledge } from "../core/knowledge-router/lookup.mjs";
import { extractTaskContract } from "../core/role-router/router.mjs";
import {
  auditActivationCompleteness,
  auditReviewerChecklistCompleteness,
  autoSelectModeForResearcher,
  buildReviewerQuestionWizard,
  compileActivationLedger,
  renderModeLauncher,
  renderSkillMenu,
} from "../core/role-router/skill-control-plane.mjs";
import {
  buildWriterSectionCard,
  createTutorSession,
  createWriterSession,
  invokeExpertChildCritique,
  probeCapabilityOrSource,
  recordWriterDecision,
  resumeTutorSession,
  resumeWriterSession,
  reviewWriterParagraph,
  runScopedLraInTutorOrWriter,
  stepTutorSession,
  stepWriterSession,
  transitionTutorWriterMode,
} from "../core/role-router/tutor-writer-engine.mjs";
import { preparePreDraftAuthenticityContext, reviewAcademicWritingAuthenticity, toUnifiedDocxFindings, verifyAuthenticityEdit } from "./academic_writing_authenticity.mjs";
import { approveResearchBlueprint, buildSocraticRefinementState, createResearchBlueprint, draftPlannedMethodologySection, handOffBlueprintToResearch, reviseBlueprintOutline } from "../core/role-router/research-blueprint.mjs";
import { resolveCanonicalGeolexConcept, STUDY_METHOD_LEVELS } from "../core/role-router/method-ledger.mjs";
import {
  buildExecutionAccountabilityReport,
  executeCompatibilityPreflight,
  executeLocalAdapterStage,
  executeRepositoryCatalogDiscovery,
  executeResearchLiteratureWithLra,
  inspectSkillAndIntegrationInventory,
  resolveModeStageExecutables,
} from "../core/role-router/integration-bridge.mjs";
import { checkTermConsistency } from "./multilingual.mjs";
import { academicEvidenceAudit, auditAiResearchFailureModes, auditClaimRegistryGate, auditStudyEvidence, buildInWritingClaimRegistry, detectClaimStrengthDrift, evaluateReReviewGoalpostGuard } from "./academic_evidence.mjs";
import { citationCardFromBibliography } from "../core/evidence/evidence-ledger-v10.mjs";
import { applyHumanOverrides, detectNearMissExclusions, evaluateScreeningCalibration, flagPromptInjectionInRecords, reviewFlow, sampleDualExclusionsForAudit, validateLabelCodeConsistency } from "./systematic_review_flow.mjs";
import { exportReferences, restoreReferenceExport } from "./references.mjs";
import { buildAiDisclosureRecord, buildLiteratureReadingCard, checkReportingChecklist, synthesizeLiteratureComparison, verifyBibliographyBatch, verifyBoundClaimSupport, verifyClaimSupport } from "./citation_integrity.mjs";
import { compareFormulations } from "./advisor_engine.mjs";
import { runMultiLayerReview } from "../core/role-router/document-map.mjs";
import { runExaminerCritique, evaluateVivaAnswer, runVivaSession, reconcileReviewAndExaminer } from "../core/role-router/examiner.mjs";
import { addSupervisionRound, auditRevisionBeforeAuthorLetter, decomposeReviewerComments, initSupervisionProject, verifyActionItemClosure } from "../core/role-router/supervision.mjs";
import { fetchCrossref } from "./crossref.mjs";
import { searchMethods } from "./method_index.mjs";
import { safeEquation } from "./equations.mjs";
import { discoverCapabilities, authorizeGeoExecution, negotiateMcpTasksCapability } from "../core/geospatial/broker.mjs";
import { validateGeospatialRegistry } from "../core/geospatial/registry.mjs";
import {
  startSession,
  setAcademicProduct,
  proposeAcademicOutline,
  decideAcademicOutline,
  recordResearchRole,
  academicProductionHandoff,
  manuscriptReviewHandoff,
  sessionSourceFolder,
  markAsked,
  setScope,
  attachDocument,
  migrateSession,
  recordVersion,
  setDialogueMode,
  recordGoalCard,
  answer,
  delegateUnknowns,
  proposeQuestion,
  markDialogueAsked,
  answerDialogue,
  chooseFontProfile,
  recordUserTurn,
  recordViewpoint,
  recordIssue,
  decide,
  approvedEdits,
  sessionSummary,
  setSessionCharter,
  getSessionCharter,
  recordDelegatedAssumption,
  checkDelegatedStopGate
} from "../core/role-router/advisory-session.mjs";
import { saveSession, loadSession, readRoleResult } from "./advisory_session.mjs";

const PROTOCOL_VERSION = "2024-11-05";
const SUPPORTED_PROTOCOL_VERSIONS = new Set(["2024-11-05", "2025-03-26"]);
const SERVER_INFO = { name: "sirag-mcp", version: "4.8.0" };
const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

let cachedMethods = null;
function getMethodCards() {
  if (!cachedMethods) {
    const baseline = JSON.parse(readFileSync(new URL("../knowledge/methodologies/plan-method-index.json", import.meta.url), "utf8"))
      .map(c => ({ ...c, catalog_tier: "baseline_catalog" }));
    const seen = new Set(baseline.map(c => c.method_id));
    const v2Matrix = JSON.parse(readFileSync(new URL("../reports/V2_METHOD_ACCEPTANCE_MATRIX.json", import.meta.url), "utf8"));
    const v2Cards = v2Matrix
      .filter(m => m && m.method_id && !seen.has(m.method_id))
      .map(m => ({
        method_id: m.method_id,
        family: m.family || "geospatial-extension",
        context: m.fixture?.module || m.family || "tracked v2 method",
        name_en: String(m.method_id).replace(/-/g, " "),
        name_ar: String(m.method_id),
        definition: `Tracked V2 method (${m.family || "geospatial"}) — ${m.fixture?.module || "module verified"}`,
        data_requirements: [],
        implementation_status: m.component_status || "TRACKED_V2",
        source_review_status: m.primary_scientific_support || "REVIEW_REQUIRED",
        catalog_tier: "v2_tracked_extension",
      }));
    cachedMethods = [...baseline, ...v2Cards];
  }
  return cachedMethods;
}

const WINDOWS_RESERVED_NAME_RE = /^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?$/i;

function validatePathSegments(rawPath) {
  const parts = rawPath.split(/[\\/]+/).filter(Boolean);
  for (const part of parts) {
    if (part === "..") throw Error("Path traversal ('..') escapes authorized workspace boundary");
    if (WINDOWS_RESERVED_NAME_RE.test(part) || /[. ]$/.test(part)) {
      throw Error(`Unsafe or reserved path segment: ${part}`);
    }
  }
}

export function resolveContainedPath(rawPath, { mustExist = false, allowTemp = false, directory = false } = {}) {
  if (typeof rawPath !== "string" || !rawPath.trim() || rawPath.includes("\0") || /^(\\\\|\/\/)/.test(rawPath)) {
    throw Error("Valid non-empty relative or contained file path required");
  }
  validatePathSegments(rawPath);
  const rootReal = workspaceRoot();
  const abs = path.resolve(rootReal, rawPath);
  const tmpReal = allowTemp ? realpathSync(os.tmpdir()) : null;

  const isAllowed = targetAbs => {
    const relRoot = path.relative(rootReal, targetAbs);
    if (relRoot !== "" && !relRoot.startsWith("..") && !path.isAbsolute(relRoot)) return true;
    if (tmpReal) {
      const relTmp = path.relative(tmpReal, targetAbs);
      if (relTmp !== "" && !relTmp.startsWith("..") && !path.isAbsolute(relTmp)) return true;
    }
    return false;
  };

  if (mustExist) {
    // Reject symlinks/junctions on any intermediate segment inside the workspace
    let cursor = abs;
    while (cursor && cursor !== rootReal && cursor !== tmpReal && cursor !== path.dirname(cursor)) {
      if (existsSync(cursor)) {
        const st = lstatSync(cursor);
        if (st.isSymbolicLink()) throw Error("Symlinks and junctions are forbidden inside authorized workspace");
      }
      cursor = path.dirname(cursor);
    }
    const lst = lstatSync(abs);
    if (lst.isSymbolicLink() || !(directory ? lst.isDirectory() : lst.isFile())) throw Error("Expected a regular file or authorized directory without symlinks");
    const real = realpathSync(abs);
    if (!isAllowed(real)) throw Error("Path escapes authorized workspace boundary");
    return real;
  }

  // Support nested non-existent subdirectories inside an authorized workspace root
  const missingTail = [];
  let existingAncestor = path.dirname(abs);
  while (!existsSync(existingAncestor)) {
    const parent = path.dirname(existingAncestor);
    if (parent === existingAncestor) throw Error("No existing authorized ancestor directory");
    missingTail.unshift(path.basename(existingAncestor));
    existingAncestor = parent;
  }
  // Ensure no existing ancestor inside boundary is a symlink/junction
  let checkCur = existingAncestor;
  while (checkCur && checkCur !== rootReal && checkCur !== tmpReal && checkCur !== path.dirname(checkCur)) {
    const st = lstatSync(checkCur);
    if (st.isSymbolicLink()) throw Error("Symlinks and junctions are forbidden on target path");
    checkCur = path.dirname(checkCur);
  }
  const ancestorReal = realpathSync(existingAncestor);
  const resolvedTarget = path.join(ancestorReal, ...missingTail, path.basename(abs));
  if (!isAllowed(resolvedTarget)) {
    throw Error("Target path escapes authorized workspace boundary");
  }
  return resolvedTarget;
}

function workspaceRoot() {
  const configured = process.env.SIRAG_WORKSPACE_ROOT;
  if (!configured) return realpathSync(REPO_ROOT);
  if (!path.isAbsolute(configured)) throw Error("SIRAG_WORKSPACE_ROOT must be an authorized absolute workspace path");
  const root = realpathSync(configured);
  if (root === path.parse(root).root || !lstatSync(root).isDirectory()) throw Error("Expected a project workspace directory");
  return root;
}

const REVIEW_CATEGORIES = ["spelling", "grammar", "punctuation", "style", "redundancy", "padding", "digression"];
const REVIEW_SUPPORTED_CATEGORIES = [...REVIEW_CATEGORIES, "citation", "diacritization", "terminology", "scientific_hedging", "methodology", "science"];
const DOCUMENT_DIA_MODES = ["D1", "D2", "D3", "D4", "D5", "D5_FULL", "CRITICAL", "MEDIUM", "EVERY_WORD", "CASE_ENDINGS", "SHADDA_ONLY"];
const DOCUMENT_DIA_BACKENDS = ["auto", "selective_safe", "morph_rule_enhanced", "hybrid_neural_guarded"];

function runWithReviewFile(script, spec, argsForPlan) {
  const temporary = mkdtempSync(path.join(os.tmpdir(), "sirag-review-"));
  const input = path.join(temporary,"review.json");
  try {
    writeFileSync(input,JSON.stringify(spec),{encoding:"utf8",flag:"wx"});
    return runPythonScript(script,argsForPlan(input));
  } finally {
    rmSync(input,{force:true});
    rmdirSync(temporary);
  }
}

function reviewOutputPath(source, requested, writeApproved) {
  if (writeApproved !== true) throw Error("Explicit write approval is required");
  const target = resolveContainedPath(requested);
  if (path.extname(target).toLowerCase() !== ".docx" || target.toLowerCase() === source.toLowerCase()) {
    throw Error("A different DOCX output path is required");
  }
  return target;
}

let cachedPythonCommand = null;

function resolvePythonCandidates() {
  const configured = process.env.SIRAG_PYTHON;
  if (configured) {
    if (!path.isAbsolute(configured)) throw Error("SIRAG_PYTHON must be an absolute executable path");
    return [[configured]];
  }
  if (cachedPythonCommand) return [cachedPythonCommand];
  return process.platform === "win32" ? [["python"], ["py", "-3"], ["python3"]] : [["python3"], ["python"]];
}

function runPythonScript(scriptName, args, input) {
  const scriptPath = path.join(REPO_ROOT, "scripts", scriptName);
  const configured = process.env.SIRAG_PYTHON;
  const bins = resolvePythonCandidates();
  const errors = [];
  for (const [bin, ...launcherArgs] of bins) {
    const res = spawnSync(bin, [...launcherArgs, "-B", "-X", "utf8", scriptPath, ...args], {
      cwd: REPO_ROOT,
      encoding: "utf8",
      input,
      shell: false,
      timeout: 45000,
      maxBuffer: 10 * 1024 * 1024
    });
    if (res.error && ["ENOENT", "EACCES", "EPERM"].includes(res.error.code)) {
      if (!configured && cachedPythonCommand && cachedPythonCommand[0] === bin) cachedPythonCommand = null;
      errors.push(res.error.code);
      continue;
    }
    if (res.error) throw res.error;
    if (!configured && !cachedPythonCommand) cachedPythonCommand = [bin, ...launcherArgs];
    if (res.status !== 0) {
      const message = (res.stderr || res.stdout || `${scriptName} exited ${res.status}`).trim();
      const error = Error(message);
      if (/ModuleNotFoundError: No module named ['"](?:lxml|docx)['"]/u.test(message)) error.code = "SIRAG_DOCUMENT_DEPENDENCY_UNAVAILABLE";
      throw error;
    }
    return JSON.parse(res.stdout);
  }
  throw Object.assign(Error(`Python unavailable for ${scriptName} (${errors.join(", ")}). Set SIRAG_PYTHON to the full path of an installed Python executable.`), { code: "SIRAG_PYTHON_UNAVAILABLE" });
}

const READONLY_BRIDGE_ACTIONS = new Set([
  "dia",
  "tr_audit",
  "benchmark_status",
  "geolex",
  "resolve_entity",
  "domain_qa",
  "alkp_retrieve",
  "alkp_audit",
]);

class SerializedPythonBridgeWorker {
  constructor() {
    this.child = null;
    this.rl = null;
    this.queue = Promise.resolve();
    this.pending = null;
    this.seq = 0;
    this.idleTimer = null;
    this.idleMs = Number(process.env.SIRAG_WORKER_IDLE_MS || 45000);
  }

  _resetIdleTimer() {
    if (this.idleTimer) clearTimeout(this.idleTimer);
    if (!this.child) return;
    this.idleTimer = setTimeout(() => this.shutdown(), this.idleMs);
    if (typeof this.idleTimer.unref === "function") this.idleTimer.unref();
  }

  _spawn() {
    if (this.child && !this.child.killed && this.child.exitCode === null) return;
    const scriptPath = path.join(REPO_ROOT, "scripts", "tr_dia_mcp_bridge.py");
    const [bin, ...launcherArgs] = resolvePythonCandidates()[0];
    const child = spawn(bin, [...launcherArgs, "-B", "-X", "utf8", scriptPath, "--worker"], {
      cwd: REPO_ROOT,
      stdio: ["pipe", "pipe", "pipe"],
      shell: false,
    });
    if (typeof child.unref === "function") child.unref();
    const rl = readline.createInterface({ input: child.stdout, crlfDelay: Infinity });
    rl.on("line", line => {
      const active = this.pending;
      if (!active) return;
      try {
        const msg = JSON.parse(line);
        if (msg.id !== active.id) {
          this.pending = null;
          active.reject(Error(`Worker correlation_id mismatch: expected ${active.id}, got ${msg.id}`));
          this.shutdown();
          return;
        }
        this.pending = null;
        clearTimeout(active.timer);
        if (msg.ok) active.resolve(msg.result);
        else active.reject(Error(msg.error || "Python bridge worker error"));
      } catch (err) {
        this.pending = null;
        clearTimeout(active.timer);
        active.reject(err);
        this.shutdown();
      }
    });
    const onExit = err => {
      if (this.child === child) {
        this.child = null;
        this.rl = null;
      }
      const active = this.pending;
      if (active) {
        this.pending = null;
        clearTimeout(active.timer);
        active.reject(err || Error("Python bridge worker exited unexpectedly"));
      }
    };
    child.on("error", onExit);
    child.on("exit", code => onExit(Error(`Python bridge worker exited (${code})`)));
    this.child = child;
    this.rl = rl;
    this._resetIdleTimer();
  }

  _sendOnce(action, args, timeoutMs = 45000) {
    return new Promise((resolve, reject) => {
      try {
        this._spawn();
      } catch (err) {
        reject(err);
        return;
      }
      const id = `req-${++this.seq}`;
      const timer = setTimeout(() => {
        if (this.pending?.id === id) {
          this.pending = null;
          this.shutdown();
          reject(Error(`Python bridge worker timed out after ${timeoutMs}ms`));
        }
      }, timeoutMs);
      if (typeof timer.unref === "function") timer.unref();
      this.pending = { id, resolve, reject, timer };
      this._resetIdleTimer();
      try {
        this.child.stdin.write(JSON.stringify({ id, action, args }) + "\n");
      } catch (err) {
        this.pending = null;
        clearTimeout(timer);
        this.shutdown();
        reject(err);
      }
    });
  }

  call(action, args = {}) {
    const isMutating = !READONLY_BRIDGE_ACTIONS.has(action) && Boolean(args?.save_path);
    const run = async () => {
      try {
        return await this._sendOnce(action, args);
      } catch (firstErr) {
        // Never silently retry mutating calls; for read-only calls retry once after restart, then fallback to spawnSync
        if (isMutating) throw firstErr;
        // If this was a deterministic Python ValueError/business error (worker still alive), rethrow directly
        if (this.child && !this.child.killed && this.child.exitCode === null) {
          throw firstErr;
        }
        try {
          return await this._sendOnce(action, args);
        } catch {
          return runPythonScript("tr_dia_mcp_bridge.py", [], JSON.stringify({ action, args }));
        }
      }
    };
    const next = this.queue.then(run, run);
    this.queue = next.catch(() => {});
    return next;
  }

  killForTest() {
    if (this.child) {
      try { this.child.kill("SIGKILL"); } catch { /* ignore */ }
    }
  }

  shutdown() {
    if (this.idleTimer) {
      clearTimeout(this.idleTimer);
      this.idleTimer = null;
    }
    if (this.rl) {
      try { this.rl.close(); } catch { /* ignore */ }
      this.rl = null;
    }
    if (this.child) {
      const c = this.child;
      this.child = null;
      try { c.stdin?.end(); } catch { /* ignore */ }
      try { c.kill(); } catch { /* ignore */ }
    }
  }
}

export const pythonBridgeWorker = new SerializedPythonBridgeWorker();

async function runBridgeAction(action, args) {
  if (process.env.SIRAG_MCP_PYTHON_WORKER === "0") {
    return runPythonScript("tr_dia_mcp_bridge.py", [], JSON.stringify({ action, args }));
  }
  return await pythonBridgeWorker.call(action, args);
}

export const MCP_TOOLS = [
  {
    name: "sirag_data_source_product",
    description: "Assemble a numbered data-source table or an academic portal report ending in a linked index, from reviewed records. Does not fetch or download data.",
    inputSchema: { type: "object", properties: { spec: { type: "object", required: ["mode", "topic", "sources"] }, session_state: { type: "object" } }, required: ["spec"] }
  },
  {
    name: "sirag_discover_data_sources",
    description: "Plan or run authorized public dataset discovery across DataCite, NASA CMR and HDX, and search the local registry. Use plan_only for approval digests. Returned catalog rows identify metadata with access and rights unverified.",
    inputSchema: { type: "object", properties: { spec: { type: "object", required: ["topics"] }, session_state: { type: "object" } }, required: ["spec"] }
  },
  {
    name: "sirag_read_source_folder",
    description: "Inventory an authorized workspace folder and optionally return bounded excerpts with exact local locators or opt-in local hybrid OCR (Waraqa / PaddleOCR-VL-1.8 / Tesseract) for scanned PDFs. Use only for a folder the researcher explicitly provided for inspection.",
    inputSchema: {
      type: "object",
      properties: {
        folder: { type: "string" },
        read_authorized: { type: "boolean" },
        include_text: { type: "boolean" },
        ocr_authorized: { type: "boolean" },
        ocr_language: { type: "string", enum: ["ara", "eng", "ara+eng", "eng+ara"] },
        ocr_engine: { type: "string", enum: ["auto", "waraqa", "waraqa-py", "waraqa-rs", "paddleocr-vl", "tesseract"] },
        ocr_profile: { type: "string", enum: ["auto", "arabic_turath", "scientific_complex", "multilingual_light"] },
        session_state: { type: "object" }
      },
      required: ["folder", "read_authorized"]
    }
  },
  {
    name: "sirag_discover_geodata",
    description: "Search SIRAG's bilingual candidate geodata & source registry across domains with optional access_tier filter.",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string", description: "Search topic or keywords in Arabic or English." },
        access_tier: { type: "string", enum: ["FREE_OPEN", "FREEMIUM_CONDITIONAL", "PAID_RESTRICTED"] },
        limit: { type: "integer", minimum: 1, maximum: 50 }
      },
      required: ["query"]
    }
  },
  {
    name: "sirag_discover_literature",
    description: "Discover scholarly metadata from an authorized local index or across Crossref, OpenAlex, DOAJ, arXiv, HAL/TEL, Zenodo, DataCite, OpenAIRE, ERIC and Europe PMC with explicit public-query approval.",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string", description: "Public academic search query." },
        providers: { type: "array", items: { type: "string", enum: ["crossref", "openalex", "doaj", "arxiv", "hal", "zenodo", "datacite", "openaire", "eric", "europe_pmc"] } },
        work_type: { const: "dissertation", description: "Filter dissertation metadata and repository leads across OpenAlex, HAL or ERIC." },
        local_index: { type: "object", description: "Authorized local index path with optional language and query variants." },
        rows: { type: "integer", minimum: 1, maximum: 25 },
        approve_network: { type: "boolean", description: "Explicit network authorization gate (defaults to false)." },
        query_contains_private_data: { type: "boolean", description: "Confirm public query contains no private data (must be false)." }
      },
      required: ["query"]
    }
  },
  {
    name: "sirag_audit_source_report",
    description: "Audit a structured source & portal report for domain layer decomposition, 3-tier access classification, caveats, fluff, and Arabic/English rhetoric alerts.",
    inputSchema: {
      type: "object",
      properties: { spec: { type: "object" } },
      required: ["spec"]
    }
  },
  {
    name: "sirag_audit_academic_text",
    description: "Audit an academic manuscript JSON for required genre sections, citation reconciliation, fluff, and Arabic syntax/morphology/rhetoric or foreign grammar alerts.",
    inputSchema: {
      type: "object",
      properties: { doc: { type: "object" } },
      required: ["doc"]
    }
  },
  {
    name: "sirag_plan_page_budget",
    description: "Plan word and section budgets for a page-capped paper, report, proposal, or thesis chapter.",
    inputSchema: {
      type: "object",
      properties: {
        genre: { type: "string", enum: ACADEMIC_GENRES },
        max_pages: { type: "number", minimum: 1, maximum: 500 },
        language: { type: "string", enum: ["ar", "en"] },
        visual_count: { type: "integer", minimum: 0 }
      },
      required: ["genre", "max_pages"]
    }
  },
  {
    name: "sirag_source_learning_plan",
    description: "Build a source-learning analytical matrix separating inspected FULL_TEXT/ABSTRACT sources from METADATA_ONLY and excluding UNAVAILABLE.",
    inputSchema: {
      type: "object",
      properties: { sources: { type: "array", items: { type: "object" } } },
      required: ["sources"]
    }
  },
  {
    name: "sirag_search_methods",
    description: "Search SIRAG's 128 tracked geographic and statistical methodology cards (101 baseline catalog + 27 V2 tracked extensions).",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string" },
        limit: { type: "integer", minimum: 1, maximum: 50 }
      },
      required: ["query"]
    }
  },
  {
    name: "sirag_lookup_knowledge",
    description: "Retrieve academic and geographic guidance, search candidate sources or an authorized local academic_index or shamela export, or inspect explicitly authorized academic_fulltext, Europe PMC, Copernicus OAI-PMH or PLOS sources.",
    inputSchema: {
      type: "object",
      properties: { query: { type: "object" } },
      required: ["query"]
    }
  },
  {
    name: "sirag_term_consistency",
    description: "Check bilingual Arabic/English geospatial terminology consistency across text while keeping protected spans intact (N14).",
    inputSchema: {
      type: "object",
      properties: {
        text: { type: "string" },
        preferred_terms: { type: "object" }
      },
      required: ["text"]
    }
  },
  {
    name: "sirag_session_charter",
    description: "Set or inspect a hashed SessionCharter (network_mode, write_mode, autonomy_mode including Delegated assumptions and safety stop gates).",
    inputSchema: {
      type: "object",
      properties: {
        action: { type: "string", enum: ["set", "get", "log_assumption", "check_stop_gate"] },
        session_state: { type: "object" },
        payload: { type: "object" }
      },
      required: ["action", "session_state"]
    }
  },
  {
    name: "sirag_numeric_consistency",
    description: "Run deterministic SciPy statistical recomputation (t/F/chi2/r/z), GRIM integer-mean test, table sum checks, and abstract-body numeric matching (N5).",
    inputSchema: {
      type: "object",
      properties: { payload: { type: "object" } },
      required: ["payload"]
    }
  },
  {
    name: "sirag_multi_layer_review",
    description: "Run L1-L5 multi-layer review with WP-01..10 weak paragraph detection, repetition analysis, term consistency, and bounded review rounds.",
    inputSchema: {
      type: "object",
      properties: { doc: {}, options: { type: "object" } },
      required: ["doc"]
    }
  },
  {
    name: "sirag_examiner_review",
    description: "Run Simulated Academic Examiner & Discussant (Role E) critique across 12 lenses, E4 Mock Viva Q&A, or R+E deduplicated reconciliation. Never confers official verdicts.",
    inputSchema: {
      type: "object",
      properties: {
        action: { type: "string", enum: ["critique", "viva", "viva_session", "reconcile_re"] },
        doc: {},
        options: { type: "object" },
        qid: { type: "string" },
        answer_text: { type: "string" },
        manuscript_text: { type: "string" },
        question_ids: { type: "array", items: { type:"string" } },
        viva_state: { type: "object" },
        evidence_locator: { type: "string" },
        evidence_quote: { type: "string" },
        r_output: { type: "object" },
        e_output: { type: "object" }
      },
      required: ["action"]
    }
  },
  {
    name: "sirag_advisory_session",
    description: "Manage bidirectional SIRAG advisory dialogue state (Research/Plan/Mix/Quick/Guided/Expert/Delegated/Tutor/Writing Coach, contextual 10-option mode launcher, 6-component research blueprints, AWT review, Tutor/Writer sessions, activation completeness audit, Goal Card, font choices, mid-session Q&A, delegations). Uses stateless state pass-through unless consent=true + session_dir outside Git are supplied.",
    inputSchema: {
      type: "object",
      properties: {
        action: { type: "string", enum: ["start", "summary", "mode_launcher", "skill_menu", "reviewer_wizard", "reviewer_checklist_audit", "create_blueprint", "revise_blueprint", "approve_blueprint", "handoff_to_research", "draft_methodology", "audit_activation", "awt_pre_draft", "awt_review", "awt_verify_edit", "tutor_start", "tutor_step", "tutor_resume", "writer_section_card", "writer_session_start", "writer_session_step", "writer_session_resume", "writer_review_paragraph", "writer_decision", "writer_expert_critique", "scoped_lra_lookup", "probe_capability", "transition_mode", "academic_product", "propose_outline", "decide_outline", "record_role", "scope", "attach_document", "mark_intake_asked", "dialogue_mode", "goal_card", "answer", "delegate", "propose_question", "mark_asked", "answer_dialogue", "font_profile", "user_turn", "viewpoint", "record_issue", "decision", "approved_edits"] },
        session_state: { type: "object" },
        session_dir: { type: "string", description: "Optional authorized private session dir outside Git (requires consent=true)." },
        revision: { type: "integer", minimum: 0 },
        payload: { type: "object" },
        allow_temp: { type: "boolean", description: "Allow a role result in the local temporary directory for this call." },
        consent: { type: "boolean", description: "Explicit persistence consent (defaults to false)." }
      },
      required: ["action"]
    }
  },
  {
    name: "sirag_review_manuscript",
    description: "Review an authorized DOCX or audit raw text. File 1 uses red-comments with category colors and original body text. File 2 uses applied-formatted-comments for applied edits with Was → Now notes, or track-and-comments for native Word Accept/Reject decisions and separate explanatory comments. File 3 uses clean-revised-copy with finalize_applied=true and the approved File 2 hash. Resolve any pending Word revisions before finalization. File outputs require write_approved=true and a new target_path.",
    inputSchema: {
      type: "object",
      properties: {
        source_path: { type: "string" },
        session_state: { type: "object" },
        text: { type: "string" },
        mode: {
          type: "string",
          enum: ["audit", "applied-formatted-comments", "track-and-comments", "track", "decision-audit", "annotated-full-copy", "clean-revised-copy", "corrected-copy", "red-corrected-copy", "corrected-paragraphs", "mark-red", "red-comments", "comments-only"],
          description: "Reviewer outputs: red-comments always adds the fixed bilingual first-page key and matches the exact text color to each comment title. Use applied-formatted-comments for direct edits, track-and-comments for pending native Word revisions, and clean-revised-copy with finalize_applied for submission cleanup."
        },
        finalize_applied: { type: "boolean", description: "For clean-revised-copy, use the approved File 2 as source_path with expected_sha256 and edits_approved=true. Remove comments while preserving the body and layout. Pending tracked revisions block this operation." },
        format_academically: { type: "boolean", description: "Apply full academic DOCX formatting (per-paragraph RTL/LTR bidi, heading styles, inline non-overlapping images, repeating table headers, black citations) in File 2 ('applied-formatted-comments') and File 3 ('clean-revised-copy')." },
        legend_language: { type: "string", enum: ["auto", "ar", "en"], description: "Language override for optional legacy review legends. The red-comments first page always includes Arabic and English." },
        target_path: { type: "string" },
        categories: { type: "array", minItems: 1, uniqueItems: true, items: { type: "string", enum: REVIEW_SUPPORTED_CATEGORIES } },
        track_categories: { type: "array", minItems: 1, uniqueItems: true, items: { type: "string", enum: REVIEW_SUPPORTED_CATEGORIES } },
        diacritization_mode: { type: "string", enum: DOCUMENT_DIA_MODES },
        diacritization_backend: { type: "string", enum: DOCUMENT_DIA_BACKENDS },
        include_style: { type: "boolean" },
        author: { type: "string" },
        author_by_category: { type: "boolean" },
        attach_rationale_comments: { type: "boolean" },
        review_manifest_path: { type: "string" },
        paragraph_indices: { type: "array", minItems: 1, maxItems: 500, uniqueItems: true, items: { type: "integer", minimum: 0 } },
        finding_ids: { type: "array", minItems: 1, maxItems: 500, uniqueItems: true, items: { type: "string" } },
        expected_sha256: { type: "string", pattern: "^[0-9a-fA-F]{64}$" },
        color_by_category: { type: "boolean" },
        categorized_report_path: { type: "string" },
        extra_findings_path: { type: "string" },
        alkp_mode: { type: "string", enum: ["OFF", "AUTO", "LITE", "STANDARD", "EXPERT"] },
        dia_proposed_paragraphs_path: { type: "string" },
        write_approved: { type: "boolean" },
        edits_approved: { type: "boolean" },
        allow_temp: { type: "boolean" }
      }
    }
  },
  {
    name: "sirag_build_formatted_docx",
    description: "Assemble a formatted RTL/LTR academic DOCX with profiles or a versioned local DOCX template. Requires write_approved=true and explicit creation_approved/content_approved inside spec.",
    inputSchema: {
      type: "object",
      properties: {
        spec: {
          type: "object",
          description: "Formatted DOCX assembly spec. target_editor (word|libreoffice|cross-editor) selects the default index layout, and explicit index_layout (classic_toc|table|per-list map) takes precedence. Supports preset (research_paper|geography_thesis), title_en, caption_scheme (modern_unified|thesis_separated|legacy), caption_placement (modern_default|apa7_top_caption|traditional_source_above), caption_labels, abstract_en_in_toc, merge_photos_into_figures, reference_list_layout (arabic_then_foreign|single_apa), reference_grouping (none|by_type), reference_title_emphasis (none|bold|italic), embed_fonts_on_save, workflow_mode (create_new|guide_format|surgical_repair), proofread_headings_and_sources, override_template_approved.",
          additionalProperties: true,
        },
        session_state: { type: "object" },
        profile_id: { type: "string" },
        target_path: { type: "string" },
        write_approved: { type: "boolean" },
        allow_temp: { type: "boolean" }
      },
      required: ["spec", "target_path"]
    }
  },
  {
    name: "sirag_diacritize_arabic",
    description: "Run SIRAG Arabic Diacritization Engine (DIA) across modes D0-D5 and all 9 operations (ADD, COMPLETE, REVIEW, CORRECT, REMOVE, COMPARE, EXPLAIN, PRONUNCIATION_GUIDE, CUSTOM_SCOPE) preserving base letters and protected spans.",
    inputSchema: {
      type: "object",
      properties: {
        text: { type: "string" },
        operation: { type: "string", enum: ["ADD", "COMPLETE", "REVIEW", "CORRECT", "REMOVE", "COMPARE", "EXPLAIN", "PRONUNCIATION_GUIDE", "CUSTOM_SCOPE"] },
        mode: { type: "string", enum: ["D0", "D1", "D2", "D3", "D4", "D5", "NONE", "CRITICAL", "MEDIUM", "EVERY_WORD", "CASE_ENDINGS", "SHADDA_ONLY"] },
        backend: { type: "string", enum: ["auto", "selective_safe", "morph_rule_enhanced", "hybrid_neural_guarded"] },
        protected_spans: { type: "array", items: { type: "string" } },
        remove_policy: { type: "string", enum: ["all", "keep_shadda", "keep_tanwin", "custom"] },
        allow_mark_correction: { type: "boolean" },
        proposed_text: { type: "string" },
        alkp_mode: { type: "string", enum: ["OFF", "AUTO", "LITE", "STANDARD", "EXPERT"] },
        custom_scope: { type: "object" },
        brief: { type: "object" }
      },
      required: ["text"]
    }
  },
  {
    name: "sirag_translate_audit",
    description: "Audit a supplied translation draft (numbers, entities, units, claims, negation, terminology and optional target diacritization). A source-only request asks the host to produce the draft before audit.",
    inputSchema: {
      type: "object",
      properties: {
        source_text: { type: "string" },
        target_text: { type: "string" },
        direction: { type: "string" },
        protected_spans: { type: "array", items: { type: "string" } },
        project_glossary: { type: "array", items: { type: "object" } },
        geolex_concept_ids: { type: "array", minItems: 1, maxItems: 50, uniqueItems: true, items: { type: "string" } },
        locked_entities: { type: "array", items: { type: "object" } },
        requested_level: { type: "string", enum: ["L0", "L1", "L2", "L3"] },
        target_diacritization_mode: { type: "string", enum: ["D0", "D1", "D2", "D3", "D4", "D5"] },
        mqm_profile: { type: "string", enum: ["SIRAG-MQM-derived-1-5-10", "MQM-0-1-5-25"] }
      },
      required: ["source_text"]
    }
  },
  {
    name: "sirag_translation_memory",
    description: "Lookup or export project-isolated Translation Memory (TMX/CSV) enforcing strict confidential project boundaries.",
    inputSchema: {
      type: "object",
      properties: {
        sub_action: { type: "string", enum: ["lookup", "export_tmx", "export_csv"] },
        project_id: { type: "string" },
        direction: { type: "string" },
        query: { type: "string" },
        domain: { type: "string" },
        allow_cross_project: { type: "boolean" },
        store_path: {type:"string",description:"Explicit authorized local V10 snapshot input; outside Git"},
        save_path: {type:"string",description:"Explicit authorized new V10 snapshot output; never overwrite"},
        contract: {type:"object",description:"V10 scoped project and memory consent contract"},
        units: { type: "array", items: { type: "object" } }
      }
    }
  },
  {
    name: "sirag_benchmark_status",
    description: "Inspect SIRAG DIA/TR benchmark manifest integrity, B4 target vs executed status, and honest Gold/human gate availability.",
    inputSchema: {
      type: "object",
      properties: {
        check_gate: { type: "string", enum: ["gold_release", "human_eval"] },
        task: { type: "string", enum: ["both", "dia", "tr"] }
      }
    }
  },
  {
    name: "sirag_geolex_lookup",
    description: "Search unified 23k+ SIRAG Geographic Dictionary (SGD) terminology & 134 acronyms by primary_domain, geology_track (G-01..G-14), or lazy-load one DP-01..DP-10 domain pack. When include_context is true (default), also attaches related concepts, PDF-indexed bibliography refs, geomorphology field applications, multi-book terminology conflict authority records, and local paraphrase-only reference explanations when built.",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string" },
        primary_domain: { type: "string" },
        geology_track: { type: "string" },
        domain_pack: { type: "string" },
        sub_action: { type: "string", enum: ["lookup", "domain_pack"] },
        include_context: { type: "boolean", default: true },
        limit: { type: "integer" }
      }
    }
  },
  {
    name: "sirag_resolve_entity",
    description: "Resolve 15k+ Gazetteer places (including HGIS valid_from/valid_to & privacy masking) separately from 4.7k+ Geoscience chronostratigraphic/formation entities (G-A04).",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string" },
        context_type: { type: "string", enum: ["auto", "place", "geoscience"] },
        hint_country: { type: "string" },
        target_year: { type: "integer" },
        text_context: { type: "string" }
      },
      required: ["query"]
    }
  },
  {
    name: "sirag_compute_equation",
    description: "Compute any of the 42 deterministic geographical/hydrological/demographic/domain equations in scripts/equations.mjs with strict domain invariant guards.",
    inputSchema: {
      type: "object",
      properties: {
        equation_id: { type: "string" },
        variables: { type: "object" }
      },
      required: ["equation_id", "variables"]
    }
  },
  {
    name: "sirag_domain_qa",
    description: "Run deterministic map/cross-section spec checks, circular azimuth mean (G-A09), structural convention guards (G-A08), <LOD checks (G-A11), and domain claim traps (H-A01..24).",
    inputSchema: {
      type: "object",
      properties: {
        mode: { type: "string", enum: ["claims", "circular_mean", "structural", "laboratory", "map_spec"] },
        text: { type: "string" },
        metadata: { type: "object" },
        angles_deg: { type: "array", items: { type: "number" } },
        strike_deg: { type: "number" },
        dip_deg: { type: "number" },
        convention: { type: "string" },
        dip_direction_deg: { type: "number" },
        value_raw: { type: "string" },
        unit: { type: "string" },
        technique: { type: "string" },
        lod: { type: "number" },
        spec: { type: "object" }
      },
      required: ["mode"]
    }
  },
  ...[
    ["sirag_audit_academic_evidence", "Validate claim, paragraph, source and objective links in a supplied evidence ledger."],
    ["sirag_review_flow", "Reconcile supplied systematic review searches, records, reports and studies."],
    ["sirag_export_references", "Export supplied references as RIS, BibTeX and CSL JSON, render through a local CSL profile, or restore a SIRAG export with its matching sidecar."],
    ["sirag_verify_reference", "Verify bibliography metadata. Optionally request a new local annotation JSON with spec.annotation_target_path and spec.write_approved. Pass spec.references for batch verification or spec.expected for the legacy single Crossref lookup."],
    ["sirag_verify_claim_support", "Check a reviewed passage against the exact claim in spec.claim using the recorded access and adjudication in spec.source."],
    ["sirag_review_reporting", "List source-linked reporting items or validate section-linked judgments for the manuscript version in spec.metadata. Specify spec.type and the research design."],
    ["sirag_audit_long_pdf", "Read the text layer of an explicitly authorized local PDF using supplied chapter page ranges and SHA-256. Report observed physical coverage and structural review candidates."],
    ["sirag_repair_academic_numbering", "Audit an existing DOCX or apply a reviewed numbering-only plan to an explicitly authorized new DOCX. Use spec.source_path and optionally spec.plan, spec.target_path and spec.write_approved."],
    ["sirag_apply_advisory_edits", "Apply only selected accepted session issues to a new DOCX. Specify spec.session_state, spec.issue_ids, spec.source_path, spec.target_path, spec.mode and spec.write_approved."],
    ["sirag_supervision", "Start with spec.action=start, record a draft round with add_round, or check a location-bound revision with verify_action. Pass returned project state in spec.project and inputs in spec.payload."]
  ].map(([name, description]) => ({
    name,
    description,
    inputSchema: { type: "object", properties: { spec: { type: "object" } }, required: ["spec"] }
  })),
  {
    name: "sirag_extract_task_contract",
    description: "Extract normalized SIRAG TaskContract with compute tier, language isolation, and selective module loading.",
    inputSchema: { type: "object", properties: { prompt: { type: "string" }, options: { type: "object" } }, required: ["prompt"] }
  },
  {
    name: "sirag_export_provenance",
    description: "Export deterministic W3C PROV-JSON, RO-Crate 1.1, and optional method_ledger provenance metadata for a completed workflow run.",
    inputSchema: {
      type: "object",
      properties: {
        run_spec: {
          type: "object",
          properties: {
            run_id: { type: "string" },
            method: { type: "string" },
            license: { type: "string" },
            inputs: { type: "array", items: { type: "string" } },
            outputs: { type: "array", items: { type: "string" } },
            method_ledger: {
              type: "array",
              items: {
                type: "object",
                properties: {
                  level: { type: "string", enum: ["design", "methodology", "technique", "data_instrument", "software_tool"] },
                  canonical_label: { type: "string" },
                  user_term: { type: "string" },
                  geolex_concept_id: { type: ["string", "null"] },
                  method_id: { type: ["string", "null"] },
                  implementation_status: { type: "string" },
                  procedure_summary: { type: "string" },
                  data_and_period: { type: "string" },
                  evidence_ref: { type: "string" },
                  inference_limits: { type: "string" },
                  status: { type: "string" },
                  edit_action: { type: "string" }
                },
                additionalProperties: true
              }
            }
          },
          additionalProperties: true
        }
      },
      required: ["run_spec"]
    }
  },
  {
    name: "sirag_reduce_content",
    description: "Run SIRAG Academic Content Rationalization (ACR++) on an authorized .docx file: analyze redundancy/padding/split/merge proposals non-destructively, or apply explicitly approved issue_ids copy-on-write with protected-fact checks & atomic rollback (P14.03 / F-02).",
    inputSchema: {
      type: "object",
      properties: {
        source_path: { type: "string" },
        action: { type: "string", enum: ["analyze", "apply"] },
        target_path: { type: "string" },
        approved_issue_ids: { type: "array", items: { type: "string" } },
        expected_sha256: { type: "string", pattern: "^[0-9a-fA-F]{64}$" },
        color_by_category: { type: "boolean" },
        categorized_report_path: { type: "string" },
        extra_findings_path: { type: "string" },
        alkp_mode: { type: "string", enum: ["OFF", "AUTO", "LITE", "STANDARD", "EXPERT"] },
        dia_proposed_paragraphs_path: { type: "string" },
        write_approved: { type: "boolean" },
        allow_temp: { type: "boolean" }
      },
      required: ["source_path"]
    }
  },
  {
    name: "sirag_similarity_audit",
    description: "Run SIRAG Pre-Similarity Audit Card on an explicitly authorized manuscript (.docx/.pdf/.txt/.md): separates direct_quotation_ratio, internal_self_overlap_ratio, cited_text_share (non-plagiarism), and local source_overlap_ratio + source_coverage (NOT_COMPUTABLE_NO_CORPUS when no corpus, Turnitin=NOT_RUN) (P14.07 / F-02 / F-06).",
    inputSchema: {
      type: "object",
      properties: {
        source_path: { type: "string" },
        corpus_dir: { type: "string" },
        shingle_k: { type: "integer", minimum: 3, maximum: 12 },
        quote_cap: { type: "number", minimum: 0, maximum: 1 },
        allow_temp: { type: "boolean" }
      },
      required: ["source_path"]
    }
  },
  {
    name: "sirag_geo_capabilities",
    description: "Discover qualified SGME geospatial capabilities in Arabic/English with context-budgeted top-k selection, provider trust filtering, or registry validation (P16.04/P16.30).",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string" },
        limit: { type: "integer", minimum: 1, maximum: 25 },
        domain: { type: "string" },
        offline_only: { type: "boolean" },
        allow_network: { type: "boolean" },
        validate_registry: { type: "boolean" }
      }
    }
  },
  {
    name: "sirag_geo_plan",
    description: "Compile and type-check a GeoResearchPlan DAG (cycles, CRS/metric/vertical datum/unit contracts, placeholder rejection, intent scope, and resource estimate) without executing tools (P16.29).",
    inputSchema: {
      type: "object",
      properties: {
        plan: { type: "object" },
        dry_run: { type: "boolean" }
      },
      required: ["plan"]
    }
  },
  {
    name: "sirag_geo_execute",
    description: "Brokered geospatial execution, validation, or run status inspection under SIRAG TaskContract, Scope V10, and sandboxed resource limits (P16.05/P16.31).",
    inputSchema: {
      type: "object",
      properties: {
        action: { type: "string", enum: ["authorize", "execute_probe", "validate_crs", "run_status", "execute_recipe", "execute_plan"] },
        request: { type: "object" },
        contract: { type: "object" },
        scope_v10: { type: "object" },
        delegation: { type: "object" },
        recipe_id: { type: "string" },
        plan: { type: "object" },
        workspace_root: { type: "string" },
        run_id: { type: "string" },
        allow_temp: { type: "boolean" }
      },
      required: ["action"]
    }
  }
];

function handleAdvisorySession(args) {
  const action = args.action;
  const payload = args.payload ?? {};
  const saveWanted = Boolean(args.session_dir);
  const readEvidence = file => {
    if (v10McpContracts(args).length) requireV10McpPath(args, file, "read");
    return readRoleResult(resolveContainedPath(file, {mustExist:true,allowTemp:args.allow_temp === true}));
  };
  if (saveWanted && args.consent !== true) {
    throw Error("Explicit consent=true required before writing private advisory session snapshots");
  }

  if (action === "mode_launcher") {
    if (payload?.auto_select === true) return autoSelectModeForResearcher(payload);
    return renderModeLauncher(payload);
  }
  if (action === "skill_menu") {
    return renderSkillMenu(payload || {});
  }
  if (action === "reviewer_wizard") {
    return buildReviewerQuestionWizard(payload || {});
  }
  if (action === "reviewer_checklist_audit") {
    return auditReviewerChecklistCompleteness(payload?.items ?? payload?.results ?? []);
  }
  if (action === "create_blueprint") {
    if (payload?.socratic_refine === true) return buildSocraticRefinementState(payload);
    const blueprint = createResearchBlueprint(payload);
    return { blueprint, activation_ledger: compileActivationLedger("plan") };
  }
  if (action === "revise_blueprint") {
    return { blueprint: reviseBlueprintOutline(payload.blueprint, payload.updates ?? payload) };
  }
  if (action === "approve_blueprint") {
    return { blueprint: approveResearchBlueprint(payload.blueprint, payload) };
  }
  if (action === "handoff_to_research") {
    return handOffBlueprintToResearch(payload.blueprint, payload.options ?? {});
  }
  if (action === "draft_methodology") {
    return draftPlannedMethodologySection(payload.blueprint ?? payload, payload.options ?? {});
  }
  if (action === "audit_activation") {
    const ledger = payload.ledger || compileActivationLedger(payload.mode_id || "research", payload.options ?? {});
    return auditActivationCompleteness(ledger, payload.receipts ?? []);
  }
  if (action === "awt_pre_draft") {
    return preparePreDraftAuthenticityContext(payload);
  }
  if (action === "awt_review") {
    const report = reviewAcademicWritingAuthenticity(payload.text ?? "", payload.options ?? payload);
    return payload.include_docx_findings === true
      ? { ...report, docx_findings: toUnifiedDocxFindings(report, payload.options ?? {}) }
      : report;
  }
  if (action === "awt_verify_edit") {
    return verifyAuthenticityEdit(payload.original ?? "", payload.proposed ?? "", payload.options ?? {});
  }
  if (action === "tutor_start") {
    const tutorSession = createTutorSession(payload);
    if (saveWanted) {
      writeFileSync(path.join(args.session_dir, `${tutorSession.session_id}.json`), JSON.stringify(tutorSession, null, 2), "utf8");
    }
    return { tutor_session: tutorSession, persisted: saveWanted, activation_ledger: compileActivationLedger("tutor") };
  }
  if (action === "tutor_step") {
    const out = stepTutorSession(payload.session, payload.step ?? payload);
    if (saveWanted && out?.session?.session_id) {
      writeFileSync(path.join(args.session_dir, `${out.session.session_id}.json`), JSON.stringify(out.session, null, 2), "utf8");
    }
    return out;
  }
  if (action === "tutor_resume") {
    return resumeTutorSession(payload.session, payload.options ?? payload);
  }
  if (action === "writer_section_card") {
    return { section_card: buildWriterSectionCard(payload), activation_ledger: compileActivationLedger("writing_coach") };
  }
  if (action === "writer_session_start") {
    const writerSession = createWriterSession(payload);
    if (saveWanted) {
      writeFileSync(path.join(args.session_dir, `${writerSession.session_id}.json`), JSON.stringify(writerSession, null, 2), "utf8");
    }
    return { writer_session: writerSession, persisted: saveWanted, activation_ledger: compileActivationLedger("writing_coach") };
  }
  if (action === "writer_session_step") {
    const out = stepWriterSession(payload.session, payload.step ?? payload);
    if (saveWanted && out?.session?.session_id) {
      writeFileSync(path.join(args.session_dir, `${out.session.session_id}.json`), JSON.stringify(out.session, null, 2), "utf8");
    }
    return out;
  }
  if (action === "writer_session_resume") {
    return resumeWriterSession(payload.session, payload.options ?? payload);
  }
  if (action === "writer_review_paragraph") {
    return reviewWriterParagraph(payload);
  }
  if (action === "writer_decision") {
    return recordWriterDecision(payload);
  }
  if (action === "writer_expert_critique") {
    return invokeExpertChildCritique(payload.session ?? null, payload.text ?? "", payload.options ?? {});
  }
  if (action === "scoped_lra_lookup") {
    return runScopedLraInTutorOrWriter(payload.mode || "writing_coach", payload);
  }
  if (action === "probe_capability") {
    return probeCapabilityOrSource(payload);
  }
  if (action === "transition_mode") {
    return transitionTutorWriterMode(payload.current_state, payload.target_mode, { reason: payload.reason || "" });
  }

  let state = null;
  if (action === "start") {
    state = startSession({ ...payload, consent: args.consent === true && saveWanted });
    if (saveWanted) saveSession(args.session_dir, state, { create: true });
    return { summary: sessionSummary(state, readEvidence), session_state: state };
  }

  if (args.session_state) {
    state = migrateSession(args.session_state);
  } else if (saveWanted && Number.isInteger(args.revision)) {
    state = loadSession(args.session_dir, args.revision);
  } else {
    throw Error("Existing session_state or session_dir+revision required");
  }

  let nextState = state;
  switch (action) {
    case "summary":
      return { summary: sessionSummary(state, readEvidence), session_state: state };
    case "academic_product":
      nextState = setAcademicProduct(state, payload);
      break;
    case "propose_outline":
      nextState = proposeAcademicOutline(state, payload);
      break;
    case "decide_outline":
      nextState = decideAcademicOutline(state, payload);
      break;
    case "record_role":
      nextState = recordResearchRole(state, payload, readEvidence);
      break;
    case "scope":
      nextState = setScope(state, payload);
      break;
    case "attach_document":
      nextState = attachDocument(state, payload);
      break;
    case "mark_intake_asked":
      nextState = markAsked(state, payload.keys);
      break;
    case "dialogue_mode":
      nextState = setDialogueMode(state, payload.dialogue_mode);
      break;
    case "goal_card":
      nextState = recordGoalCard(state, payload);
      break;
    case "answer":
      nextState = answer(state, payload.key, payload.status, payload.value ?? null);
      break;
    case "delegate":
      nextState = delegateUnknowns(state);
      break;
    case "propose_question":
      nextState = proposeQuestion(state, payload);
      break;
    case "mark_asked":
      nextState = markDialogueAsked(state, payload.ids);
      break;
    case "answer_dialogue":
      nextState = answerDialogue(state, payload.id, payload.status, payload.value ?? null);
      break;
    case "font_profile":
      nextState = chooseFontProfile(state, payload);
      break;
    case "user_turn":
      nextState = recordUserTurn(state, payload);
      break;
    case "viewpoint":
      nextState = recordViewpoint(state, payload);
      break;
    case "record_issue":
      nextState = recordIssue(state, payload);
      break;
    case "decision":
      nextState = decide(state, payload.id, payload.decision, payload.replacement);
      break;
    case "approved_edits":
      return { summary: sessionSummary(state, readEvidence), session_state: state, approved_edits: approvedEdits(state, payload.ids, payload.sha256) };
    default:
      throw Error(`Unsupported advisory action: ${action}`);
  }

  if (saveWanted && args.consent === true) {
    saveSession(args.session_dir, nextState);
  }
  return { summary: sessionSummary(nextState, readEvidence), session_state: nextState };
}

function handleReviewManuscript(args) {
  const mode = args.mode || "audit";
  if (args.finalize_applied === true) {
    if (mode !== "clean-revised-copy" || !args.source_path || !args.target_path ||
        args.write_approved !== true || args.edits_approved !== true ||
        typeof args.expected_sha256 !== "string" || !/^[0-9a-f]{64}$/iu.test(args.expected_sha256)) {
      throw Error("Finalization requires approved File 2, its exact SHA-256 and a new DOCX target");
    }
    if (["text", "categories", "finding_ids", "extra_findings_path", "paragraph_indices", "diacritization_mode",
         "diacritization_backend", "categorized_report_path", "dia_proposed_paragraphs_path"].some(key => args[key] !== undefined) ||
        args.format_academically === true) {
      throw Error("File 2 finalization accepts no new review or formatting instructions");
    }
    const allowTemp = args.allow_temp === true;
    const source = resolveContainedPath(args.source_path, { mustExist: true, allowTemp });
    const target = resolveContainedPath(args.target_path, { mustExist: false, allowTemp });
    return runPythonScript("unified_docx_review.py", [source, "--mode", mode, "--target", target, "--approved",
      "--expected-sha256", args.expected_sha256, "--finalize-applied"]);
  }
  const categories = args.categories ?? REVIEW_CATEGORIES;
  if (!Array.isArray(categories) || !categories.length || categories.some(category => !REVIEW_SUPPORTED_CATEGORIES.includes(category)) || new Set(categories).size !== categories.length) {
    throw Error("Supply unique supported review categories");
  }
  const diaReview = categories.includes("diacritization");
  if (diaReview && (!args.source_path || !DOCUMENT_DIA_MODES.includes(args.diacritization_mode))) {
    throw Error("Diacritization review requires a DOCX and an explicit supported mode");
  }
  if ((!diaReview && (args.diacritization_mode !== undefined || args.diacritization_backend !== undefined)) ||
      (args.diacritization_backend !== undefined && !DOCUMENT_DIA_BACKENDS.includes(args.diacritization_backend))) {
    throw Error("Diacritization settings require the diacritization category and a supported backend");
  }
  if (typeof args.text === "string" && !args.source_path) {
    if (mode !== "audit") throw Error("Text-only input supports audit mode only; supply authorized DOCX for Word outputs");
    if (args.paragraph_indices !== undefined || args.expected_sha256 !== undefined) throw Error("Paragraph indices and source SHA-256 apply to DOCX inputs");
    if (args.text.length > 1_000_000) throw Error("Text audit limit is 1,000,000 characters");
    const result = {
      status: "TEXT_AUDIT_ONLY", mode, categories,
      rhetoric_alerts: detectRhetoricAndSyntaxAlerts(args.text).filter(alert => categories.includes(alert.category)),
      word_count: args.text.trim() ? args.text.trim().split(/\s+/u).length : 0
    };
    const stdinArgs = ["-", "--categories", ...categories];
    if (args.alkp_mode !== undefined) stdinArgs.push("--alkp-mode", String(args.alkp_mode));
    try {
      return { ...result, ...runPythonScript("unified_docx_review.py", stdinArgs, args.text), coverage: "LOCAL_RULES_ONLY" };
    } catch (err) {
      if (!["SIRAG_PYTHON_UNAVAILABLE", "SIRAG_DOCUMENT_DEPENDENCY_UNAVAILABLE"].includes(err.code)) throw err;
      return { ...result, status: args.categories ? "PARTIAL" : result.status, findings: [], coverage: "RHETORIC_RULES_ONLY", reason: err.message };
    }
  }

  if (!args.source_path) throw Error("source_path (.docx) or raw text required");
  const allowTemp = args.allow_temp === true;
  const srcPath = resolveContainedPath(args.source_path, { mustExist: true, allowTemp });
  const cliArgs = [srcPath, "--mode", mode];

  if (mode === "decision-audit") {
    if (args.target_path !== undefined) {
      throw Error("decision-audit is read-only and does not accept target_path");
    }
    if (args.review_manifest_path !== undefined) {
      const mPath = resolveContainedPath(args.review_manifest_path, { mustExist: true, allowTemp });
      cliArgs.push("--review-manifest", mPath);
    }
    return runPythonScript("unified_docx_review.py", cliArgs);
  }

  cliArgs.push("--categories", ...categories);
  if (diaReview) {
    cliArgs.push("--diacritization-mode", args.diacritization_mode);
    if (args.diacritization_backend !== undefined) cliArgs.push("--diacritization-backend", args.diacritization_backend);
  }
  if (args.paragraph_indices !== undefined) {
    const indices = args.paragraph_indices;
    if (!Array.isArray(indices) || !indices.length || indices.length > 500 || new Set(indices).size !== indices.length ||
        indices.some(index => !Number.isSafeInteger(index) || index < 0)) throw Error("Expected unique non-negative paragraph indices");
    cliArgs.push("--paragraph-indices", ...indices.map(String));
  }
  if (args.expected_sha256 !== undefined) {
    if (typeof args.expected_sha256 !== "string" || !/^[0-9a-f]{64}$/iu.test(args.expected_sha256)) throw Error("Expected a valid SHA-256");
    cliArgs.push("--expected-sha256", args.expected_sha256);
  }
  if (args.include_style === true) {
    cliArgs.push("--include-style");
  }
  if (args.color_by_category === true) {
    cliArgs.push("--color-by-category");
  }
  if (args.format_academically === true) {
    cliArgs.push("--format-academically");
  }
  if (typeof args.legend_language === "string" && ["auto", "ar", "en"].includes(args.legend_language)) {
    cliArgs.push("--legend-language", args.legend_language);
  }
  if (typeof args.author === "string" && args.author.trim()) {
    cliArgs.push("--author", args.author.trim());
  }
  if (args.author_by_category === true) {
    cliArgs.push("--author-by-category");
  }
  if (args.attach_rationale_comments === false) {
    cliArgs.push("--no-rationale-comments");
  }
  if (args.track_categories !== undefined) {
    if (!Array.isArray(args.track_categories) || !args.track_categories.length || args.track_categories.some(c => !REVIEW_SUPPORTED_CATEGORIES.includes(c))) {
      throw Error("Supply valid supported track_categories");
    }
    cliArgs.push("--track-categories", ...args.track_categories);
  }
  if (args.review_manifest_path !== undefined) {
    if (args.write_approved !== true) {
      throw Error("Explicit write_approved=true required before writing review_manifest_path");
    }
    const mPath = resolveContainedPath(args.review_manifest_path, { mustExist: false, allowTemp });
    cliArgs.push("--review-manifest", mPath);
  }
  if (args.extra_findings_path !== undefined) {
    const extPath = resolveContainedPath(args.extra_findings_path, { mustExist: true, allowTemp });
    cliArgs.push("--findings", extPath);
  }
  if (args.alkp_mode !== undefined) {
    if (!["OFF", "AUTO", "LITE", "STANDARD", "EXPERT"].includes(String(args.alkp_mode))) {
      throw Error("Unsupported alkp_mode");
    }
    cliArgs.push("--alkp-mode", String(args.alkp_mode));
  }
  if (args.dia_proposed_paragraphs_path !== undefined) {
    const dpPath = resolveContainedPath(args.dia_proposed_paragraphs_path, { mustExist: true, allowTemp });
    cliArgs.push("--dia-proposed-json", dpPath);
  }
  if (args.categorized_report_path !== undefined) {
    if (args.write_approved !== true) {
      throw Error("Explicit write_approved=true required before writing categorized_report_path");
    }
    const repPath = resolveContainedPath(args.categorized_report_path, { mustExist: false, allowTemp });
    cliArgs.push("--categorized-report", repPath);
  }
  if (args.finding_ids !== undefined) {
    if (mode === "audit" || !Array.isArray(args.finding_ids) || !args.finding_ids.length || args.finding_ids.length > 500 ||
        new Set(args.finding_ids).size !== args.finding_ids.length ||
        args.finding_ids.some(id => typeof id !== "string" || !/^(?:P\d{3,}-F\d{3,}|C\d+|AD\d+)$/.test(id))) {
      throw Error("Finding IDs require a selected Word output mode and exact IDs from the audit");
    }
    if (args.expected_sha256 === undefined) throw Error("Selected findings require the original audit SHA-256");
    cliArgs.push("--finding-ids", ...args.finding_ids);
  }

  if (mode !== "audit") {
    if (args.write_approved !== true) {
      throw Error("Explicit write_approved=true required before writing reviewed output file");
    }
    if (!args.target_path) {
      throw Error("Explicit new target_path required for non-audit output mode");
    }
    const tgtPath = resolveContainedPath(args.target_path, { mustExist: false, allowTemp });
    cliArgs.push("--target", tgtPath);
    if (["applied-formatted-comments", "corrected-copy", "clean-revised-copy", "red-corrected-copy", "track", "corrected-paragraphs"].includes(mode)) {
      if (args.edits_approved !== true) {
        throw Error(`Explicit edits_approved=true required for ${mode}`);
      }
      cliArgs.push("--approved");
    }
  }
  return runPythonScript("unified_docx_review.py", cliArgs);
}

function handoffSpec(args, operation) {
  if (args.session_state === undefined) return args.spec;
  return academicProductionHandoff(migrateSession(args.session_state), { operation, spec: args.spec });
}

function handleBuildFormattedDocx(args) {
  if (args.write_approved !== true) {
    throw Error("Explicit write_approved=true required before assembling DOCX");
  }
  const spec = { ...handoffSpec(args, "docx") };
  if (args.session_state === undefined && spec.approved_project_outline !== undefined) {
    throw Error("A current advisory session is required for partial project evidence links");
  }
  const allowTemp = args.allow_temp === true;
  const tgtPath = resolveContainedPath(args.target_path, { mustExist: false, allowTemp });
  const tempDir = mkdtempSync(path.join(os.tmpdir(), "sirag-mcp-docx-"));
  try {
    const specFile = path.join(tempDir, "spec.json");
    if (Array.isArray(spec.approved_assets)) {
      spec.approved_assets = spec.approved_assets.map(asset => ({
        ...asset, path: resolveContainedPath(asset.path, { mustExist: true, allowTemp })
      }));
    }
    if (Array.isArray(spec.result_artifacts)) {
      spec.result_artifacts = spec.result_artifacts.map(artifact => ({
        ...artifact, path: resolveContainedPath(artifact.path, { mustExist: true, allowTemp })
      }));
    }
    if (spec.format_template !== undefined) {
      spec.format_template = {
        ...spec.format_template, path: resolveContainedPath(spec.format_template?.path, { mustExist: true, allowTemp })
      };
    }
    writeFileSync(specFile, JSON.stringify(spec), "utf8");
    const cliArgs = [specFile, tgtPath];
    if (args.profile_id) cliArgs.push("--profile", args.profile_id);
    return runPythonScript("rigor_to_docx.py", cliArgs);
  } finally {
    rmSync(tempDir, { recursive: true, force: true });
  }
}


function v10McpContracts(args){
 const candidates=[args.contract,args.spec?.contract,args.spec?.options?.contract,args.session_state?.contract,args.spec?.session_state?.contract];
 return candidates.filter(c=>c&&(Object.hasOwn(c,"scope_v10")||Object.hasOwn(c,"permissions_v10")));
}
function requireV10McpAction(args,action){
 for(const c of v10McpContracts(args))if(!allowAction(c,action))throw Error("V10 task contract forbids "+action+" (forbidden operation)");
}
function requireV10McpPath(args,raw,action,{directory=false}={}){
 const contracts=v10McpContracts(args);
 if(!contracts.length)return;
 requireV10McpAction(args,action);
 // Exact canonical paths, never a prefix grant. The existing workspace resolver
 // is retained; this does not establish OS-level isolation or eliminate races.
 const resolveOptions={mustExist:action==="read",directory,allowTemp:args.allow_temp===true};
 const candidate=resolveContainedPath(raw,resolveOptions);
 for(const c of contracts){
  const allowed=action==="read"?c.input_paths:c.output_paths_v10;
  if(!Array.isArray(allowed)||!allowed.length||!allowed.every(p=>typeof p==="string"&&p.trim()))throw Error("V10 explicit "+action+" paths required");
  if(!allowed.some(p=>{try{return resolveContainedPath(p,resolveOptions)===candidate}catch{return false}}))throw Error("V10 path outside task contract");
 }
}

// Reduce the effective child public grants to the intersection of every opted-in contract.
function narrowMcpPublicContract(args,child){
 const parents=v10McpContracts(args);
 if(!parents.length)return child;
 if(!child||typeof child!=="object")return {network_policy:"DENY",allowed_actions:[],forbidden_actions:["network"],action_approvals:[]};
 const grants=["search_public","read_public"].filter(a=>allowPublicOperation(child,a)&&parents.every(c=>allowPublicOperation(c,a)));
 return {...child,network_policy:grants.length?"ALLOW":"DENY",allowed_actions:grants,action_approvals:grants,forbidden_actions:[...new Set([...(Array.isArray(child.forbidden_actions)?child.forbidden_actions:[]),...["search_public","read_public"].filter(a=>!grants.includes(a))])]};
}
function requireV10TranslationMemory(args){
 for(const c of v10McpContracts(args)){
  if(!allowAction(c,"read")||!allowAction(c,"run"))throw Error("V10 translation memory operation forbidden");
  if(typeof c.project_id_v10!=="string"||!c.project_id_v10.trim()||args.project_id!==c.project_id_v10||c.translation_memory_consent_v10!==true)throw Error("V10 translation memory requires explicit project identity and consent");
  if(args.allow_cross_project!==undefined&&args.allow_cross_project!==false)throw Error("V10 cross-project memory forbidden");
  if(!Array.isArray(args.units??[])||(args.units??[]).some(u=>!u||u.project_id!==c.project_id_v10))throw Error("V10 foreign project unit forbidden");
  if(!["lookup","export_tmx","export_csv"].includes(args.sub_action??"lookup"))throw Error("Unknown translation memory operation");
  if(["export_tmx","export_csv"].includes(args.sub_action)&&c.translation_memory_export_v10!==true)throw Error("V10 translation memory export forbidden");
 }
}

export async function callMcpTool(name, args = {}) {
  // Check before file reads, subprocess execution, or output creation.
  // Legacy calls without an opted-in contract retain their existing gates.
  const spec=args.spec??{};
  switch(name){
    case "sirag_read_source_folder":
      requireV10McpAction(args,"run");requireV10McpPath(args,args.folder,"read",{directory:true});break;
    case "sirag_audit_long_pdf":
      requireV10McpAction(args,"run");requireV10McpPath(args,spec.source_path,"read");break;
    case "sirag_repair_academic_numbering":
    case "sirag_apply_advisory_edits":
      requireV10McpAction(args,"run");requireV10McpPath(args,spec.source_path,"read");
      if(spec.target_path!==undefined)requireV10McpPath(args,spec.target_path,"write");break;
    case "sirag_review_manuscript":
      requireV10McpAction(args,"run");
      if(args.source_path!==undefined)requireV10McpPath(args,args.source_path,"read");
      if(args.extra_findings_path!==undefined)requireV10McpPath(args,args.extra_findings_path,"read");
      if(args.dia_proposed_paragraphs_path!==undefined)requireV10McpPath(args,args.dia_proposed_paragraphs_path,"read");
      if(args.target_path!==undefined)requireV10McpPath(args,args.target_path,"write");
      if(args.categorized_report_path!==undefined)requireV10McpPath(args,args.categorized_report_path,"write");
      if(args.review_manifest_path!==undefined)requireV10McpPath(args,args.review_manifest_path,args.mode==="decision-audit"?"read":"write");break;
    case "sirag_reduce_content":
      requireV10McpAction(args,"run");
      requireV10McpPath(args,args.source_path,"read");
      if(args.target_path!==undefined)requireV10McpPath(args,args.target_path,"write");break;
    case "sirag_similarity_audit":
      requireV10McpAction(args,"run");
      requireV10McpPath(args,args.source_path,"read");
      if(args.corpus_dir!==undefined)requireV10McpPath(args,args.corpus_dir,"read",{directory:true});break;
    case "sirag_build_formatted_docx":
      requireV10McpAction(args,"run");requireV10McpPath(args,args.target_path,"write");
      for(const asset of [...(spec.approved_assets??[]),...(spec.result_artifacts??[])])requireV10McpPath(args,asset.path,"read");
      if(spec.format_template!==undefined)requireV10McpPath(args,spec.format_template.path,"read");break;
    case "sirag_advisory_session":
      if(args.session_dir!==undefined){
        const isReadOnly=args.action==="summary"||args.action==="approved_edits";
        if(!isReadOnly)requireV10McpPath(args,args.session_dir,"write",{directory:true});
        if(!args.session_state&&args.action!=="start")requireV10McpPath(args,args.session_dir,"read",{directory:true});
      }break;
    case "sirag_verify_reference":
      if(spec.annotation_target_path!==undefined)requireV10McpPath(args,spec.annotation_target_path,"write");break;
    case "sirag_translation_memory":
      requireV10TranslationMemory(args);
      if(args.store_path!==undefined||args.save_path!==undefined){
        if(!v10McpContracts(args).length)throw Error("Persistent TM requires explicit V10 contract");
        if(args.store_path!==undefined)requireV10McpPath(args,args.store_path,"read");
        if(args.save_path!==undefined)requireV10McpPath(args,args.save_path,"write");
      }break;
    case "sirag_numeric_consistency":
    case "sirag_diacritize_arabic":
    case "sirag_translate_audit":
    case "sirag_geolex_lookup":
    case "sirag_resolve_entity":
    case "sirag_domain_qa":
    case "sirag_benchmark_status":
      requireV10McpAction(args,"run");break;
  }
  switch (name) {
    case "sirag_data_source_product":
      return dataSourceProduct(handoffSpec(args, "source-product"));
    case "sirag_discover_data_sources":
      {
        const input=handoffSpec(args,"discover");
        if(!v10McpContracts(args).length||input.plan_only===true)return discoverDataSourceProduct(input);
        const queries=input.provider_queries;
        if(queries!==undefined&&!Array.isArray(queries))throw Error("Invalid provider queries");
        return discoverDataSourceProduct({...input,provider_queries:(queries??[]).map(q=>({...q,contract:narrowMcpPublicContract(args,q.contract)}))});
      }
    case "sirag_read_source_folder": {
      if (args.read_authorized !== true) throw Error("Explicit researcher authorization to read the folder is required");
      if (args.session_state !== undefined) {
        const authorized = sessionSourceFolder(migrateSession(args.session_state));
        const root = workspaceRoot();
        if (typeof args.folder !== "string" || path.relative(path.resolve(root, authorized), path.resolve(root, args.folder)) !== "") {
          throw Error("Source folder differs from current session folder");
        }
      }
      const folder = resolveContainedPath(args.folder, { mustExist: true, directory: true, allowTemp: args.allow_temp === true });
      if (args.corpus_index_action !== undefined) {
        const cact = String(args.corpus_index_action);
        if (!["convert", "index", "query"].includes(cact)) throw Error(`UNSUPPORTED_ACTION: ${cact}`);
        const payload = { ...(args.corpus_payload ?? {}), action: cact };
        if (payload.source_path) payload.source_path = resolveContainedPath(payload.source_path, { mustExist: true, allowTemp: args.allow_temp === true });
        if (payload.db_path) payload.db_path = resolveContainedPath(payload.db_path, { mustExist: false, allowTemp: args.allow_temp === true });
        return runPythonScript("local_paper_corpus.py", ["--stdin-json"], JSON.stringify(payload));
      }
      if (args.ocr_authorized === true) {
        const ocrArgs = [folder, "--ocr-authorized", "--ocr-language", args.ocr_language ?? "ara+eng"];
        if (args.include_text === true) ocrArgs.push("--include-text");
        if (args.ocr_engine) ocrArgs.push("--ocr-engine", args.ocr_engine);
        if (args.ocr_profile) ocrArgs.push("--ocr-profile", args.ocr_profile);
        return runPythonScript("pdf_corpus.py", ocrArgs);
      }
      return runPythonScript("research_source_folder.py", args.include_text === true ? [folder, "--include-text"] : [folder]);
    }
    case "sirag_discover_geodata": {
      if (args.action !== undefined) {
        if (args.action === "weather_product") {
          return runPythonScript("ecmwf_climate_adapter.py", ["--stdin-json"], JSON.stringify(args.payload ?? { action: "search", query: args.query ?? "" }));
        }
        if (args.action === "study_request") {
          return runPythonScript("ecmwf_climate_adapter.py", ["--stdin-json"], JSON.stringify({ action: "study_request", request: args.request, incoming_receipt: args.incoming_receipt }));
        }
        throw Error(`UNSUPPORTED_ACTION: ${args.action}`);
      }
      return catalogCandidates(args.query, args.limit ?? 20, { access_tier: args.access_tier });
    }
    case "sirag_discover_literature": {
      if (args.local_index !== undefined) {
        if (args.approve_network === true || args.providers !== undefined) throw Error("Select either local or public-provider discovery");
        const local = args.local_index;
        if (local?.read_approved !== true || !v10McpContracts(args).length) throw Error("Local discovery requires local read authorization and a V10 contract");
        requireV10McpAction(args, "run");
        requireV10McpPath(args, local.source_path, "read");
        const input = resolveContainedPath(local.source_path, {mustExist:true, allowTemp:args.allow_temp === true});
        const queries = [{text:args.query, language:local.language, origin:"ORIGINAL"}, ...(local.variants ?? [])];
        return runPythonScript("academic_source_index.py", ["--search-json"], JSON.stringify({
          source_path:input, queries, limit:args.rows ?? 10, work_kind:args.work_type ?? local.work_kind,
          discipline:local.discipline, permitted_source_ids:local.permitted_source_ids
        }));
      }
      const approved = args.approve_network === true;
      if(approved&&v10McpContracts(args).some(c=>!allowPublicOperation(c,"search_public")))throw Error("V10 public search forbidden");
      const safePublic = args.query_contains_private_data === false;
      const contract = {
        allowed_actions: approved ? ["read", "network"] : ["read"],
        forbidden_actions: [],
        network_policy: approved ? "ALLOW" : "DENY",
        data_policy: "SUGGEST_MISSING",
        action_approvals: approved ? ["network"] : [],
        approved_public_search_query: approved && safePublic ? args.query : null,
        query_contains_private_data: safePublic ? false : true
      };
      return await discoverLiteratureMulti(args.query, contract, { providers: args.providers, rows: args.rows ?? 10, workType: args.work_type });
    }
    case "sirag_audit_source_report":
      return auditSourceReport(args.spec);
    case "sirag_audit_academic_text":
      return auditAcademicText(args.doc);
    case "sirag_plan_page_budget":
      return planPageBudget(args);
    case "sirag_source_learning_plan":
      return buildSourceLearningMatrix(args.sources);
    case "sirag_audit_academic_evidence": {
      const act = args.spec?.action;
      if (act !== undefined) {
        if (act === "claim_drift") return detectClaimStrengthDrift(args.spec);
        if (act === "build_claim_registry") return buildInWritingClaimRegistry(args.spec);
        if (act === "claim_registry_gate") return auditClaimRegistryGate(args.spec.registry, args.spec);
        if (act === "reading_card") return buildLiteratureReadingCard(args.spec.card ?? args.spec);
        if (act === "synthesize_cards") return synthesizeLiteratureComparison(args.spec.cards, args.spec);
        if (act === "three_way_scan") return buildThreeWayLiteratureScan(args.spec.papers, args.spec);
        if (act === "deep_search_plan") return planDeepSearchStrategy(args.spec);
        if (act === "corpus_handoff") return buildCorpusHandoff(args.spec);
        if (act === "socratic_refine") return buildSocraticRefinementState(args.spec);
        if (act === "auto_select_mode") return autoSelectModeForResearcher(args.spec);
        if (act === "citation_expansion") return buildLocalReadingMap(args.spec);
        if (act === "citation_expansion_network") {
          return await expandCitationNetworkBounded({ ...args.spec, contract: narrowMcpPublicContract(args, args.spec.contract ?? args.contract) });
        }
        if (act === "paper_card_verify") {
          const payload = { ...args.spec };
          if (payload.source_path) {
            payload.source_path = resolveContainedPath(payload.source_path, { mustExist: true, allowTemp: args.allow_temp === true });
          }
          return runPythonScript("paper_card_verifier.py", ["--stdin-json"], JSON.stringify(payload));
        }
        if (act === "knowledge_graph") {
          const payload = { ...args.spec };
          if (payload.out_dir) {
            payload.out_dir = resolveContainedPath(payload.out_dir, { mustExist: false, allowTemp: args.allow_temp === true });
          }
          return runPythonScript("research_knowledge_graph.py", ["--stdin-json"], JSON.stringify(payload));
        }
        if (act === "reproducibility_statement") {
          return runPythonScript("reproducibility_packager.py", ["--stdin-json"], JSON.stringify(args.spec));
        }
        if (act === "re_review_goalpost_guard") return evaluateReReviewGoalpostGuard(args.spec);
        if (act === "ai_failure_modes_audit") return auditAiResearchFailureModes(args.spec);
        if (act === "skill_integration_inventory") return inspectSkillAndIntegrationInventory();
        if (act === "resolve_mode_executables") return resolveModeStageExecutables(args.spec.mode_id, args.spec.options ?? {});
        if (act === "execute_local_adapter") return executeLocalAdapterStage(args.spec.ledger, args.spec.request ?? {});
        if (act === "research_lra_stage") {
          const req = { ...(args.spec.request ?? {}) };
          if (req.folder) req.folder = resolveContainedPath(req.folder, { mustExist: true, directory: true, allowTemp: args.allow_temp === true });
          return await executeResearchLiteratureWithLra(args.spec.handoff, req);
        }
        if (act === "integration_preflight") return await executeCompatibilityPreflight(args.spec.record, args.spec.review ?? {});
        if (act === "repository_discovery") return await executeRepositoryCatalogDiscovery(args.spec.query ?? "");
        if (act === "accountability_report") return buildExecutionAccountabilityReport(args.spec.ledger, args.spec.receipts ?? []);
        throw Error(`UNSUPPORTED_ACTION: ${act}`);
      }
      return args.spec.study_evidence === undefined ? academicEvidenceAudit(args.spec) : auditStudyEvidence(args.spec.study_evidence);
    }
    case "sirag_review_flow": {
      const act = args.spec?.action;
      if (act !== undefined) {
        if (act === "sample_exclusions") return sampleDualExclusionsForAudit(args.spec);
        if (act === "calibration") return evaluateScreeningCalibration(args.spec);
        if (act === "dedupe_records") return runPythonScript("prisma_dedupe_and_flow.py", ["--stdin-json"], JSON.stringify({ action: "dedupe", sources: args.spec.sources ?? [] }));
        if (act === "prisma_flow_render") return runPythonScript("prisma_dedupe_and_flow.py", ["--stdin-json"], JSON.stringify({ action: "prisma_flow", spec: args.spec.prisma_spec ?? args.spec, format: args.spec.format ?? "mermaid", allow_unlogged: args.spec.allow_unlogged === true }));
        if (act === "near_miss_recheck") return detectNearMissExclusions(args.spec.records, args.spec.keyword_groups);
        if (act === "human_overrides") return applyHumanOverrides(args.spec.records, args.spec.overrides);
        if (act === "label_code_check") return validateLabelCodeConsistency(args.spec.decisions, args.spec.allowed_exclusion_codes);
        if (act === "prompt_injection_scan") return flagPromptInjectionInRecords(args.spec.records);
        throw Error(`UNSUPPORTED_ACTION: ${act}`);
      }
      return reviewFlow(args.spec);
    }
    case "sirag_export_references":
      return args.spec.restore ? restoreReferenceExport(args.spec.restore) : exportReferences(args.spec.records, args.spec.options);
    case "sirag_verify_reference": {
      if (args.spec?.action !== undefined) {
        const vact = args.spec.action;
        if (vact === "bib_lint") return runPythonScript("bib_hygiene.py", ["--stdin-json"], JSON.stringify({ action: "lint", bib_text: args.spec.bib_text ?? "" }));
        if (vact === "convert_refs") return runPythonScript("bib_hygiene.py", ["--stdin-json"], JSON.stringify({ action: "convert", content: args.spec.content ?? "", source_format: args.spec.source_format ?? "bibtex", target_format: args.spec.target_format ?? "csl-json" }));
        if (vact === "fulltext_status") return runPythonScript("bib_hygiene.py", ["--stdin-json"], JSON.stringify({ action: "fulltext_status", records: args.spec.records ?? [], local_files: args.spec.local_files ?? [] }));
        if (vact === "multi_source_bib_verify") {
          const eff = narrowMcpPublicContract(args, args.spec.contract ?? args.contract);
          const netOk = args.spec.network_approved === true && eff?.network_policy === "ALLOW";
          return runPythonScript("citation_verifier_batch.py", ["--stdin-json"], JSON.stringify({ ...args.spec, network_approved: netOk }));
        }
        throw Error(`UNSUPPORTED_ACTION: ${vact}`);
      }
      const { annotation_target_path, write_approved, references, options, contract } = args.spec;
      const wantsFile = annotation_target_path !== undefined;
      let target = null;
      if (wantsFile) {
        if (!Array.isArray(references) || write_approved !== true || typeof annotation_target_path !== "string" ||
            path.extname(annotation_target_path).toLowerCase() !== ".json") {
          throw Error("A batch, explicit write approval and a new local JSON path are required for annotation");
        }
        const effective = contract ?? options?.contract;
        if (effective && (Object.hasOwn(effective,"permissions_v10") || Object.hasOwn(effective,"scope_v10")) && !allowAction(effective,"write")) throw Error("Annotation write forbidden by current task contract");
        target = resolveContainedPath(annotation_target_path);
        if (existsSync(target)) throw Error("Annotation target already exists");
        // Reject an existing target before any external lookup; exclusive creation
        // below also rejects a target created concurrently.
      }
      if (Array.isArray(references)) {
        const result = await verifyBibliographyBatch(references, { ...options, annotate:wantsFile || options?.annotate,
          contract:narrowMcpPublicContract(args,contract ?? options?.contract ?? args.contract) });
        if (options?.card_contexts !== undefined) {
          if (!Array.isArray(options.card_contexts) || options.card_contexts.length !== references.length) {
            throw Error("Supply one citation card context per requested reference");
          }
          result.citation_cards = references.map((reference, index) =>
            citationCardFromBibliography(reference, result.results[index], options.card_contexts[index]));
        }
        if (target) {
          writeFileSync(target, JSON.stringify({references:result.annotated_references}, null, 2)+"\n",
            {encoding:"utf8",flag:"wx"});
          return {...result,annotation_path:target};
        }
        return result;
      }
      return await fetchCrossref(args.spec.expected, narrowMcpPublicContract(args,args.spec.contract ?? args.contract));
    }
    case "sirag_verify_claim_support": {
      const {claim, source, local_evidence:local} = args.spec;
      if (local === undefined) return verifyClaimSupport(claim, source);
      if (local?.read_approved !== true || !v10McpContracts(args).length) {
        throw Error("Claim evidence reread requires local read authorization and a V10 contract");
      }
      if (typeof source?.quote !== "string" || source.quote.trim().length < 3) throw Error("Evidence quote required");
      requireV10McpAction(args, "run");
      requireV10McpPath(args, local.source_path, "read");
      const input = resolveContainedPath(local.source_path, {mustExist:true, allowTemp:args.allow_temp === true});
      const extraction = runPythonScript("academic_fulltext.py", [], JSON.stringify({
        source_path:input, work_id:source.work_id, edition_id:source.edition_id, digital_copy_id:source.digital_copy_id,
        rights:local.rights, expected_sha256:source.document_sha256, quote:source.quote, include_text:false, limit:250
      }));
      return verifyBoundClaimSupport(claim, source, extraction);
    }
    case "sirag_review_reporting":
      if (args.spec?.action === "ai_disclosure") return buildAiDisclosureRecord(args.spec);
      return checkReportingChecklist(args.spec.type, args.spec.checklist_text, args.spec.metadata);
    case "sirag_supervision": {
      const {action, project, item_id, payload} = args.spec;
      if (action === "start") return {project:initSupervisionProject(payload)};
      if (action === "add_round") return {project:addSupervisionRound(project, payload)};
      if (action === "verify_action") return verifyActionItemClosure(project, item_id, payload);
      if (action === "decompose_comments") return decomposeReviewerComments(payload?.comments ?? args.spec.comments, payload ?? args.spec);
      if (action === "blind_rereview") return auditRevisionBeforeAuthorLetter(payload ?? args.spec);
      throw Error("Unknown supervision action");
    }
    case "sirag_audit_long_pdf": {
      const {read_authorized, source_path, chapter_ranges, expected_sha256, max_batches_to_read, profile_id} = args.spec;
      if (read_authorized !== true) throw Error("Explicit authorization to read this PDF is required");
      const source = resolveContainedPath(source_path, {mustExist:true});
      return runPythonScript("long_document_engine.py", [], JSON.stringify({source_path:source,
        chapter_ranges, expected_sha256, max_batches_to_read, profile_id}));
    }
    case "sirag_repair_academic_numbering": {
      const {source_path, plan, target_path, write_approved} = args.spec;
      const source = resolveContainedPath(source_path,{mustExist:true});
      if (!plan && target_path === undefined) return runPythonScript("academic_document_repair.py",[source]);
      if (plan?.scope !== "numbering-repair" || plan.approved !== true) throw Error("Reviewed numbering-only plan required");
      const target = reviewOutputPath(source,target_path,write_approved);
      return runWithReviewFile("academic_document_repair.py",plan,
        review=>[source,"--plan",review,"--target",target]);
    }
    case "sirag_apply_advisory_edits": {
      const {session_state, issue_ids, source_path, target_path, mode, write_approved} = args.spec;
      const session = migrateSession(session_state);
      const records = approvedEdits(session,issue_ids,session.active);
      const source = resolveContainedPath(source_path,{mustExist:true});
      const target = reviewOutputPath(source,target_path,write_approved);
      const result = runWithReviewFile("advisory_apply.py",records,
        review=>[source,target,review,"--mode",mode??"clean","--approved"]);
      const next = result.applied_ids?.length && result.output_sha256 !== session.active
        ? recordVersion(session,{id:path.basename(target),sha256:result.output_sha256,
          source_sha256:session.active,applied_ids:result.applied_ids,verification:"STRUCTURAL_ONLY"})
        : session;
      return {...result,session_state:next};
    }
    case "sirag_search_methods":
      return searchMethods(getMethodCards(), args.query, { limit: args.limit ?? 12 });
    case "sirag_lookup_knowledge": {
      const local = args.query?.shamela;
      const article = args.query?.europe_pmc;
      const copernicus = args.query?.copernicus_oai;
      const plos = args.query?.plos_jats;
      const fulltext = args.query?.academic_fulltext;
      const index = args.query?.academic_index;
      const alkp = args.query?.alkp ?? args.query?.linguistic_pack;
      if ([local, article, copernicus, plos, fulltext, index, alkp, args.query?.source_inventory].filter(value=>value !== undefined).length > 1) {
        throw Error("Choose one knowledge lookup scope");
      }
      if (alkp !== undefined) {
        if (String(alkp.mode || "AUTO").toUpperCase() === "OFF") {
          return { status_v14: "NOT_RUN", mode: "OFF", reason: "ALKP disabled", rules: [], lessons: [], disputed_variants: [] };
        }
        return await runBridgeAction("alkp_retrieve", {
          query: alkp.query ?? alkp.text ?? "",
          scope: alkp.scope ?? { category: alkp.category ?? alkp.bank_id, include_lesson_markdown: alkp.include_lesson_markdown === true },
          budget: alkp.budget,
          mode: alkp.mode ?? "AUTO",
          limit: alkp.limit ?? 8,
          contracts: v10McpContracts(args)
        });
      }
      if (fulltext !== undefined || index !== undefined) {
        const input = fulltext ?? index;
        if (input?.read_approved !== true || !v10McpContracts(args).length) {
          throw Error("Academic lookup requires explicit local read authorization and a V10 contract");
        }
        requireV10McpAction(args, "run");
        requireV10McpPath(args, input.source_path, "read");
        const source = resolveContainedPath(input.source_path, {mustExist:true, allowTemp:args.allow_temp === true});
        if (fulltext !== undefined) {
          return runPythonScript("academic_fulltext.py", [], JSON.stringify({...fulltext, source_path:source}));
        }
        const scope = args.query?.permitted_source_ids ?? args.query?.permitted_source_scope;
        return runPythonScript("academic_source_index.py", ["--search-json"], JSON.stringify({
          ...index, source_path:source, permitted_source_ids:scope
        }));
      }
      if (article !== undefined || copernicus !== undefined || plos !== undefined) {
        const input = article ?? copernicus ?? plos;
        if (input?.approve_public_read !== true) return {status:"BLOCKED_EXTERNAL", reason:"PUBLIC_READ_NOT_APPROVED"};
        requireV10McpAction(args, "run");
        if (v10McpContracts(args).some(contract=>!allowPublicOperation(contract, "read_public"))) {
          throw Error("V10 public article read forbidden");
        }
        if (copernicus !== undefined) {
          return runPythonScript("scientific_jats.py", ["--copernicus-json"], JSON.stringify({
            identifier:input.identifier, doi:input.doi, quote:input.quote, approve_public_read:true
          }));
        }
        if (plos !== undefined) {
          return runPythonScript("scientific_jats.py", ["--plos-json"], JSON.stringify({
            doi:input.doi, quote:input.quote, approve_public_read:true
          }));
        }
        return runPythonScript("scientific_jats.py", ["--europe-pmc-json"], JSON.stringify({
          pmcid:input.pmcid, quote:input.quote, approve_public_read:true
        }));
      }
      if (local !== undefined) {
        if (local?.read_approved !== true || !v10McpContracts(args).length) {
          throw Error("Shamela lookup requires explicit local read authorization and a V10 contract");
        }
        requireV10McpAction(args, "run");
        requireV10McpPath(args, local.source_path, "read");
        const source = resolveContainedPath(local.source_path, {mustExist:true, allowTemp:args.allow_temp === true});
        return runPythonScript("shamela_bridge.py", ["--json"], JSON.stringify({
          ...local, source_path: source, contracts: v10McpContracts(args)
        }));
      }
      return queryAcademicAndGeoKnowledge(args.query);
    }
    case "sirag_term_consistency":
      return checkTermConsistency(args.text, args.preferred_terms ?? {});
    case "sirag_session_charter": {
      const sess = migrateSession(args.session_state);
      if (args.action === "set") {
        const next = setSessionCharter(sess, args.payload ?? {});
        return { session_state: next, charter: getSessionCharter(next).charter };
      }
      if (args.action === "get") return getSessionCharter(sess);
      if (args.action === "log_assumption") {
        const next = recordDelegatedAssumption(sess, args.payload ?? {});
        return { session_state: next, assumptions: next.assumptions };
      }
      return checkDelegatedStopGate(sess, args.payload ?? {});
    }
    case "sirag_numeric_consistency": {
      const nact = args.action ?? args.payload?.action;
      if (nact === "stat_assumptions") return runPythonScript("stat_assumption_audit.py", ["--stdin-json"], JSON.stringify({ action: "assumptions", ...(args.payload ?? args) }));
      if (nact === "stat_power") return runPythonScript("stat_assumption_audit.py", ["--stdin-json"], JSON.stringify({ action: "power", ...(args.payload ?? args) }));
      if (nact === "audit_units") return runPythonScript("units_uncertainty_audit.py", ["--stdin-json"], JSON.stringify({ action: "audit_units", ...(args.payload ?? args) }));
      if (nact === "propagate_uncertainty") return runPythonScript("units_uncertainty_audit.py", ["--stdin-json"], JSON.stringify({ action: "propagate", ...(args.payload ?? args) }));
      return runPythonScript("numeric_consistency.py", [], JSON.stringify(args.payload ?? {}));
    }
    case "sirag_multi_layer_review":
      return runMultiLayerReview(args.doc, args.options ?? {});
    case "sirag_examiner_review":
      if (args.action === "viva") return evaluateVivaAnswer(args);
      if (args.action === "viva_session") return runVivaSession(args);
      if (args.action === "reconcile_re") return reconcileReviewAndExaminer(args.r_output, args.e_output);
      return runExaminerCritique(args.doc, args.options ?? {});
    case "sirag_advisory_session":
      return handleAdvisorySession(args);
    case "sirag_review_manuscript":
      return handleReviewManuscript(args.session_state === undefined ? args :
        manuscriptReviewHandoff(migrateSession(args.session_state), args, REVIEW_SUPPORTED_CATEGORIES));
    case "sirag_build_formatted_docx":
      return handleBuildFormattedDocx(args);
    case "sirag_diacritize_arabic":
      return await runBridgeAction("dia", args);
    case "sirag_translate_audit":
      return await runBridgeAction("tr_audit", args);
    case "sirag_translation_memory":
      return await runBridgeAction("tm", args);
    case "sirag_benchmark_status":
      return await runBridgeAction("benchmark_status", args);
    case "sirag_geolex_lookup":
      return await runBridgeAction("geolex", args);
    case "sirag_resolve_entity":
      return await runBridgeAction("resolve_entity", args);
    case "sirag_compute_equation":
      requireV10McpAction(args,"run");
      return safeEquation(args.equation_id, args.variables);
    case "sirag_domain_qa":
      return await runBridgeAction("domain_qa", args);
    case "sirag_extract_task_contract":
      return extractTaskContract(args?.prompt, args?.options || {});
    case "sirag_export_provenance": {
      const spec = args?.run_spec || {};
      const runId = String(spec.run_id || "run-001");
      const inputs = Array.isArray(spec.inputs) ? spec.inputs : [];
      const outputs = Array.isArray(spec.outputs) ? spec.outputs : [];
      const methodLedger = Array.isArray(spec.method_ledger)
        ? spec.method_ledger
            .filter(item => item && typeof item === "object")
            .map(item => {
              if (item.level && !STUDY_METHOD_LEVELS.includes(item.level)) {
                throw Error(`Unsupported method_ledger level: ${item.level}`);
              }
              if (typeof item.geolex_concept_id === "string" && item.geolex_concept_id.startsWith("sirag:geolex:al-")) {
                const resolved = resolveCanonicalGeolexConcept(item.geolex_concept_id);
                return { ...item, geolex_concept_id: resolved.geolex_concept_id || item.geolex_concept_id };
              }
              return item;
            })
        : [];
      const activityProps = {
        "sirag:method": spec.method || "unknown",
        "sirag:tool_version": SERVER_INFO.version,
        ...(methodLedger.length ? { "sirag:method_ledger": methodLedger } : {})
      };
      return {
        w3c_prov: {
          prefix: { sirag: "https://ahmadibrahim4geo.github.io/SIRAG/prov/", prov: "http://www.w3.org/ns/prov#" },
          activity: { [`sirag:activity/${runId}`]: activityProps },
          inputs: inputs.map(String),
          outputs: outputs.map(String),
          ...(methodLedger.length ? { method_ledger: methodLedger } : {})
        },
        ro_crate: {
          "@context": "https://w3id.org/ro/crate/1.1/context",
          license: spec.license || "MIT",
          parts: outputs.map(String),
          ...(methodLedger.length ? { method_ledger: methodLedger } : {})
        }
      };
    }
    case "sirag_reduce_content": {
      const allowTemp = args.allow_temp === true;
      const srcPath = resolveContainedPath(args.source_path, { mustExist: true, allowTemp });
      const act = args.action || "analyze";
      if (act === "analyze") {
        return runPythonScript("acr_document_engine.py", ["--analyze-docx", srcPath]);
      }
      if (args.write_approved !== true) {
        throw Error("Explicit write_approved=true required before applying ACR edits to a new DOCX copy");
      }
      if (!args.target_path) {
        throw Error("Explicit new target_path required for ACR apply mode");
      }
      if (!Array.isArray(args.approved_issue_ids) || !args.approved_issue_ids.length) {
        throw Error("Explicit non-empty approved_issue_ids array required for ACR apply mode");
      }
      const tgtPath = resolveContainedPath(args.target_path, { mustExist: false, allowTemp });
      const cliArgs = ["--apply-docx", srcPath, "--target", tgtPath, "--approved-ids", ...args.approved_issue_ids.map(String)];
      if (args.expected_sha256) cliArgs.push("--expected-sha256", String(args.expected_sha256));
      return runPythonScript("acr_document_engine.py", cliArgs);
    }
    case "sirag_similarity_audit": {
      const allowTemp = args.allow_temp === true;
      const srcPath = resolveContainedPath(args.source_path, { mustExist: true, allowTemp });
      const cliArgs = [srcPath];
      if (args.corpus_dir) {
        const cdir = resolveContainedPath(args.corpus_dir, { mustExist: true, allowTemp, directory: true });
        cliArgs.push("--corpus-dir", cdir);
      }
      if (Number.isInteger(args.shingle_k)) cliArgs.push("--shingle-k", String(args.shingle_k));
      if (typeof args.quote_cap === "number") cliArgs.push("--quote-cap", String(args.quote_cap));
      return runPythonScript("similarity_engine.py", cliArgs);
    }
    case "sirag_geo_capabilities": {
      if (args.validate_registry === true) {
        return validateGeospatialRegistry();
      }
      if (typeof args.query !== "string" || !args.query.trim()) {
        throw Error("query string or validate_registry=true required");
      }
      return discoverCapabilities(args.query, {
        limit: args.limit ?? 5,
        domain: args.domain ?? null,
        offline_only: args.offline_only === true,
        allow_network: args.allow_network === true,
      });
    }
    case "sirag_geo_plan": {
      if (!args.plan || typeof args.plan !== "object" || Array.isArray(args.plan)) {
        throw Error("Explicit GeoResearchPlan object required");
      }
      return runPythonScript("geo_research_plan.py", [], JSON.stringify({ ...args.plan, _compiler_mode: "compile" }));
    }
    case "sirag_geo_execute": {
      const act = args.action;
      if (act === "authorize") {
        return authorizeGeoExecution(args.request ?? {}, {
          contract: args.contract ?? null,
          scope_v10: args.scope_v10 ?? null,
          delegation: args.delegation ?? null,
        });
      }
      if (act === "execute_probe") {
        return runPythonScript("geospatial_capabilities.py", []);
      }
      if (act === "validate_crs") {
        const req = args.request ?? {};
        const auth = authorizeGeoExecution({ ...req, required_capability_id: "geo.crs.reproject" }, {
          contract: args.contract ?? null,
          scope_v10: args.scope_v10 ?? null,
        });
        if (!auth.authorized) return auth;
        const payload = JSON.stringify({
          source_crs: req.source_crs,
          target_crs: req.target_crs,
          required_accuracy_m: req.required_accuracy_m ?? null,
          allow_ballpark: req.allow_ballpark === true,
        });
        return runPythonScript("geodesy_precision.py", ["--inspect-stdin"], payload);
      }
      if (act === "run_status") {
        if (!args.workspace_root || !args.run_id) throw Error("workspace_root and run_id required");
        const ws = resolveContainedPath(args.workspace_root, { mustExist: true, directory: true, allowTemp: args.allow_temp === true });
        return runPythonScript("geospatial_run_store.py", ["--workspace", ws, "--run-id", String(args.run_id)]);
      }
      if (act === "execute_recipe") {
        if (!args.recipe_id || !args.workspace_root) throw Error("recipe_id and workspace_root required");
        const ws = resolveContainedPath(args.workspace_root, { mustExist: true, directory: true, allowTemp: args.allow_temp === true });
        const req = args.request ?? {};
        const auth = authorizeGeoExecution({ ...req, required_capability_id: req.required_capability_id || "geo.hydrology.watershed" }, {
          contract: args.contract ?? null,
          scope_v10: args.scope_v10 ?? null,
          delegation: args.delegation ?? null,
        });
        if (!auth.authorized) return auth;
        return runPythonScript("geo_recipes.py", ["--execute-stdin"], JSON.stringify({
          recipe_id: String(args.recipe_id),
          workspace_root: ws,
          aoi_name: req.aoi_name || "AOI",
          crs: req.crs || "EPSG:32636",
          vertical_datum: req.vertical_datum || "EGM2008",
          parameters: req.parameters || {},
          run_id: args.run_id || null,
        }));
      }
      if (act === "execute_plan") {
        if (!args.plan || typeof args.plan !== "object" || Array.isArray(args.plan)) {
          throw Error("Explicit GeoResearchPlan object required");
        }
        const compiled = runPythonScript("geo_research_plan.py", [], JSON.stringify({ ...args.plan, _compiler_mode: "compile" }));
        if (!compiled.execution_allowed) {
          return { status: compiled.status || "BLOCKED", execution_allowed: false, compiled };
        }
        const auth = authorizeGeoExecution({ ...(args.request ?? {}), required_capability_id: compiled.compiled_steps?.[0]?.capability_id || "geo.basic_operations.buffer" }, {
          contract: args.contract ?? null,
          scope_v10: args.scope_v10 ?? null,
          delegation: args.delegation ?? null,
        });
        if (!auth.authorized) return auth;
        return { status: "PLAN_AUTHORIZED_FOR_EXECUTION", execution_allowed: true, compiled, authorization: auth };
      }
      if (act === "crs_measurement_guard") {
        return runPythonScript("crs_measurement_guard.py", ["--stdin-json"], JSON.stringify(args.request ?? {}));
      }
      if (act === "eo_calibration_detection") {
        return runPythonScript("eo_calibration_and_detection.py", ["--stdin-json"], JSON.stringify(args.request ?? {}));
      }
      if (act === "ecmwf_climate") {
        return runPythonScript("ecmwf_climate_adapter.py", ["--stdin-json"], JSON.stringify(args.request ?? {}));
      }
      throw Error(`Unsupported sirag_geo_execute action: ${act}`);
    }
    default:
      throw Object.assign(new Error(`Unknown tool: ${name}`), { code: -32601 });
  }
}

export async function handleRpcMessage(msg) {
  if (!msg || typeof msg !== "object" || msg.jsonrpc !== "2.0" || typeof msg.method !== "string") {
    return { jsonrpc: "2.0", id: msg?.id ?? null, error: { code: -32600, message: "Invalid JSON-RPC 2.0 request" } };
  }
  const hasId = Object.hasOwn(msg, "id") && msg.id !== null;
  if (msg.method === "notifications/initialized" || msg.method === "notifications/cancelled") {
    return null;
  }
  try {
    if (msg.method === "initialize") {
      const reqVer = msg?.params?.protocolVersion;
      const protocolVersion = SUPPORTED_PROTOCOL_VERSIONS.has(reqVer) ? reqVer : PROTOCOL_VERSION;
      const taskNeg = negotiateMcpTasksCapability(msg?.params?.capabilities || {});
      const capabilities = taskNeg.negotiated
        ? { tools: {}, experimental: { "io.modelcontextprotocol/tasks": { supported: true, mode: taskNeg.mode } } }
        : { tools: {} };
      return {
        jsonrpc: "2.0",
        id: msg.id,
        result: { protocolVersion, capabilities, serverInfo: SERVER_INFO }
      };
    }
    if (msg.method === "ping") {
      return { jsonrpc: "2.0", id: msg.id, result: {} };
    }
    if (msg.method === "tools/list") {
      return { jsonrpc: "2.0", id: msg.id, result: { tools: MCP_TOOLS } };
    }
    if (msg.method === "tools/call") {
      const toolName = msg.params?.name;
      const toolArgs = msg.params?.arguments ?? {};
      const data = await callMcpTool(toolName, toolArgs);
      return {
        jsonrpc: "2.0",
        id: msg.id,
        result: {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
          isError: false
        }
      };
    }
    if (!hasId) return null;
    return { jsonrpc: "2.0", id: msg.id, error: { code: -32601, message: `Method not found: ${msg.method}` } };
  } catch (err) {
    if (msg.method === "tools/call" && err.code !== -32601) {
      return {
        jsonrpc: "2.0",
        id: msg.id,
        result: {
          content: [{ type: "text", text: JSON.stringify({ error: err.message }) }],
          isError: true
        }
      };
    }
    return { jsonrpc: "2.0", id: msg.id ?? null, error: { code: err.code || -32603, message: err.message } };
  }
}

export function startStdioServer() {
  const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  let inFlight = Promise.resolve();
  rl.on("line", line => {
    const trimmed = line.trim();
    if (!trimmed) return;
    inFlight = inFlight.then(async () => {
      let resp;
      try {
        const parsed = JSON.parse(trimmed);
        resp = await handleRpcMessage(parsed);
      } catch {
        resp = { jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } };
      }
      if (resp) process.stdout.write(JSON.stringify(resp) + "\n");
    });
  });
  rl.on("close", () => {
    inFlight.finally(() => pythonBridgeWorker.shutdown());
  });
}

if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url))) {
  startStdioServer();
}

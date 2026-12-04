import { lstatSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import os from "node:os";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";

import { catalogCandidates } from "./geodata_discovery.mjs";
import { dataSourceProduct, discoverDataSourceProduct } from "./source_products.mjs";
import { discoverLiteratureMulti } from "./literature_discovery.mjs";
import { ACADEMIC_GENRES, auditSourceReport, auditAcademicText, detectRhetoricAndSyntaxAlerts, planPageBudget, buildSourceLearningMatrix } from "./academic_rigor.mjs";
import { queryAcademicAndGeoKnowledge } from "../core/knowledge-router/lookup.mjs";
import { checkTermConsistency } from "./multilingual.mjs";
import { academicEvidenceAudit } from "./academic_evidence.mjs";
import { reviewFlow } from "./systematic_review_flow.mjs";
import { exportReferences } from "./references.mjs";
import { verifyBibliographyBatch } from "./citation_integrity.mjs";
import { compareFormulations } from "./advisor_engine.mjs";
import { runMultiLayerReview } from "../core/role-router/document-map.mjs";
import { runExaminerCritique, evaluateVivaAnswer, reconcileReviewAndExaminer } from "../core/role-router/examiner.mjs";
import { fetchCrossref } from "./crossref.mjs";
import { searchMethods } from "./method_index.mjs";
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
const SERVER_INFO = { name: "sirag-mcp", version: "0.9.0-rc" };
const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

let cachedMethods = null;
function getMethodCards() {
  if (!cachedMethods) {
    cachedMethods = JSON.parse(readFileSync(new URL("../knowledge/methodologies/plan-method-index.json", import.meta.url), "utf8"));
  }
  return cachedMethods;
}

function resolveContainedPath(rawPath, { mustExist = false, allowTemp = false, directory = false } = {}) {
  if (typeof rawPath !== "string" || !rawPath.trim() || rawPath.includes("\0")) {
    throw Error("Valid non-empty relative or contained file path required");
  }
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
    const lst = lstatSync(abs);
    if (lst.isSymbolicLink() || !(directory ? lst.isDirectory() : lst.isFile())) throw Error("Expected a regular file or authorized directory without symlinks");
    const real = realpathSync(abs);
    if (!isAllowed(real)) throw Error("Path escapes authorized workspace boundary");
    return real;
  }

  const parentDir = path.dirname(abs);
  const parentReal = realpathSync(parentDir);
  if (!isAllowed(path.join(parentReal, path.basename(abs)))) {
    throw Error("Target path escapes authorized workspace boundary");
  }
  return path.join(parentReal, path.basename(abs));
}

function workspaceRoot() {
  const configured = process.env.SIRAG_WORKSPACE_ROOT;
  if (!configured) return realpathSync(REPO_ROOT);
  if (!path.isAbsolute(configured)) throw Error("SIRAG_WORKSPACE_ROOT must be an authorized absolute workspace path");
  const root = realpathSync(configured);
  if (root === path.parse(root).root || !lstatSync(root).isDirectory()) throw Error("Expected a project workspace directory");
  return root;
}

const REVIEW_CATEGORIES = ["spelling", "grammar", "punctuation", "style"];

function runPythonScript(scriptName, args, input) {
  const scriptPath = path.join(REPO_ROOT, "scripts", scriptName);
  const configured = process.env.SIRAG_PYTHON;
  if (configured && !path.isAbsolute(configured)) throw Error("SIRAG_PYTHON must be an absolute executable path");
  const bins = configured ? [[configured]] : process.platform === "win32" ? [["python"], ["py", "-3"], ["python3"]] : [["python3"], ["python"]];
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
      errors.push(res.error.code);
      continue;
    }
    if (res.error) throw res.error;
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
    description: "Inventory an authorized workspace folder and optionally return bounded excerpts with exact local locators. Use only for a folder the researcher explicitly provided for inspection.",
    inputSchema: { type: "object", properties: { folder: { type: "string" }, read_authorized: { type: "boolean" }, include_text: { type: "boolean" }, session_state: { type: "object" } }, required: ["folder", "read_authorized"] }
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
    description: "Run multi-provider scholarly metadata discovery across Crossref, OpenAlex, and DOAJ. Fails closed unless approve_network=true and query_contains_private_data=false.",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string", description: "Public academic search query." },
        providers: { type: "array", items: { type: "string", enum: ["crossref", "openalex", "doaj"] } },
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
    description: "Search SIRAG's 101 bilingual geographic and statistical methodology cards.",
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
    description: "Retrieve contextual grammar, phrase frames, source-reviewed reference guidance, claim-strength rules, section models, bilingual concepts, and GRI cartographic/method guidance for AcademicKnowledgeQuery.",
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
        action: { type: "string", enum: ["critique", "viva", "reconcile_re"] },
        doc: {},
        options: { type: "object" },
        qid: { type: "string" },
        answer_text: { type: "string" },
        manuscript_text: { type: "string" },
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
    description: "Manage bidirectional SIRAG advisory dialogue state (Quick/Guided/Expert, Goal Card, font choices, mid-session Q&A, delegations). Uses stateless state pass-through unless consent=true + session_dir outside Git are supplied.",
    inputSchema: {
      type: "object",
      properties: {
        action: { type: "string", enum: ["start", "summary", "academic_product", "propose_outline", "decide_outline", "record_role", "scope", "attach_document", "mark_intake_asked", "dialogue_mode", "goal_card", "answer", "delegate", "propose_question", "mark_asked", "answer_dialogue", "font_profile", "user_turn", "viewpoint", "record_issue", "decision", "approved_edits"] },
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
    description: "Review raw text or an authorized .docx manuscript via SIRAG's unified spelling/grammar/rhetoric/redline engine. File output modes require write_approved=true and an explicit new target_path.",
    inputSchema: {
      type: "object",
      properties: {
        source_path: { type: "string" },
        session_state: { type: "object" },
        text: { type: "string" },
        mode: { type: "string", enum: ["audit", "mark-red", "red-comments", "track", "corrected-copy", "corrected-paragraphs"] },
        target_path: { type: "string" },
        categories: { type: "array", minItems: 1, uniqueItems: true, items: { type: "string", enum: REVIEW_CATEGORIES } },
        include_style: { type: "boolean" },
        paragraph_indices: { type: "array", minItems: 1, maxItems: 500, uniqueItems: true, items: { type: "integer", minimum: 0 } },
        expected_sha256: { type: "string", pattern: "^[0-9a-fA-F]{64}$" },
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
        spec: { type: "object" },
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
        mode: { type: "string", enum: ["D0", "D1", "D2", "D3", "D4", "D5"] },
        protected_spans: { type: "array", items: { type: "string" } },
        remove_policy: { type: "string", enum: ["all", "keep_shadda", "keep_tanwin", "custom"] },
        allow_mark_correction: { type: "boolean" },
        custom_scope: { type: "object" },
        brief: { type: "object" }
      },
      required: ["text"]
    }
  },
  {
    name: "sirag_translate_audit",
    description: "Run SIRAG Scientific Translation S0-S8 audit (contextual numbers/entity swaps, units, claim strength, negation, locked glossary inflections, BiDi, MQM scoring, and optional S6b DIA).",
    inputSchema: {
      type: "object",
      properties: {
        source_text: { type: "string" },
        target_text: { type: "string" },
        direction: { type: "string" },
        protected_spans: { type: "array", items: { type: "string" } },
        project_glossary: { type: "array", items: { type: "object" } },
        locked_entities: { type: "array", items: { type: "object" } },
        requested_level: { type: "string", enum: ["L0", "L1", "L2", "L3"] },
        target_diacritization_mode: { type: "string", enum: ["D0", "D1", "D2", "D3", "D4", "D5"] },
        mqm_profile: { type: "string", enum: ["SIRAG-MQM-derived-1-5-10", "MQM-0-1-5-25"] }
      },
      required: ["source_text", "target_text"]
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
  ...[
    ["sirag_audit_academic_evidence", "Validate claim, paragraph, source and objective links in a supplied evidence ledger."],
    ["sirag_review_flow", "Reconcile supplied systematic review searches, records, reports and studies."],
    ["sirag_export_references", "Export supplied reference records as draft RIS, BibTeX and CSL JSON."],
    ["sirag_verify_reference", "Verify a public DOI's metadata with Crossref when the supplied contract allows network access."]
  ].map(([name, description]) => ({
    name,
    description,
    inputSchema: { type: "object", properties: { spec: { type: "object" } }, required: ["spec"] }
  }))
];

function handleAdvisorySession(args) {
  const action = args.action;
  const payload = args.payload ?? {};
  const saveWanted = Boolean(args.session_dir);
  const readEvidence = file => readRoleResult(resolveContainedPath(file, {mustExist:true,allowTemp:args.allow_temp === true}));
  if (saveWanted && args.consent !== true) {
    throw Error("Explicit consent=true required before writing private advisory session snapshots");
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
  const categories = args.categories ?? REVIEW_CATEGORIES;
  if (!Array.isArray(categories) || !categories.length || categories.some(category => !REVIEW_CATEGORIES.includes(category)) || new Set(categories).size !== categories.length) {
    throw Error("Supply unique supported review categories");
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
    try {
      return { ...result, ...runPythonScript("unified_docx_review.py", ["-", "--categories", ...categories], args.text), coverage: "LOCAL_RULES_ONLY" };
    } catch (err) {
      if (!["SIRAG_PYTHON_UNAVAILABLE", "SIRAG_DOCUMENT_DEPENDENCY_UNAVAILABLE"].includes(err.code)) throw err;
      return { ...result, status: args.categories ? "PARTIAL" : result.status, findings: [], coverage: "RHETORIC_RULES_ONLY", reason: err.message };
    }
  }

  if (!args.source_path) throw Error("source_path (.docx) or raw text required");
  const allowTemp = args.allow_temp === true;
  const srcPath = resolveContainedPath(args.source_path, { mustExist: true, allowTemp });
  const cliArgs = [srcPath, "--mode", mode];

  cliArgs.push("--categories", ...categories);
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

  if (mode !== "audit") {
    if (args.write_approved !== true) {
      throw Error("Explicit write_approved=true required before writing reviewed output file");
    }
    if (!args.target_path) {
      throw Error("Explicit new target_path required for non-audit output mode");
    }
    const tgtPath = resolveContainedPath(args.target_path, { mustExist: false, allowTemp });
    cliArgs.push("--target", tgtPath);
    if (["corrected-copy", "track", "corrected-paragraphs"].includes(mode)) {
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

export async function callMcpTool(name, args = {}) {
  switch (name) {
    case "sirag_data_source_product":
      return dataSourceProduct(handoffSpec(args, "source-product"));
    case "sirag_discover_data_sources":
      return discoverDataSourceProduct(handoffSpec(args, "discover"));
    case "sirag_read_source_folder": {
      if (args.read_authorized !== true) throw Error("Explicit researcher authorization to read the folder is required");
      if (args.session_state !== undefined) {
        const authorized = sessionSourceFolder(migrateSession(args.session_state));
        const root = workspaceRoot();
        if (typeof args.folder !== "string" || path.relative(path.resolve(root, authorized), path.resolve(root, args.folder)) !== "") {
          throw Error("Source folder differs from current session folder");
        }
      }
      const folder = resolveContainedPath(args.folder, { mustExist: true, directory: true });
      return runPythonScript("research_source_folder.py", args.include_text === true ? [folder, "--include-text"] : [folder]);
    }
    case "sirag_discover_geodata":
      return catalogCandidates(args.query, args.limit ?? 20, { access_tier: args.access_tier });
    case "sirag_discover_literature": {
      const approved = args.approve_network === true;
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
      return await discoverLiteratureMulti(args.query, contract, { providers: args.providers ?? ["crossref", "openalex", "doaj"], rows: args.rows ?? 10 });
    }
    case "sirag_audit_source_report":
      return auditSourceReport(args.spec);
    case "sirag_audit_academic_text":
      return auditAcademicText(args.doc);
    case "sirag_plan_page_budget":
      return planPageBudget(args);
    case "sirag_source_learning_plan":
      return buildSourceLearningMatrix(args.sources);
    case "sirag_audit_academic_evidence":
      return academicEvidenceAudit(args.spec);
    case "sirag_review_flow":
      return reviewFlow(args.spec);
    case "sirag_export_references":
      return exportReferences(args.spec.records, args.spec.options);
    case "sirag_verify_reference":
      return await fetchCrossref(args.spec.expected, args.spec.contract);
    case "sirag_search_methods":
      return searchMethods(getMethodCards(), args.query, { limit: args.limit ?? 12 });
    case "sirag_lookup_knowledge":
      return queryAcademicAndGeoKnowledge(args.query);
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
    case "sirag_numeric_consistency":
      return runPythonScript("numeric_consistency.py", [], JSON.stringify(args.payload ?? {}));
    case "sirag_multi_layer_review":
      return runMultiLayerReview(args.doc, args.options ?? {});
    case "sirag_examiner_review":
      if (args.action === "viva") return evaluateVivaAnswer(args);
      if (args.action === "reconcile_re") return reconcileReviewAndExaminer(args.r_output, args.e_output);
      return runExaminerCritique(args.doc, args.options ?? {});
    case "sirag_advisory_session":
      return handleAdvisorySession(args);
    case "sirag_review_manuscript":
      return handleReviewManuscript(args.session_state === undefined ? args :
        manuscriptReviewHandoff(migrateSession(args.session_state), args, REVIEW_CATEGORIES));
    case "sirag_build_formatted_docx":
      return handleBuildFormattedDocx(args);
    case "sirag_diacritize_arabic":
      return runPythonScript("tr_dia_mcp_bridge.py", [], JSON.stringify({ action: "dia", args }));
    case "sirag_translate_audit":
      return runPythonScript("tr_dia_mcp_bridge.py", [], JSON.stringify({ action: "tr_audit", args }));
    case "sirag_translation_memory":
      return runPythonScript("tr_dia_mcp_bridge.py", [], JSON.stringify({ action: "tm", args }));
    case "sirag_benchmark_status":
      return runPythonScript("tr_dia_mcp_bridge.py", [], JSON.stringify({ action: "benchmark_status", args }));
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
      return {
        jsonrpc: "2.0",
        id: msg.id,
        result: { protocolVersion: PROTOCOL_VERSION, capabilities: { tools: {} }, serverInfo: SERVER_INFO }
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
  rl.on("line", async line => {
    const trimmed = line.trim();
    if (!trimmed) return;
    let resp;
    try {
      const parsed = JSON.parse(trimmed);
      resp = await handleRpcMessage(parsed);
    } catch {
      resp = { jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } };
    }
    if (resp) process.stdout.write(JSON.stringify(resp) + "\n");
  });
}

if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url))) {
  startStdioServer();
}

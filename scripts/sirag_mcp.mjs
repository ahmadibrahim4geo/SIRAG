import { lstatSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import os from "node:os";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";

import { catalogCandidates } from "./geodata_discovery.mjs";
import { discoverLiteratureMulti } from "./literature_discovery.mjs";
import { auditSourceReport, auditAcademicText, planPageBudget, buildSourceLearningMatrix } from "./academic_rigor.mjs";
import { searchMethods } from "./method_index.mjs";
import {
  startSession,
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
  decide,
  sessionSummary
} from "../core/role-router/advisory-session.mjs";
import { saveSession, loadSession } from "./advisory_session.mjs";

const PROTOCOL_VERSION = "2024-11-05";
const SERVER_INFO = { name: "sirag-mcp", version: "0.4.0-dev" };
const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

let cachedMethods = null;
function getMethodCards() {
  if (!cachedMethods) {
    cachedMethods = JSON.parse(readFileSync(new URL("../knowledge/methodologies/plan-method-index.json", import.meta.url), "utf8"));
  }
  return cachedMethods;
}

function resolveContainedPath(rawPath, { mustExist = false, allowTemp = false } = {}) {
  if (typeof rawPath !== "string" || !rawPath.trim() || rawPath.includes("\0")) {
    throw Error("Valid non-empty relative or contained file path required");
  }
  const abs = path.isAbsolute(rawPath) ? path.resolve(rawPath) : path.resolve(REPO_ROOT, rawPath);
  const rootReal = realpathSync(REPO_ROOT);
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
    if (lst.isSymbolicLink() || !lst.isFile()) throw Error("Symlink or non-regular file refused");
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

function runPythonScript(scriptName, args) {
  const scriptPath = path.join(REPO_ROOT, "scripts", scriptName);
  const bins = process.platform === "win32" ? ["python", "python3"] : ["python3", "python"];
  let lastErr = null;
  for (const bin of bins) {
    const res = spawnSync(bin, [scriptPath, ...args], {
      cwd: REPO_ROOT,
      encoding: "utf8",
      shell: false,
      timeout: 45000,
      maxBuffer: 10 * 1024 * 1024
    });
    if (res.error && res.error.code === "ENOENT") {
      lastErr = res.error;
      continue;
    }
    if (res.error) throw res.error;
    if (res.status !== 0) {
      throw Error((res.stderr || res.stdout || `${scriptName} exited ${res.status}`).trim());
    }
    return JSON.parse(res.stdout);
  }
  throw Error(`Python runtime unavailable for ${scriptName}: ${lastErr?.message || "not found"}`);
}

export const MCP_TOOLS = [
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
        genre: { type: "string", enum: ["source-report", "research-paper", "thesis-chapter", "research-proposal", "literature-review", "scientific-review"] },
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
    name: "sirag_advisory_session",
    description: "Manage bidirectional SIRAG advisory dialogue state (Quick/Guided/Expert, Goal Card, font choices, mid-session Q&A, delegations). Uses stateless state pass-through unless consent=true + session_dir outside Git are supplied.",
    inputSchema: {
      type: "object",
      properties: {
        action: { type: "string", enum: ["start", "summary", "dialogue_mode", "goal_card", "answer", "delegate", "propose_question", "mark_asked", "answer_dialogue", "font_profile", "user_turn", "viewpoint", "decision"] },
        session_state: { type: "object" },
        session_dir: { type: "string", description: "Optional authorized private session dir outside Git (requires consent=true)." },
        revision: { type: "integer", minimum: 0 },
        payload: { type: "object" },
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
        text: { type: "string" },
        mode: { type: "string", enum: ["audit", "mark-red", "red-comments", "track", "corrected-copy", "corrected-paragraphs"] },
        target_path: { type: "string" },
        categories: { type: "array", items: { type: "string", enum: ["spelling", "grammar", "punctuation", "style"] } },
        include_style: { type: "boolean" },
        write_approved: { type: "boolean" },
        edits_approved: { type: "boolean" },
        allow_temp: { type: "boolean" }
      }
    }
  },
  {
    name: "sirag_build_formatted_docx",
    description: "Assemble a formatted RTL/LTR academic DOCX using rigor_to_docx.py and configurable profiles. Requires write_approved=true and explicit creation_approved/content_approved inside spec.",
    inputSchema: {
      type: "object",
      properties: {
        spec: { type: "object" },
        profile_id: { type: "string" },
        target_path: { type: "string" },
        write_approved: { type: "boolean" },
        allow_temp: { type: "boolean" }
      },
      required: ["spec", "target_path"]
    }
  }
];

function handleAdvisorySession(args) {
  const action = args.action;
  const payload = args.payload ?? {};
  const saveWanted = Boolean(args.session_dir);
  if (saveWanted && args.consent !== true) {
    throw Error("Explicit consent=true required before writing private advisory session snapshots");
  }

  let state = null;
  if (action === "start") {
    state = startSession({ ...payload, consent: args.consent === true && saveWanted });
    if (saveWanted) saveSession(args.session_dir, state, { create: true });
    return { summary: sessionSummary(state), session_state: state };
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
      return { summary: sessionSummary(state), session_state: state };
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
    case "decision":
      nextState = decide(state, payload.id, payload.decision, payload.replacement);
      break;
    default:
      throw Error(`Unsupported advisory action: ${action}`);
  }

  if (saveWanted && args.consent === true) {
    saveSession(args.session_dir, nextState);
  }
  return { summary: sessionSummary(nextState), session_state: nextState };
}

function handleReviewManuscript(args) {
  const mode = args.mode || "audit";
  if (typeof args.text === "string" && !args.source_path) {
    if (mode !== "audit") throw Error("Text-only input supports audit mode only; supply authorized DOCX for Word outputs");
    const alerts = auditAcademicText({
      genre: "source-report",
      title: "Text Audit Fragment",
      sections: [
        { id: "text", role: "methodology", heading: "Text", body: args.text },
        { id: "s", role: "sources", heading: "S", body: "Scope placeholder." },
        { id: "l", role: "limitations", heading: "L", body: "Text fragment only." }
      ]
    });
    return { status: "TEXT_AUDIT_ONLY", mode: "audit", rhetoric_alerts: alerts.rhetoric_alerts, word_count: alerts.word_count, note: "Raw text check completed without Python/DOCX binary manipulation." };
  }

  if (!args.source_path) throw Error("source_path (.docx) or raw text required");
  const allowTemp = args.allow_temp === true;
  const srcPath = resolveContainedPath(args.source_path, { mustExist: true, allowTemp });
  const cliArgs = [srcPath, "--mode", mode];

  if (args.categories?.length) {
    cliArgs.push("--categories", ...args.categories);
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

function handleBuildFormattedDocx(args) {
  if (args.write_approved !== true) {
    throw Error("Explicit write_approved=true required before assembling DOCX");
  }
  const allowTemp = args.allow_temp === true;
  const tgtPath = resolveContainedPath(args.target_path, { mustExist: false, allowTemp });
  const tempDir = mkdtempSync(path.join(os.tmpdir(), "sirag-mcp-docx-"));
  try {
    const specFile = path.join(tempDir, "spec.json");
    writeFileSync(specFile, JSON.stringify(args.spec), "utf8");
    const cliArgs = [specFile, tgtPath];
    if (args.profile_id) cliArgs.push("--profile", args.profile_id);
    return runPythonScript("rigor_to_docx.py", cliArgs);
  } finally {
    rmSync(tempDir, { recursive: true, force: true });
  }
}

export async function callMcpTool(name, args = {}) {
  switch (name) {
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
    case "sirag_search_methods":
      return searchMethods(getMethodCards(), args.query, { limit: args.limit ?? 12 });
    case "sirag_advisory_session":
      return handleAdvisorySession(args);
    case "sirag_review_manuscript":
      return handleReviewManuscript(args);
    case "sirag_build_formatted_docx":
      return handleBuildFormattedDocx(args);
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

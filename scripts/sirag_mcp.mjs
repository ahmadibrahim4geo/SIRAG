import { readFileSync } from "node:fs";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";
import { catalogCandidates } from "./geodata_discovery.mjs";
import { discoverLiteratureMulti } from "./literature_discovery.mjs";
import { auditSourceReport, auditAcademicText, planPageBudget, buildSourceLearningMatrix } from "./academic_rigor.mjs";
import { searchMethods } from "./method_index.mjs";

const PROTOCOL_VERSION = "2024-11-05";
const SERVER_INFO = { name: "sirag-mcp", version: "0.2.0-dev" };

let cachedMethods = null;
function getMethodCards() {
  if (!cachedMethods) {
    cachedMethods = JSON.parse(readFileSync(new URL("../knowledge/methodologies/plan-method-index.json", import.meta.url), "utf8"));
  }
  return cachedMethods;
}

export const MCP_TOOLS = [
  {
    name: "sirag_discover_geodata",
    description: "Search SIRAG's bilingual candidate geodata & source registry across domains (climate, aviation, Egypt, RS, boundaries) with optional access_tier filter.",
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
  }
];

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

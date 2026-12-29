/**
 * SIRAG Geospatial MCP Tool Handlers (`sirag_geo_capabilities`, `sirag_geo_plan`,
 * `sirag_geo_execute`, `sirag_geo_post_run_validate`).
 * Extracted from scripts/sirag_mcp.mjs for modularity (zero behavioral change).
 */
import { authorizeGeoExecution, discoverCapabilities } from "../../core/geospatial/broker.mjs";
import { validateGeospatialRegistry } from "../../core/geospatial/registry.mjs";
import {
  auditSpatialDataSmells,
  buildDataCitationCardAndRunReceipt,
  evaluatePostRunSpatialValidation,
} from "../../core/geospatial/geospatial-governance-v10.mjs";

export const GEO_MCP_TOOL_NAMES = new Set([
  "sirag_geo_capabilities",
  "sirag_geo_plan",
  "sirag_geo_execute",
  "sirag_geo_post_run_validate",
]);

export function handleGeoMcpTool(name, args = {}, { runPythonScript, resolveContainedPath } = {}) {
  switch (name) {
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
    case "sirag_geo_post_run_validate": {
      const mode = String(args.mode || "post_run").toLowerCase();
      const usePython = String(args.engine || "node").toLowerCase() === "python";
      let out;
      if (usePython) {
        out = runPythonScript("geospatial_post_run_validator.py", ["--stdin-json"], JSON.stringify({
          mode,
          layer_summary: args.layer_summary ?? null,
          before_summary: args.before_summary ?? null,
          after_summary: args.after_summary ?? null,
          operation_spec: args.operation_spec ?? null,
        }));
      } else if (mode === "data_smells" || mode === "preflight") {
        out = auditSpatialDataSmells(args.layer_summary ?? args.before_summary ?? {}, args.operation_spec ?? {});
      } else if (mode === "full") {
        const pre = auditSpatialDataSmells(args.layer_summary ?? args.before_summary ?? {}, args.operation_spec ?? {});
        const post = evaluatePostRunSpatialValidation(args.before_summary ?? {}, args.after_summary ?? {}, args.operation_spec ?? {});
        out = {
          mode: "full",
          verdict: (pre.status === "BLOCKED" || post.verdict === "FAIL") ? "FAIL" : ((pre.status === "WARN" || post.verdict === "WARN") ? "WARN" : "PASS"),
          confidence_score: post.confidence_score,
          preflight_data_smells: pre,
          post_run_validation: post,
        };
      } else {
        out = evaluatePostRunSpatialValidation(args.before_summary ?? {}, args.after_summary ?? {}, args.operation_spec ?? {});
      }
      if (args.citation_card_spec && typeof args.citation_card_spec === "object") {
        const postValidation = out.post_run_validation || (out.verdict ? out : null);
        return {
          ...out,
          citation_card: buildDataCitationCardAndRunReceipt({
            ...args.citation_card_spec,
            post_run_validation: postValidation,
          }),
        };
      }
      return out;
    }
    default:
      throw Object.assign(new Error(`Unknown geo tool: ${name}`), { code: -32601 });
  }
}

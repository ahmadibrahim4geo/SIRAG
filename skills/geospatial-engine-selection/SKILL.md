---
name: geospatial-engine-selection
description: "Detect engines, versions, algorithms and licenses; choose scientific equivalent only with documented differences. DO NOT use to fabricate ArcMap/ArcGIS Pro execution when those runtimes are absent or broken."
metadata:
  version: "4.8.0"
---
# geospatial-engine-selection

## Activation and input
MethodCard, installed software and resource limits. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Select the method and required formats from the scientific question and requested output.
2. Discover the local programming libraries relevant to those requirements. Verify actual algorithm, license and version.
3. Compare scientifically equivalent candidates and choose among eligible tools, favoring open libraries.
4. Probe one specified desktop backend when explicitly requested or required for a native deliverable. Log each checked capability and its evidence.

## Output contract
Engine selection ADR and status. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Module discovery alone is not proof of licensed functionality.

## Resources
Detailed governing requirements: [master plan §12](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Engine preflight
Use [capability selection](../../core/capability-discovery/select.mjs) with actual version, rights, format and algorithm probe evidence; free-first among eligible candidates, not a license determination.

## Explicit ArcGIS Pro Routing Ladder (P17.03 — Zero Silent Substitution)
Use `routeArcgisProExecutionTier()` / `select_arcgis_pro_execution_tier()` when ArcGIS Pro is requested:
1. **Live Pro MCP** (`external_arcgis_pro_live_mcp` on `127.0.0.1:6520/mcp` for Pro 3.7+ [AGPL-3.0 unbundled] or MIT `sirag_pro_mcp_bridge.pyt` on `127.0.0.1:8765/mcp` for Pro 3.0–3.8) — only when connected AND schema-pinned (`SchemaPinRegistry`), with `execute_arcpy_code` blocked by default.
2. **Headless Subprocess** (`adapters/geospatial/arcgis_pro_adapter.py`: Buffer, Clip, Intersect, Describe, ZonalStatistics, ExportLayout) when ArcGIS Pro Python 3 is installed & licensed.
3. **ADVISE_ONLY** — never silently substitute ArcMap 10.x or QGIS unless `fallback_consent=true` is explicitly recorded (`P06-R02` / `V10-T062`).

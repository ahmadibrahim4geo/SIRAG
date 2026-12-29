---
name: scientific-map-production
description: "Build map from real layers, source, legend, appropriate scale, layout and editable project; verify rendered export. DO NOT use to invent synthetic spatial layers when authorized GIS inputs are missing."
metadata:
  version: "4.8.0"
---
# scientific-map-production

## Activation and input
Verified layers, MapSpec and engine. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Match the map type to the variable, measurement scale, aggregation and denominator. Use verified local libraries to render standard exports. Use a desktop backend for a required native project or explicit host request.
2. Build a readable layout with appropriate labels, scale and orientation, legend, data source and CRS. Reopen the export and match its legend and classes to actual values.

## Output contract
Map and project/artifacts if executed. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
SVG preview is not a native GIS project, publication quality or GeoPDF.

## Resources
Detailed governing requirements: [master plan §15](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Tested local implementation path
Use `scripts/map_native.py` for a draft normalized polygon choropleth PNG, explicit breaks, source, units, grid scale and local licensed font. Arabic shaping and glyph checks tested on synthetic data; actual publication QA remains required.
See [Native extensions](../../docs/NATIVE_EXTENSIONS.md) for invocation and limitations.

## Additional native workflow routing
For a local directed school network map and editable GeoPackage, use [school accessibility project](../../docs/SCHOOL_ACCESSIBILITY_PROJECT.md) when requested. SVG is a draft requiring visual QA.

## Researcher data, map selection and manuscript integration
For full scientific production actively assess map need. Inspect actual authorized user layers/tables and readiness; offer named map choices, custom titles/notes or delegation. For feasible approved maps produce actual verified outputs, not suggestions. Confirm scientifically accurate title, objective, AOI/time, variable/units, data/method provenance and stable section/visual IDs. Link final caption, map number, in-text reference and interpretation, requested list entry/page. Revalidate on rename/layout change; report specific blocker and remedy for any missing map. See [expansion](../../docs/SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md).

## Live ArcGIS Pro & Esri MCP Cartography (P17.03)
When producing or reviewing live ArcGIS Pro layouts via `geo.arcgis_pro.live.style_and_layout` (`adapters/geospatial/arcgis_pro_live_mcp_client.py` on `127.0.0.1:6520/mcp` for Pro 3.7+ or MIT `adapters/geospatial/sirag_pro_mcp_bridge.pyt` on `127.0.0.1:8765/mcp` for Pro 3.0–3.8):
- Require `SchemaPinRegistry` verification, localhost-only binding, and the Dual-Key Safety Gate (`server_allow_write=true` + `confirm=true`).
- Strictly enforce `E12` (never symbolize unnormalized raw counts as a choropleth) and verify Arabic RTL legend/label exports via readback PNG/PDF snapshots (`geo.arcgis_pro.live.inspect`).
- Treat Esri Official MCP (`geo.esri.location_platform`, `geo.esri.enterprise_mcp`) as strictly opt-in with explicit credits/RBAC disclosure. See [P17 Guide](../../docs/P17_ARCGIS_MCP_PYGEOFETCH_AND_POST_RUN_VALIDATION_AR.md).

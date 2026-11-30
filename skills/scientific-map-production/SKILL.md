---
name: scientific-map-production
description: "Build map from real layers, source, legend, appropriate scale, layout and editable project; verify rendered export."
metadata:
  version: "0.2.0-dev"
---
# scientific-map-production

## Activation and input
Verified layers, MapSpec and engine. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Build layout, readable labels, appropriate scale and north arrow, legend, source, projection, export and editable project when supported
2. test output visually and numerically.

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

---
name: cartographic-symbolization
description: "Match theme, code, geometry, scale and original standard; check license and engine compatibility; flag unmatched symbols. DO NOT use for chart-only tabular visualizations (use scientific-visualization)."
metadata:
  version: "0.2.0-dev"
---
# cartographic-symbolization

## Activation and input
Layer codes, geometry, scale and style library. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Match original standard and exact symbol identifier
2. verify asset license and native engine
3. flag unmatched codes
4. apply to copy
5. render and compare with legend.

## Output contract
Symbol crosswalk and source/version. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No blind conversion of .stylx to ArcMap/QGIS.

## Resources
Detailed governing requirements: [master plan §15](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Additional validated component path
Use `style` and `symbols` operations to screen native formats and match explicit code, geometry, theme, standard and scale. The pinned FGDC candidate metadata is in `integrations/gis-style-collection/fgdc-candidates.json`. Do not assign unmatched codes or infer asset clearance.
See [Quality](../../docs/QUALITY_EXTENSIONS.md), [Governance](../../docs/GOVERNANCE_EXTENSIONS.md), [Review modes](../../docs/REVIEW_MODES.md) and [Research project](../../docs/RESEARCH_PROJECT.md) as applicable. Fixtures are bounded; do not claim host acceptance.

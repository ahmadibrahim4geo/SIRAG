---
name: cartographic-quality-assurance
description: "Compare legend and data classes, CRS, extent, source, labels and export readability; inspect final file visually. DO NOT use to compute raw GIS spatial regressions or alter statistical results."
metadata:
  version: "0.2.0-dev"
---
# cartographic-quality-assurance

## Activation and input
Rendered map, legend and actual data. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Match class IDs, breaks and units
2. verify extent, projection, source, labels, print readability, comparison consistency and accessibility
3. inspect exported file.

## Output contract
QA checklist with defects and evidence. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Visual review requires actual rendered output.

## Resources
Detailed governing requirements: [master plan §15](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

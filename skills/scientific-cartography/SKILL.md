---
name: scientific-cartography
description: "Select representation by measurement scale and purpose; document normalization, classification and comparative scale. DO NOT use to skip data readiness and normalization (choropleths never shade raw unnormalized counts on uneven polygons)."
metadata:
  version: "0.2.0-dev"
---
# scientific-cartography

## Activation and input
MapSpec, variables and measurement level. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Choose choropleth only with appropriate normalized data
2. absolute counts prefer proportional symbols
3. select classes with documented breaks
4. preserve comparison extent and scale
5. distinguish NoData.

## Output contract
MapSpec with representation and justification. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not change breaks merely to exaggerate difference.

## Resources
Detailed governing requirements: [master plan §15](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

For a temporal normalized choropleth with a shared polygon layer and comparable definitions, use `scripts/map_series.py`: stable IDs, common breaks/colors/extent/scale and individual provenance; inspect actual images and do not assume temporal comparability.

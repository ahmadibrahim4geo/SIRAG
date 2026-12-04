---
name: spatial-statistics
description: "Define spatial weights, scale, edge effects, dependence and significance assumptions; avoid unsupported inference. DO NOT use to infer causality from spatial correlation or claim Gi* hotspots purely from choropleth shading."
metadata:
  version: "0.2.0-dev"
---
# spatial-statistics

## Activation and input
Spatial observations, sampling and neighborhood. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Choose spatial weights with documented distance/adjacency, standardization and isolated features
2. check dependence, edge effects, MAUP
3. use permutations with seed and account for multiple comparisons.

## Output contract
Weights specification, statistic and uncertainty when executed. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No Moran/LISA values without real calculation.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Additional bounded scientific tools
Use `quadrat` for rectangular full-cell counts and `localMoran` for descriptive local Moran statistics and quadrants. No significance claim; verify weights, study geometry, permutations and multiple comparisons before inference.
See [field, spatial, climate and hydrology workflows](../../docs/FIELD_SPATIAL_CLIMATE.md) and the corresponding evidence reports. Activate only when requested; real-data and native engine validation remain separate.

## Additional native workflow routing
Use [spatial weights extensions](../../docs/SPATIAL_WEIGHTS_EXTENSIONS.md) for explicit weights, descriptive Gi* and observed nearest distances and [advanced geography](../../docs/GEOGRAPHIC_NATIVE.md) for KDE. No p-values or hotspot significance without inference design.

## Extended statistical execution
Use the design-gated local tests and randomization/SPI tools in [scientific inference](../../docs/DEEP_SCIENTIFIC_INFERENCE.md) when appropriate. Do not equate permutation significance or SPI with a causal conclusion or hazard certification.

Use [method completion extensions](../../docs/METHOD_COMPLETION_EXTENSIONS.md) for explicit graph-based basin morphometry or nested spatial GWR validation when appropriate; do not claim MGWR or flood modeling from these components.

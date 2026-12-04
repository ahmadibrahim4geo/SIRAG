---
name: geographic-analysis
description: "Select descriptive, spatial, temporal, comparative or explanatory analysis according to question and evidence. DO NOT use when an exact spatial tool/method must execute locally (route to spatial-analysis or statistical-analysis)."
metadata:
  version: "0.2.0-dev"
---
# geographic-analysis

## Activation and input
Question, data and temporal/spatial context. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Choose only relevant descriptive, comparative, spatial, temporal or explanatory levels
2. inspect scale and denominator
3. interpret measured evidence and alternate factors.

## Output contract
Geographic interpretation and limitations. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not attribute causality to map pattern alone.

## Resources
Detailed governing requirements: [master plan §13](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Expanded implementation path
Choose only relevant method index, numeric and native adapters; do not force all levels of analysis.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md).

## Additional bounded scientific tools
Use `dailyClimate` for complete Gregorian daily aggregation with explicit units and temporal definition; incomplete periods return null. Use `serviceCoverage` for population assigned to supplied costs. No causal or regional inference from the numeric helper alone.
See [field, spatial, climate and hydrology workflows](../../docs/FIELD_SPATIAL_CLIMATE.md) and the corresponding evidence reports. Activate only when requested; real-data and native engine validation remain separate.

## Extended statistical execution
Use the design-gated local tests and randomization/SPI tools in [scientific inference](../../docs/DEEP_SCIENTIFIC_INFERENCE.md) when appropriate. Do not equate permutation significance or SPI with a causal conclusion or hazard certification.

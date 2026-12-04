---
name: statistical-analysis
description: "Check design, independence, distribution, spatial/temporal autocorrelation, effect sizes and uncertainty before choosing test. DO NOT use language-model mental math for p-values, t/F/chi2/r/z, or table sums (route to deterministic Python/scipy checks)."
metadata:
  version: "0.2.0-dev"
---
# statistical-analysis

## Activation and input
Variables, sample design and data. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Inspect missingness, distribution, dependence, spatial/temporal autocorrelation and variance
2. select test and assumptions
3. report effect size, uncertainty, multiple tests and limits.

## Output contract
Statistical method and reproducible results if executed. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No causal inference from association or fake p-values.

## Resources
Detailed governing requirements: [master plan §13](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Expanded implementation path
Use `describe`, `pearson`, `inferentialDesign`, `validationErrors` and native `scientific_native.py welch` after actual review of study design, assumptions and spatial/temporal dependence.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md).

## Extended statistical execution
Use the design-gated local tests and randomization/SPI tools in [scientific inference](../../docs/DEEP_SCIENTIFIC_INFERENCE.md) when appropriate. Do not equate permutation significance or SPI with a causal conclusion or hazard certification.

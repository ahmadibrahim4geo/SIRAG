---
name: geospatial-analysis-review
description: "Recheck algorithm, assumptions, CRS, input coverage, parameters, samples and output values; record failed validation. DO NOT use to produce finished graphic map layouts (use scientific-map-production or cartographic-quality-assurance)."
metadata:
  version: "0.2.0-dev"
---
# geospatial-analysis-review

## Activation and input
Input, code, outputs and method. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Independently recheck CRS, units, masks, parameters, topology, counts and sample results
2. repeat calculations where feasible
3. record limitations and failures.

## Output contract
Validation log and pass/fail evidence. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not mark native integration accepted on mock results.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Expanded implementation path
Use `spatialValidation` for supplied block overlap and `validationErrors` for held-out error metrics; verify actual geographical independence.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md).

For predictive/interpolation studies, use [spatial validation](../../docs/SPATIAL_VALIDATION.md); compare fixed-model blocked holdout metrics to a training-only baseline and record extrapolation limitations.

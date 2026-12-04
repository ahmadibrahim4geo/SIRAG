---
name: multicriteria-analysis
description: "Document criteria direction, weights, normalization, alignment, masks and sensitivity; reject invalid weight totals. DO NOT use when physical empirical regression weights or calibrated hydrological equations are required."
metadata:
  version: "0.2.0-dev"
---
# multicriteria-analysis

## Activation and input
Criteria, directions, weights and input grid. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Verify sources and criteria dependence
2. align rasters and masks
3. normalize with justified direction
4. check AHP reciprocity/consistency and overlay weights
5. compare sensitivity scenarios.

## Output contract
Weight ledger, classification and uncertainty. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Susceptibility cannot be labeled risk without exposure/vulnerability.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Tested local implementation path
Use `scripts/terrain_native.py overlay` with already aligned normalized criterion GeoTIFFs and explicit nonnegative weights summing to one. NoData propagates. Do not infer criterion normalization.
See [Native extensions](../../docs/NATIVE_EXTENSIONS.md) for invocation and limitations.

## Expanded executable and methodology path
Use `topsis` for explicitly directed vector-normalized alternatives and `sensitivity` for declared weight scenarios. No universal thresholds or probabilistic uncertainty inferred.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md) as applicable.

## Additional native workflow routing
Use [fuzzy overlay](../../docs/SPATIAL_WEIGHTS_EXTENSIONS.md) only with justified membership functions and explicit operator/gamma; do not infer weights or membership calibration.

---
name: geospatial-analysis-review
description: "Recheck algorithm, assumptions, CRS, input coverage, parameters, samples and output values; record failed validation. DO NOT use to produce finished graphic map layouts (use scientific-map-production or cartographic-quality-assurance)."
metadata:
  version: "4.8.0"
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

## Mandatory 5-Axis Post-Run Spatial Validation & DC-xxx Linkage (P17.04)
A geoprocessing tool exiting without runtime error is NOT scientific proof of a valid output. Run `sirag_geo_post_run_validate` (`evaluatePostRunSpatialValidation()` / `scripts/geospatial_post_run_validator.py`) across all 5 quantitative axes:
1. `count_delta` (zero output, join fan-out explosion, unexpected growth/collapse)
2. `extent_and_crs` (CRS drift, unit drift, disjoint/collapsed bounding box)
3. `null_and_id_spikes` (NULL spike > 30% fail / > 10% warn, duplicate key growth)
4. `geometry_sanity` (empty/invalid/self-intersecting geometries, sliver polygon ratio)
5. `schema_and_domain_drift` (missing required fields, field type changes, lost coded domains)

Link the result directly to `buildDataCitationCardAndRunReceipt()`:
- Verdict `FAIL` strictly blocks `VERIFIED_REPRODUCIBLE_RUN` on the `DC-xxx` card.
- Verdict `WARN` automatically appends all quantitative caveats to `limitations`.

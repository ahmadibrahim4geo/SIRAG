---
name: spatial-analysis
description: "Define method, data, CRS, units, engine parameters and validation; distinguish executed output from guidance. DO NOT use unprojected lat/lon degrees for planar areas, distances, buffers, or KDE."
metadata:
  version: "0.2.0-dev"
---
# spatial-analysis

## Activation and input
MethodCard and readiness results. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Define the question, input support, units, time, spatial dependence, assumptions and uncertainty.
2. Compare applicable methods and select a verified local library or file adapter. A native backend applies to explicitly requested desktop work.
3. Record CRS, units, extent, parameters and inputs. Check a known result before using the method on the study data.
4. Reopen the outputs and compare geometry, sampled values, counts and missingness against the input and validation design.
5. Return only requested results, interpretation limits and reproducibility evidence.

## Output contract
AnalysisRun and requested outputs. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not claim ArcPy/QGIS execution from a JS approximation.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Expanded executable and methodology path
For bounded local polygon GeoPackage overlays, use `vector_native.py`: intersection, union, erase, dissolve and spatial join with validated geometry and metric projected CRS. No automatic geometry repair or silent aggregation.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md) as applicable.

## Additional native workflow routing
[Advanced native geography](../../docs/GEOGRAPHIC_NATIVE.md) covers geodesic distance, RBF, quartic KDE and area-weighted interpolation; [spatial weights](../../docs/SPATIAL_WEIGHTS_EXTENSIONS.md) covers distance bands, observed neighbors, Gi* descriptive scores and fuzzy overlay.

## Actual raster products
Use the [native raster science adapters](../../docs/RASTER_SCIENCE.md) with explicitly reviewed units, CRS, parameter and data assumptions. Do not infer unmodeled physical processes.

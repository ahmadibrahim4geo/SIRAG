---
name: terrain-analysis
description: "Check DEM product, vertical datum, cell size, CRS and slope units; validate against known surfaces. DO NOT use to confuse bare-ground DTM with DSM roofs/canopy or neglect vertical datum."
metadata:
  version: "0.2.0-dev"
---
# terrain-analysis

## Activation and input
DEM and metadata. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Check horizontal/vertical datum, units, grid size and NoData
2. choose slope/aspect/curvature algorithms
3. validate on flat/tilted surfaces
4. document edge effects and smoothing.

## Output contract
Derived rasters and algorithm settings if executed. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Pixel spacing is not elevation accuracy.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Tested local implementation path
Use `scripts/terrain_native.py slope` on an authorized north-up metre GeoTIFF with confirmed metre elevation. Preserve NoData and check output CRS.
See [Native extensions](../../docs/NATIVE_EXTENSIONS.md) for invocation and limitations.

## Expanded executable and methodology path
Use `terrainCell` for Horn slope, aspect, TPI, Riley TRI and local hillshade on 3x3 projected metre windows. Raster-wide terrain outputs are still limited to the separate native adapter.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md) as applicable.

## Additional native workflow routing
Use [advanced native geography](../../docs/GEOGRAPHIC_NATIVE.md) for sampled DEM transect, Laplacian and short flat-earth sampled LOS; neither full viewshed nor safety decision.

## Actual raster products
Use the [native raster science adapters](../../docs/RASTER_SCIENCE.md) with explicitly reviewed units, CRS, parameter and data assumptions. Do not infer unmodeled physical processes.

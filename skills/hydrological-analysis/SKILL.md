---
name: hydrological-analysis
description: "Check sinks, flow algorithm, accumulation threshold and drainage boundaries; distinguish modeled flow from flood depth. DO NOT use to report terrain flow-accumulation pixel counts as calibrated hydraulic flood depth (m) or discharge (m3/s)."
metadata:
  version: "0.2.0-dev"
---
# hydrological-analysis

## Activation and input
DEM, hydrology question and calibration data. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Choose fill/breach method
2. flow direction and accumulation
3. threshold with units
4. delineate watershed
5. validate stream alignment
6. distinguish discharge, inundation and susceptibility.

## Output contract
Flow layers and parameters; calibration limitations. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not infer flood depth from accumulation.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Tested local implementation path
Use `scripts/terrain_native.py flow` for strict downhill D8 contributing cells. This implementation does not fill pits or route flats; never interpret it as discharge or inundation.
See [Native extensions](../../docs/NATIVE_EXTENSIONS.md) for invocation and limitations.

## Additional bounded scientific tools
Use `d8Catchment` for bounded strict-downhill array directions, accumulation, outlet upstream membership and threshold stream masks. It does not fill or breach DEM depressions, route flats, snap outlets or predict discharge.
See [field, spatial, climate and hydrology workflows](../../docs/FIELD_SPATIAL_CLIMATE.md) and the corresponding evidence reports. Activate only when requested; real-data and native engine validation remain separate.

## Actual raster products
Use the [native raster science adapters](../../docs/RASTER_SCIENCE.md) with explicitly reviewed units, CRS, parameter and data assumptions. Do not infer unmodeled physical processes.

Use [method completion extensions](../../docs/METHOD_COMPLETION_EXTENSIONS.md) for explicit graph-based basin morphometry or nested spatial GWR validation when appropriate; do not claim MGWR or flood modeling from these components.

## Surface Hydrology Routes A–G & Verification Gates (§6.1–6.6)

- Strictly separate **Route A (DEM Delineation/Morphometry)**, **Route B (IDF Precipitation Frequency)**, **Route C (Rational / NRCS-CN Rainfall-Runoff)**, **Route D (Muskingum / Detention Routing)**, **Route E (Hydraulic 1D/2D Modeling)**, **Route F (NSE/KGE/PBIAS Calibration)**, and **Route G (Hydrology/Drainage Engineering Report Review)**.
- **Mandatory Gates:** `Flow Accumulation ≠ Discharge (m³/s) ≠ Flood Depth (m)`; `SCS CN ≠ Rational C`; `R²` alone never validates hydrograph calibration when `NSE < 0.50` or `|PBIAS| > 25%`; mask natural endorheic sinks before pit filling.
- Implementation & specs: [knowledge/hydrology/specs.json](../../knowledge/hydrology/specs.json) and [scripts/hydrology_pipeline.py](../../scripts/hydrology_pipeline.py).

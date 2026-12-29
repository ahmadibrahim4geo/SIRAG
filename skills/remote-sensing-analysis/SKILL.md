---
name: remote-sensing-analysis
description: "Check sensor bands, dates, cloud mask, scaling, indices and validation; avoid mixing incompatible products. DO NOT use without verifying sensor level, QA/cloud mask, and distinguishing skin LST from air temperature."
metadata:
  version: "4.8.0"
---
# remote-sensing-analysis

## Activation and input
Sensor/product, bands, AOI and period. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Verify processing level, scale/offset and QA bits
2. mask clouds
3. select indices or classifier
4. align products and validate using independent spatial sample
5. distinguish LST from air temperature.

## Output contract
Raster, formula and validation records. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No fabricated accuracy or sensor coverage.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Expanded executable and methodology path
Use `spectral` for the explicit 11 index IDs and `landsatScale` for product-specific C2 L2 reflectance/temperature scaling. Verify sensor bands, QA/masks, DN range and actual scene before interpretation.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md) as applicable.

## Additional bounded scientific tools
Use `categoricalChange` and `landscapePatches` for aligned equal-area class transitions and adjacency-based patch counts/areas; independently validate grid, legend, resolution and classification accuracy.
See [field, spatial, climate and hydrology workflows](../../docs/FIELD_SPATIAL_CLIMATE.md) and the corresponding evidence reports. Activate only when requested; real-data and native engine validation remain separate.

## Additional native workflow routing
Use the native [Landsat ST adapter](../../docs/GEOGRAPHIC_NATIVE.md) for local QA-screened Collection 2 Level-2 ST GeoTIFF only, not raw radiance inversion or air temperature.

## Actual raster products
Use the [native raster science adapters](../../docs/RASTER_SCIENCE.md) with explicitly reviewed units, CRS, parameter and data assumptions. Do not infer unmodeled physical processes.

## AOI COG Streaming, InSAR Baseline & YAML Reproducibility (P17.02)
For authorized EO retrieval via `adapters/geospatial/pygeofetch_adapter.py`:
- Use `geo.eo.stream_cog_aoi` to stream only requested spectral bands within the study BBOX, hash the output with SHA-256, and automatically emit a valid `DMC/DQR v3.0` record for `validateSpatialPreflightAndDmcDqr()`.
- Use `geo.eo.insar_baseline_prepare` to verify Sentinel-1 SLC orbit/frame/polarization consistency and temporal/perpendicular baseline coherence networks.
- Export the reproducible pipeline YAML (`geo.eo.pipeline_export_yaml`) for thesis/paper appendix provenance.

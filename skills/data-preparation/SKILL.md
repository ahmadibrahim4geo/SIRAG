---
name: data-preparation
description: "Use copies, document joins, unmatched records, projections, alignment and resampling; categorical rasters need category-preserving resampling. DO NOT use to invent missing values or fabricate records to complete broken GIS inputs."
metadata:
  version: "0.2.0-dev"
---
# data-preparation

## Activation and input
Authorized copies and method specification. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Log source hashes
2. validate join cardinality and unmatched
3. reproject with verified CRS
4. align raster grids and choose categorical nearest-neighbor
5. record row/geometry counts and exclusions.

## Output contract
Prepared copy and processing log. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No silent deletion, overwrite or interpolation.

## Resources
Detailed governing requirements: [master plan §10](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Expanded executable and methodology path
Use `scientific_native.py align` with explicit categorical/continuous semantics and a reference grid. It checks actual GeoTIFF output; nearest preserves category codes, bilinear does not conserve totals. Use separate source masks if needed.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md) as applicable.

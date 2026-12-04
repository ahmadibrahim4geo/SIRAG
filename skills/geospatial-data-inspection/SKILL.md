---
name: geospatial-data-inspection
description: "Inspect CRS, geometries, fields, raster grid, NoData, units and sidecars; report unsupported formats. DO NOT use for remote catalog searches before checking local files (use data-source-discovery for online discovery)."
metadata:
  version: "0.2.0-dev"
---
# geospatial-data-inspection

## Activation and input
Inventory and requested layers. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Inspect actual vector fields and geometry types
2. raster dimensions, bands, CRS, NoData, alignment and datum
3. table header, encoding, coordinate format and keys
4. flag unsupported drivers.

## Output contract
Layer-specific metadata and issues. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No CRS assignment from coordinate numeric range alone.

## Resources
Detailed governing requirements: [master plan §10](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Additional validated component path
For DD/DMS and column-order preflight, use `node scripts/sirag.mjs coordinates authorized.json`. Specify longitude/latitude columns and verified EPSG:4326, explicitly confirm axis order before returning points. Never auto-swap or infer CRS from range.
See [Quality](../../docs/QUALITY_EXTENSIONS.md), [Governance](../../docs/GOVERNANCE_EXTENSIONS.md), [Review modes](../../docs/REVIEW_MODES.md) and [Research project](../../docs/RESEARCH_PROJECT.md) as applicable. Fixtures are bounded; do not claim host acceptance.

## Expanded executable and methodology path
Use `inventory_extended.py --deep` for explicit local mixed-format metadata and `scientific_native.py netcdf` for CF attributes. Format recognition, metadata read, geometry validation and actual analysis are distinct.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md) as applicable.

See [review and service discovery extensions](../../docs/REVIEW_AND_SERVICE_DISCOVERY.md). Distinguish declared record/report counts or service metadata from actual verified research and data access.

## Researcher-supplied data for maps
For an authorized full report or map request, inventory actual supplied data before proposing maps; check coordinate fields/axis order, explicit CRS, coverage, time, units, missing values, duplicates, geometry, join keys, privacy, rights and readiness. Prefer sufficient verified supplied data, and seek missing external sources only within permissions. Link each usable dataset to objective, proposed map, method and exact limitations; never guess locations or CRS. See [expansion](../../docs/SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md).

---
name: geospatial-data-inspection
description: "Inspect CRS, geometries, fields, raster grid, NoData, units and sidecars; report unsupported formats."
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

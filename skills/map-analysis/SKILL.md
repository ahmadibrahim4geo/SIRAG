---
name: map-analysis
description: "Separate visible patterns from measured values; inspect title, legend, source, scale, CRS and classification. DO NOT use to produce a brand-new GIS map from vector/raster inputs (use scientific-map-production)."
metadata:
  version: "0.2.0-dev"
---
# map-analysis

## Activation and input
Image/PDF or actual layers. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Read visible title, legend, units, scale, source, extent, CRS and classes
2. describe patterns
3. identify distortion and missing data
4. request layers if precise statistics are needed.

## Output contract
Visual observations and scientific/cartographic review. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No invented coordinates from image.

## Resources
Detailed governing requirements: [master plan §14](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

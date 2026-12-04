---
name: network-analysis
description: "Check topology, direction, weights, snapping and unreachable cases; no travel time without speeds. DO NOT use plain Euclidean circular buffers as network travel time."
metadata:
  version: "0.2.0-dev"
---
# network-analysis

## Activation and input
Points, directed topology and cost units. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Check connectivity, snapping, turn restrictions, barriers and edge cost
2. compute nearest facility and ties
3. report disconnected cases
4. only derive time if validated speed/time weights exist.

## Output contract
Distances, routes and statuses. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Spherical direct-distance and network graph cost are different methods.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Tested local implementation path
Use `scripts/network_native.py` with explicitly topologized local GeoPackage layers in projected metres. Return directed graph distances, ties and unreachable cases, not travel times without valid speeds.
See [Native extensions](../../docs/NATIVE_EXTENSIONS.md) for invocation and limitations.

## Additional bounded scientific tools
Use `networkCosts` for directed OD cost and threshold-reachable nodes, `weakComponents` for weak connectivity, and `serviceCoverage` for population-share indicators. Do not equate reachable nodes with service-area geometry; null costs and cost units must be explicit.
See [field, spatial, climate and hydrology workflows](../../docs/FIELD_SPATIAL_CLIMATE.md) and the corresponding evidence reports. Activate only when requested; real-data and native engine validation remain separate.

## Additional native workflow routing
Use the [school accessibility project](../../docs/SCHOOL_ACCESSIBILITY_PROJECT.md) for editable routes, table, map and manifest. For ellipsoidal direct comparison and centrality see [advanced native geography](../../docs/GEOGRAPHIC_NATIVE.md).

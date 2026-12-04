---
name: local-geospatial-data-discovery
description: "Inventory only authorized paths and exclude symlink escapes; distinguish files, datasets and layers. DO NOT use for querying online STAC/DataCite APIs (use data-source-discovery)."
metadata:
  version: "0.2.0-dev"
---
# local-geospatial-data-discovery

## Activation and input
Explicit authorized root and traversal limits. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Read-only inventory
2. exclude symlink escapes
3. group shapefile sidecars and geodatabases
4. list layers where supported
5. cap traversal and report truncation.

## Output contract
Inventory with paths, types, counts and coverage. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Use local_inventory.py; unknown format or CRS remains unknown.

## Resources
Detailed governing requirements: [master plan §10](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Expanded executable and methodology path
Use `inventory_extended.py` on an explicitly authorized folder, with bounded depth and count. `--deep` activates optional metadata readers; report unsupported and failed paths, not false read support.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md) as applicable.

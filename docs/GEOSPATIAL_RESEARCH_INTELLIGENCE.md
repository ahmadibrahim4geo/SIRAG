# Geospatial Research Intelligence (GRI-01 to GRI-18)

Geospatial Research Intelligence gives the agent a scientific workflow for choosing, executing and verifying geographic analyses, maps and tables. Start with the discipline, question and data. Select a reproducible method and use suitable local programming libraries.

## Operating clarification for V4.1

The project owner's clarification supersedes the default desktop-runtime assumptions in §0.1, Phase 22.1, GRI-04/04.1, GRI-T07/T09 and the execution instructions in §32. Routine requests use the library path. ArcMap, ArcGIS Pro and QGIS are scoped checks when the requester chooses that backend or when the approved output requires that native format. Their availability is a gate for that specific request. The scientific and cartographic acceptance criteria in GRI-17 continue to apply to all paths.

Read the [scientific workflow](../workflows/geospatial-analysis.md) before choosing an engine. Define the quantity and units, inspect the source, and consider the appropriate analytical alternatives first. A normalized quantity can justify a choropleth, a count may need proportional symbols, and a table may be the entire requested output. Verify the produced classes, values, units, missingness and source against the delivered artifacts.

## 1. Strict Deliverable Intents (`classifyNaturalIntent`)

| Intent | Allowed Deliverable Scope | Map Requirement |
| --- | --- | --- |
| `RESEARCH_PLAN` / `RESEARCH_EXECUTION` | Approved full DAG -> data QC -> analysis -> charts/maps -> thesis chapters + `EXECUTION_GUIDE.ar.md` | Full bundle aligned to approved outline |
| `MAP_ONLY` | Cartographic map/layout ONLY (e.g., study-area locator map) | Required, zero extra unrequested statistical reports |
| `ANALYSIS_ONLY` | Spatial/statistical computation ONLY (`Moran I`, `Slope/Catchments`, CSV/GeoPackage) | Forbidden (`0` unrequested map outputs) |
| `ANALYSIS_AND_MAPS` | Analysis tables + verified thematic/choropleth maps + charts | Synchronized with underlying values |
| `ATLAS` / `MAP_FROM_DATA` | Normalized attribute-table join + multi-plate or single thematic series | Uniform scale / normalized rates |
| `REVIEW_EXISTING` | Read-only audit of `.qgz`/`.mxd`/map visuals (CRS, legend, MAUP, ecological fallacy) | Zero overwrite of source project |
| `GUIDE_ONLY` | Written procedural methodology only | Zero runtime execution |

## 2. Architecture & Contracts

- **Capability Probe (`scripts/geospatial_capabilities.py`):** The default command discovers libraries and their version metadata without starting a desktop backend. A discovered module remains a candidate until a method-specific check runs. Use `--desktop qgis`, `--desktop arcmap`, or `--desktop arcgis-pro` on an explicit backend request. A structured intent can pass `desktopBackend` after resolving that requirement.
- **DAG Research Planner (`scripts/geo_research_plan.py` & `scripts/research_plan_orchestrator.mjs`):** Validates inputs/outputs against `core/contracts/geo-research-plan.schema.json` and rejects cycles or unverified CRS assumptions.
- **Adapters (`adapters/geospatial/`):**
  - `arcmap_adapter.py` + `arcmap_worker_py27.py`: Python 2.7 IPC worker for `.mxd` inspection and `arcpy` vector tools.
  - `arcgis_pro_adapter.py`: `arcgispro-py3` worker (fails closed cleanly on timeout).
  - `qgis_adapter.py`: Qt6/Qt5 compatible `python-qgis` runner building `.qgz`, `.qml` styles, and 300-DPI `QgsPrintLayout` PNG/PDF exports.
  - `python_geo_adapter.py`: Standalone `GeoPandas`/`Matplotlib` Arabic choropleth + shapefile/GeoPackage runner using `arabic_reshaper` and `python-bidi`.
- **Zero-Orphan Delivery Gate (`scripts/geospatial_delivery.py`):**
  - Accounts automatically for mandatory shapefile sidecars (`.dbf`, `.shx`, `.prj`, `.cpg`, `.sbn`, `.sbx`).
  - Rejects orphan outputs not declared in `visual-spec.schema.json` or omitted from the manuscript/report.
  - Compiles `EXECUTION_GUIDE.ar.md` strictly from recorded `StepExecutionRecord` logs.
  - Exports reproducibility bundles (`write_reproduction_bundle`) binding run-store SQLite lineage (`scripts/geospatial_run_store.py`), geodetic precision receipts (`scripts/geodesy_precision.py`), and cross-engine tolerance audits (`scripts/semantic_equivalence.py`).

- **Geospatial MCP Ecosystem (`SGME`, Phase 16):**
  - Centralizes `15` engines, `8` providers, `133` capability descriptors, `208` engine bindings, and `128` method bindings in `core/geospatial/capability-registry.json`, exposed via `sirag_geo_capabilities`, `sirag_geo_plan`, and `sirag_geo_execute` in `scripts/sirag_mcp.mjs`.
  - Enforces `SpatialTypeContract` (`core/contracts/geo-research-plan.schema.json`), `engineering-dev` optional provider gating, all `16` owner-project boundaries (`adapters/owner_projects/owner_adapters.py`), and `42` typed geospatial recipes (`130` manual execution steps in `knowledge/geospatial/recipes.json`).

## Claim and result validation

The `claimGate` operation requires an explicitly reviewed sentence inventory and exact text in its claim or result records. External claims reference a reviewed source passage. An analysis claim needs a run ID, result locator and artifact SHA‑256 plus checks of coverage, resolution, period, comparability, bias, leakage and uncertainty. Record the locator for each passed check or a reason when the check is inapplicable. The gate checks the declaration and text binding. Verify the output artifact itself, the observed values and the scientific interpretation in the subsequent evidence audit.

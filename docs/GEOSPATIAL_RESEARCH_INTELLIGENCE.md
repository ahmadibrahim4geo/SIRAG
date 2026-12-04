# Geospatial Research Intelligence (GRI-01 to GRI-18)

Geospatial Research Intelligence unifies GIS runtime probing, directed acyclic task planning, multi-engine spatial execution, shapefile sidecar stewardship, cartographic quality validation, and zero-orphan academic integration.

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

- **Capability Probe (`scripts/geospatial_capabilities.py`):** Tests available engines (`ArcMap`, `ArcGIS Pro`, `QGIS`, Python stack) non-destructively before scheduling steps.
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

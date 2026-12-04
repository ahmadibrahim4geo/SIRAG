# Recipe G2: Full Reproducible Spatial Analysis DAG (GRI-06 -> GRI-11)

## Purpose
Execute end-to-end multi-step GIS processing, modeling, cartographic export, organized delivery directory (`SIRAG_<project>_<run_id>`), and clean-rerun QA.

## Workflow Steps
1. Validate `GeoResearchPlan` DAG prerequisites, metric CRS transformations, and data licenses.
2. Execute via active adapter (`arcmap_adapter`, `arcgis_pro_adapter`, `qgis_adapter`, or `python_geo_adapter`), logging parameters & step SHA-256 digests.
3. Build organized delivery folder + auto-generated `14_Execution_Guide/EXECUTION_GUIDE.ar.md` purely from real execution logs + run clean reproducibility check.

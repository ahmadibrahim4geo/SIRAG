# Execution Guide Generation Contract (`EXECUTION_GUIDE.ar.md`)

SIRAG guarantees that step-by-step reproducible GIS guides (`EXECUTION_GUIDE.ar.md`) reflect **actually executed pipeline runs**, never generic tutorials or post-hoc hallucinations.

## How `scripts/geospatial_delivery.py` Builds the Guide

1. **Input Constraint (`StepExecutionRecord[]`):** Every entry rendered into `EXECUTION_GUIDE.ar.md` must match `core/contracts/step-execution-record.schema.json` with verified `step_id`, `engine`, `tool_name`, input/output SHA-256 digests, exit code, and timestamps.
2. **Engine-Specific Provenance:**
   - Records exact binary paths/versions observed (`ArcMap 10.9.1`, `QGIS 4.2.3`, or `Python 3.14.7`).
   - Preserves CRS definitions (`EPSG`), attribute join keys, classification counts, and sidecar files (`.shp/.dbf/.shx/.prj/.cpg`).
3. **Zero Fabrication Rule:**
   - Unrun or `BLOCKED` steps (such as `ArcGIS Pro` on hosts where initialization timed out) are rendered explicitly in an honest status section rather than disguised as completed commands.
   - Re-running against identical clean CSV inputs produces byte-identical numeric digests (`hash equality` checked in `tests/test_phase18_22_gri_engines.py`).

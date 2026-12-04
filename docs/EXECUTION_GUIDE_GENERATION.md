# Execution Guide Generation Contract (`EXECUTION_GUIDE.ar.md`)

SIRAG builds `EXECUTION_GUIDE.ar.md` from the step records supplied for a run. The delivery builder records whether outputs reopened for hashing match those records. Scientific verification, visual inspection and clean reruns require their own observations.

## How `scripts/geospatial_delivery.py` Builds the Guide

1. **Step records:** The builder requires unique step IDs and checks the output paths and SHA-256 values of successful steps. It records mismatches in `delivery_checks.step_log_discrepancies`. The complete record contract is in `core/contracts/step-execution-record.schema.json`.
2. **Engine-Specific Provenance:**
   - Records exact binary paths/versions observed (`ArcMap 10.9.1`, `QGIS 4.2.3`, or `Python 3.14.7`).
   - Preserves CRS definitions (`EPSG`), attribute join keys, classification counts, and sidecar files (`.shp/.dbf/.shx/.prj/.cpg`).
3. **Zero Fabrication Rule:**
   - Unrun or `BLOCKED` steps (such as `ArcGIS Pro` on hosts where initialization timed out) are rendered explicitly in an honest status section rather than disguised as completed commands.
   - A separate test compares the CSV digest in an isolated rerun. The builder itself records the supplied rerun command and reports `clean_rerun: NOT_RUN`.

The manifest exposes the eight plan gate IDs `GEO-G0` through `GEO-G7` with explicit statuses. The narrower automated checks in `delivery_checks` cover step output hashes and artifact structure. Each run writes new records. Use a new run directory for a revised delivery.

# 06 — Existing-Project Organization, Versioning & Unified Delivery (`v2`)

## Six Rules for User Project Folders
1. **Respect the authorized project root:** Honor explicit user paths first, then clear existing folders; create new subfolders only when an actual deliverable requires them. For a simple question, answer in chat; for a single requested file, return that file without creating unnecessary scaffolding.
2. **Reuse existing raw-data folders:** If `Raw_Data`, `raw_data`, `02_Raw_Data`, `01_Original_Data`, or `البيانات الخام` already exists, skip creating a new raw directory and keep raw inputs untouched in place. Write derived outputs separately with input SHA-256 links.
3. **Protect existing work and prior versions:** Never overwrite original inputs or approved releases. Emit revisions with explicit version suffixes (`_v02`), link them to their parent/source hash, and keep the previous approved version intact if a new run fails.
4. **Classify outputs by function:** Keep final tables/maps in analysis/cartography outputs, intermediate data in processed folders, and project-generated scripts under reproducibility with exact run commands and tool versions.
5. **Document every visual & companion file:** Bundle Shapefile sidecars (`.shp/.shx/.dbf/.prj/.cpg/.qpj/.shp.xml`) and GeoPackage companions (`-wal/-shm`) atomically; link every figure/map in research manuscripts to its caption, body discussion, and index entry.
6. **Enforce Windows/Linux path safety & privacy:** Reject traversal (`..`), symlinks/junctions, UNC paths (`\\server\share`), Windows reserved names (`CON/PRN/AUX/NUL/COM1..9/LPT1..9`), and trailing dots/spaces. Redact personal home paths (`C:\Users\...`, `/home/...`) to relative paths in shareable manifests.

## Unified Delivery Contract (`schema_version: "2.0"`)
- **Final Reply:** Start with the primary deliverable path/link, its `status_v14`, what was verified, and any `PARTIAL` or `NOT_RUN` checks.
- **Delivery Guide (`README_AR.md` for multi-file projects):** Concise start-here guide naming the primary file to open first, file meanings, rerun commands, raw-data locations, and limitations.
- **Delivery Manifest (`DELIVERY_MANIFEST.json`, `schema_version: "2.0"`):** Lists each artifact's stable `artifact_id`, redacted relative `path`, `purpose`, `checksum` (`SHA-256`), `companion_paths`, `version_link`, `status_v14`, `evidence_tier`, and `limitations`, plus explicit separation of `integrity`, `technical`, `scientific`, and `host` quality gates.

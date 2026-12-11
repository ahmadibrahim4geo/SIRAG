# Phase 00 Acceptance Report — Baseline Inventory, Audit & Merge Crosswalk

- **Phase:** `00` (Inventory & Audit / الجرد والتدقيق)
- **Date:** `2026-12-06`
- **Baseline SHA (`HEAD`):** `bd9199e371dfdae833393bc7ef37b970c83e054d`
- **Remote `origin/main`:** `bd9199e371dfdae833393bc7ef37b970c83e054d` (`https://github.com/ahmadibrahim4geo/SIRAG.git`)
- **Working Tree at Start:** Clean (`## main...origin/main`)
- **Observed Version:** `4.0.1` (`standalone/SKILL.md`, `CHANGELOG.md`, `plugins/platforms.json`); `scripts/sirag_mcp.mjs` `SERVER_INFO.version` currently reports `4.0.0` (logged for harmonization in Phase 15/18; old `0.5.0` is NOT imposed).
- **Phase Status:** **`PASS`** (Baseline inventoried and executed (`test-results`); environment gaps & remote `gh` auth gap documented honestly).

---

## 1. Repository Inventory Observed

| Component / Registry | Observed Count / Metric | Evidence Path | Status |
|---|---|---|---|
| Functional Skills (`skills/*/SKILL.md`) | `61` skills (enforced by `build_skill_bundle.py`) | `skills/` | `KEEP / EXTEND` |
| Router Modes (`core/role-router/router.mjs`) | `30` explicit modes + `DP-01..10` & `G-01..14` lazy matchers | `core/role-router/router.mjs` | `KEEP / EXTEND` |
| Standalone vs Root Skill | `66,389 B` (`standalone/SKILL.md`), `66,681 B` (`SKILL.md`), Antigravity compact `3,583 B` (`<= 24 KB`) | `standalone/SKILL.md`, `SKILL.md`, `plugins/antigravity/SKILL.md` | `KEEP / EXTEND` |
| MCP Tools (`scripts/sirag_mcp.mjs`) | `37` tools (`27` explicit objects + `10` array-mapped) | `scripts/sirag_mcp.mjs` | `KEEP / EXTEND` |
| GeoLex Core (`concepts.jsonl`) | `20,165` unique concepts (`14.31 MB`), `23` domains, `120` acronyms, `188` relations, `p50=28.85 ms` / `p95=34.2 ms` | `knowledge/geolex/` | `KEEP / EXTEND` |
| Gazetteer & Geoscience Entities | `15,873` gazetteer places; `4,741` geoscience entities (`G-A04` separated) | `knowledge/arabic/diacritization/geographical_names/gazetteer.json`, `knowledge/geoscience/geoscience_entities.jsonl` | `KEEP / EXTEND` |
| Translation Packs & Glossary | `7` packs (`de, en, es, fr, ru, t3_experimental, zh`); `2,185` glossary entries | `knowledge/translation/` | `KEEP / EXTEND` |
| Equations & Workflows | `45` equations (`42` domain + `3` basic); `34` V4 workflows (`GEO-W01..18`, `HG-W01..16`) + `51` recipes | `scripts/equations.mjs`, `knowledge/geoscience/`, `knowledge/domains/`, `workflows/recipes/` | `KEEP / EXTEND` |
| Method Cards | `101` method entries (`16` native fixture, `32` numeric, `53` partial; `101` `full_method_acceptance: NOT_RUN`) | `knowledge/methodologies/plan-method-index.json`, `reports/METHOD_ACCEPTANCE_MATRIX.json` | `EXTEND (E0-E5)` |
| Sources & Integrations | `185` integration records (`184` `REFERENCE_ONLY`, `1` `OPTIONAL_LOCAL_DICTIONARY`); `78` discovery candidates; `27` manifest sources | `integrations/registry.json`, `libraries/data-source-registry/` | `EXTEND` |
| Packaging & Plugins | `10` tracked platform ZIPs (`SHA256SUMS` valid); `6` native profiles; `954` manifest entries in `full-bundle-files.json` | `plugins/`, `plugins/packages/`, `plugins/full-bundle-files.json` | `KEEP / REBUILD IN PH18` |
| Traceability Backlog | `777` requirement rows (`PARTIAL`), `60` scenarios (`PARTIAL`), `17` env-blocked + `3` deferred desktop tests | `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/CONSOLIDATED_ACCEPTANCE_BACKLOG.md` | `EXTEND` |

---

## 2. Baseline Execution Results (Actual Commands Run `2026-12-06`)

| Command | Scope | Result | Notes |
|---|---|---|---|
| `node scripts/run_node_tests.mjs` | All JS unit & integration tests | **`PASS`: `303 / 303`** (`0` fail, `0` skip) | Executed cleanly in `7.17s` |
| `python -m unittest discover -s tests -p "test_*.py" -v` (`SIRAG_VALIDATION_DEFER_DESKTOP_GIS=1`, `SIRAG_VALIDATION_DEFER_WORD_COM=1`) | Core & library Python test suite | **`PARTIAL`: `195 PASS / 22 SKIP / 0 FAIL` (`217` total)** | Skips: `5` deferred desktop/Word COM, `7` `jsonschema`, `2` `xarray`, `5` `sklearn/xgboost`, `3` Arabic font/`RAQM` |
| `python scripts/anti_stub_scan.py` | `scripts, core, adapters, integrations, skills, workflows` | **`PASS`**: `338` files scanned, `0` findings | Zero stubs/TODOs/FIXMEs |
| `python -B -m scripts.geolex.run_v4_diagnostics` | Stratified V4 GeoLex & domain QA (`G-T01..10`, `H-T01..08`) | **`PASS`: `18 / 18`** (`p50=28.85 ms`, `p95=34.2 ms`) | `Gold` explicitly `BLOCKED_HUMAN`; `historical_b0_b1_runs_kept_separate: 218079` |
| `node scripts/acceptance_snapshot.mjs` | Read-only tracking inventory | **`TRACKING_INVENTORY_ONLY`** | `777` reqs (`PARTIAL`), `60` scenarios (`PARTIAL`), `101` methods (`NOT_RUN` full), `1020` structure entries |
| `python check_skill_archives.verify_tracked('.')` | Canonical bytes & `SHA256SUMS` across 10 platform ZIPs | **`PASS`: `10 / 10`** | `host_install: NOT_RUN` |
| `python scripts/sirag_bench.py inventory --manifest benchmarks/manifests/b0_manifest.json` | B0 manifest integrity | **`PASS`**: `79` unique cases, `gold_status: BLOCKED` | Verified |
| `python scripts/sirag_bench.py inventory --manifest benchmarks/manifests/v4_silver_holdout_manifest.json` | V4 Silver/Holdout manifest check | **`FAIL`** (`ValueError: Invalid benchmark_stage`) | **Audit Finding:** `scripts/benchmark/manifest.py` rejects V4 stage identifier; queued for Phase 02 fix |

---

## 3. Host Environment & Software Capabilities Observed

- **Node.js:** `v26.7.0` (`C:\Program Files\nodejs\node.exe`)
- **Default Python:** `3.14.7` (`C:\Users\ahmad\AppData\Local\Python\pythoncore-3.14-64\python.exe`)
  - Installed geo/doc packages: `geopandas 1.2.0`, `rasterio 1.5.2`, `scipy 1.18.1`, `numpy 2.5.3`, `pandas 3.0.6`, `pyproj 3.8.0`, `shapely 2.1.2`, `pyogrio 0.13.0`, `matplotlib 3.11.2`, `pillow 12.3.0` (`RAQM=False`), `python-docx 1.2.0`, `pymupdf 1.28.2`, `pyarrow 26.0.1`, `netCDF4 1.7.4`, `openpyxl 3.1.5`, `networkx 3.7`, `onnxruntime 1.30.0`.
  - Missing in default Python 3.14.7: `jsonschema`, `xarray`, `scikit-learn`, `xgboost`, `Pillow` RAQM.
- **Installed Desktop GIS / Engineering / Document Tools Discovered on Host (Probed Read-Only):**
  - `QGIS 4.2.3-Belém do Pará` (`C:\Program Files\QGIS 4.2.3\bin\python-qgis.bat` — initialized!)
  - `ArcGIS Pro` (`C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe`, Python `3.13.7`, has `arcpy`, `jsonschema`, `xarray`, `geopandas`, `rasterio`, `scipy`, `PIL`)
  - `ArcMap 10.8 / 10.9.1` (`C:\Python27\ArcGIS10.8\python.exe`, `C:\Python27\ArcGISx6410.8\python.exe`)
  - `EPA SWMM 5.2.4 (64-bit)` (`runswmm.exe`), `HEC-HMS 4.12`, `HEC-RAS 5.0.3`, `HY-8 7.80`, `Hydraulic Toolbox 5.3`, `WMS 11.3`, `GlobalMapper 27.0`, `GPlates`
  - Arabic fonts in `C:\Windows\Fonts\`: `Amiri-Regular.ttf`, `arial.ttf`, `tahoma.ttf`, `ARIALUNI.ttf`
  - `uv.exe` (`C:\Users\ahmad\.local\bin\uv.exe`), `git.exe` (`GitHubDesktop\app-3.7.1\...\git.exe`), `gh.exe` (`WinGet\...\gh.exe` — currently **not logged in**; `git ls-remote origin` succeeds via GCM).
- **Absent on Host:** `LibreOffice` (`soffice`), `Tesseract OCR`, `MODFLOW 6` (`mf6`), `FloPy`, `Rscript`, `grass`, `whitebox_tools`.

---

## 4. Old-to-New Merge & Gap Crosswalk

See [`reports/v2_requirements_crosswalk.json`](v2_requirements_crosswalk.json) for full machine-readable mapping of:
- `P-01..P-15` / `WS-0..WS-12` → Phases `00–20`
- `Q01–Q20` (`42,000` minimum distinct case targets, with `Q15 = 4,000` for Groundwater Analytical + Research)
- Existing backlog items: `17` env-blocked Python tests, `3` deferred desktop GIS tests, `101` Method Cards needing `E0–E5` separation, `CONSOLIDATED_ACCEPTANCE_BACKLOG.md` gates, and `20,000`-case human Gold track (`BLOCKED_HUMAN` preserved independently).

## 5. Changed Files in Phase 00 & Risks / Exit Check

- **Files Added:** `reports/PHASE_00_ACCEPTANCE.md`, `reports/v2_requirements_crosswalk.json`, `reports/SIRAG_V2_EXECUTION_TRACKER.json`
- **Risks & Blockers Noted:**
  1. `gh auth status` reports not logged into GitHub hosts; `git` credential manager handles `ls-remote origin`, while Phase 20 remote Actions checks will check `gh`/API availability and mark any auth-gated item `BLOCKED` if inaccessible without bypassing controls.
  2. Default Python `3.14.7` lacks `jsonschema`, `xarray`, `scikit-learn`, `xgboost`, and `RAQM` in `Pillow`, whereas CI (`requirements-ci.txt`) and `arcgispro-py3` provide parts of these. Core T0 MUST continue working cleanly without them.
  3. `Human Gold` & `independent human expert review (E5)` require actual human reviewers (`BLOCKED_HUMAN`); deterministic pipelines/fixtures never forge human acceptance.
- **Exit Criteria:** SHA recorded (`bd9199e371dfdae833393bc7ef37b970c83e054d`), real baseline executed (`303` Node, `217` Py, `18` V4 diagnostics, `338` stub scan), crosswalk stored, zero regressions. **Phase 00 = `PASS`**.

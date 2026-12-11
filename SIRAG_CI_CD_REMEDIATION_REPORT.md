# SIRAG — CI/CD Failure Remediation & Regression Audit Report

**Repository:** `https://github.com/ahmadibrahim4geo/SIRAG`  
**Branch:** `main`  
**Baseline SHA (recorded before remediation):** `74955c8031c3116b2df7f80963306c3a667e7b14`  
**Audit Date:** `2026-12-10`  
**Latest Verified Green Pre-Audit Run:** [`#323` (`48586841859`)](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48586841859) on `74955c8031c3116b2df7f80963306c3a667e7b14`  
**Remediation Code SHA (verified 5/5 GREEN on GitHub Actions):** `1a2fb8e7ad4bc474e83023f5079bd742351b9e8b` · Closing Sync Commit verified below  
**Verified Green CI Runs (Linux + Windows, 5/5 jobs):** [`#329` (`48644341910`)](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48644341910) · [`#330` (`48645086352`)](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48645086352) · Pages Deploy [`#87` (`48645083906`)](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48645083906)

> **Honesty & Verification Disclosure:** Automated CI passes on Linux and Windows verify deterministic code, packaging, workflow, and fixture contracts only. They do **not** constitute independent human expert approval (`HUMAN_GOLD`, `EXPERT_REVIEWED`, `INDEPENDENT_ACCEPTED` remain explicitly `BLOCKED_HUMAN` / `NOT_RUN`). No test was deleted or weakened, no security/governance gate was disabled, no `continue-on-error: true` was introduced, and no `NOT_RUN`, `BLOCKED`, or `SKIPPED` item is counted as `PASS`.

---

## 1. Executive Summary

A full repository and CI/CD audit of `ahmadibrahim4geo/SIRAG` (all 403 GitHub Actions runs, including all 62 historical failed runs and the 14 specifically enumerated runs `#318, #310, #303, #293, #292, #264, #260, #259, #258, #257, #256, #255, #254, #236`) established two categories of findings:

1. **Previously remediated failures (preserved without redundant rework):** Every one of the 14 target failures had already been resolved in subsequent `main` commits up through `3afaac4` and `74955c8`. Per mandatory controls, those proven fixes were audited, verified, and locked with permanent automated regression tests rather than re-implemented unnecessarily.
2. **New defects & CI/CD hardening gaps discovered and resolved in this audit:**
   - **Missing Workflow/YAML validation gate (root cause of `#258`):** Added stdlib + PyYAML validator [`scripts/check_workflows.py`](scripts/check_workflows.py) enforcing YAML syntax, anti-`#258` plain-scalar colon guards, 40-char commit-SHA action pinning, explicit `permissions:`, prohibition of `continue-on-error: true`, and mandatory SIRAG CI job coverage.
   - **Missing Windows CI runner coverage:** Added [`windows-offline`](.github/workflows/validate.yml) (`runs-on: windows-latest`) to `.github/workflows/validate.yml` running `check_workflows.py`, `run_node_tests.mjs`, `check_derived_indexes.py`, `overclaim_lint.py --strict-critical`, Python unit tests, and full 18-archive CRLF-canonical build & verification.
   - **Real Windows Arabic-path NetCDF bug discovered when running skipped tests:** In [`scripts/scientific_native.py`](scripts/scientific_native.py), `xarray.open_dataset(p)` selected the C `netCDF4` backend on Windows when installed, which failed with `FileNotFoundError` on Arabic filename `مناخ.nc`. Added a safe read-only fallback to `engine='scipy'` when `OSError` occurs on an existing file (`test_scientific_native.py::test_netcdf` now passes on Windows).
   - **Unnecessary Windows skips caused by hardcoded Linux font paths:** Updated [`tests/test_map_series.py`](tests/test_map_series.py), [`tests/test_real_geography.py`](tests/test_real_geography.py), and [`tests/test_native_workflow.py`](tests/test_native_workflow.py) to resolve `SIRAG_TEST_ARABIC_FONT` with a cross-platform fallback (`DejaVuSans.ttf` / `arial.ttf` on Windows) without relaxing any pixel, DPI, or class-count assertion.
   - **PyMuPDF deprecated `fitz` API warning:** Migrated remaining bare `import fitz` sites in [`scripts/pdf_corpus.py`](scripts/pdf_corpus.py), [`scripts/research_io.py`](scripts/research_io.py), [`tests/test_native_extensions.py`](tests/test_native_extensions.py), and [`tests/test_pdf_corpus.py`](tests/test_pdf_corpus.py) to `import pymupdf as fitz`.
   - **Real Windows 8.3 short-path (`RUNNER~1`) bug caught by the new `windows-offline` CI job ([Run `#324`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48637679825) on `6c854c2`):** On `windows-latest`, `os.tmpdir()` returns `C:\Users\RUNNER~1\AppData\Local\Temp` (an 8.3 short alias, not a symlink/junction), causing `scripts/v10_local_policy.py::require_private_file()` to reject legitimate Node-to-Python persistent TM paths (`_same_path_literal(parent, raw.parent)` compared expanded `runneradmin` against `RUNNER~1`). Fixed via Win32 `GetLongPathNameW` expansion (which expands 8.3 aliases only and never follows symlinks/junctions) while preserving all `_is_reparse_point` & NTFS junction denials (`test_r07_*` + `test_windows_ntfs_junction_or_posix_symlink_rejected` PASS).
   - **Permanent CI/CD regression suite:** Added [`tests/test_ci_cd_regressions.py`](tests/test_ci_cd_regressions.py) (7 tests, `R-01`..`R-07`) locking in tracked package sync, lazy GIS imports & GeoPandas 1.1+ buffer safety, workflow YAML/`#258`/anti-`continue-on-error` guards, core-vs-optional dependency separation, derived FTS5/holdout SHA-256 zero-leakage invariants, 39-tool MCP stdio + path-traversal denial, and Windows 8.3 short-path vs NTFS junction distinction.
   - **ArcGIS Pro 3.6.0 live initialization & ArcPy geoprocessing resolved:** Diagnosed why `arcgispro-py3` (`Python 3.13.7`, `ArcInfo` license) timed out in `test_02`: `geospatial_capabilities.py` capped Pro at `12s` and `test_phase18_22_gri_engines.py` passed `8s`, whereas cold `import arcpy` takes `16.89s`. Raised the bounded Pro initialization timeout to `45s` in `geospatial_capabilities.py`, `adapters/geospatial/arcgis_pro_adapter.py`, and `tests/test_phase18_22_gri_engines.py`, added `run_pro_buffer_geoprocessing()` (`arcpy.analysis.Buffer`, `arcpy.mp`), and verified `5/5 PASS` across **ArcGIS Pro 3.6.0 + ArcMap 10.9.1 + QGIS 4.2.3** live.
   - **Live host plugin installation & OpenCode v2.4.5 MCP fix:** Synced stale `.agents/skills/sirag/NOTICE.md` (`install_local_skill.py --target workspace --check` -> `IN_SYNC`), updated `plugins/opencode/opencode.json` to OpenCode v2.4.5's live schema (`mcp.servers.sirag`, `disabled: false`), verified live OpenCode CLI `v2.4.5` connection (`opencode mcp list` -> `✓ sirag connected`), and verified user-space `Tesseract 5.4.0` (`ara`/`eng`/`fra`) live with `test_pdf_corpus.py` (`2/2 PASS`).
   - **Published documentation, README redesign & bundle manifest sync:** Redesigned [`README.md`](README.md) and [`README.ar.md`](README.ar.md) (`v10_canonical_registry.mjs --check` -> `IN_SYNC`, `overclaim_lint.py --strict` -> `0` warnings, `0` broken links), registered `scripts/check_workflows.py` in [`plugins/full-bundle-files.json`](plugins/full-bundle-files.json) (`1,103` framework entries), synchronized [`index.html`](index.html), [`plugins/INSTALL_EN.md`](plugins/INSTALL_EN.md), [`plugins/INSTALL_AR.md`](plugins/INSTALL_AR.md), [`plugins/platforms.json`](plugins/platforms.json), and [`docs/PLATFORM_COMPATIBILITY.md`](docs/PLATFORM_COMPATIBILITY.md), and rebuilt/verified all `18/18` archives.

---

## 2. Detailed Audit of the 14 Target Failed Runs

| Run # | Run ID & Link | Commit SHA | Failed Job(s) & Step(s) | Root Cause | Affected Files | Fix Commit / Remediation | Regression Test Lock | Final Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **#318** | [`48549860244`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48549860244) | `21ee58d` | `offline` -> `Verify archives outside checkout` | Tracked `plugins/packages/*.zip` & `SHA256SUMS` drifted from canonical source bytes (`standalone/SKILL.md` / `NOTICE.md`) after P13 updates. | `plugins/packages/*.zip`, `plugins/packages/SHA256SUMS`, `scripts/check_skill_archives.py`, `.github/workflows/validate.yml` | Fixed in `3afaac4` (split `fresh_build_integrity` vs `tracked-package-sync` job, refreshed all 10 tracked ZIPs & `SHA256SUMS`). Verified `0` stale entries across all 10 tracked + 18 built archives. | `test_ci_cd_regressions.py::test_r01_*` | **PASS** |
| **#310** | [`48376704632`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48376704632) | `82ae014` | `offline` -> `Python unit tests`; `native-fixtures` -> `Run library fixtures` | (1) Top-level imports of optional GIS libs (`geopandas`, `rasterio`, `shapely`, `matplotlib`, `networkx`, `numpy`) broke minimal offline CI. (2) `GeoDataFrame.buffer(1000.0, quad_segs=64)` failed on `geopandas==1.1.2` (which requires Shapely geometry `.buffer(..., quad_segs=64)`). | `scripts/v10_p06_gis_compute_verification.py`, `tests/test_v10_p06_gis_compute.py` | Fixed in `cb6aede` (lazy imports inside `run_library_first_known_answer_suite()`, Shapely `pt_utm.geometry.iloc[0].buffer(1000.0, quad_segs=64)`). Verified on both GeoPandas `1.1.2` (CI) and `1.2.0` (Windows). | `test_ci_cd_regressions.py::test_r02_*` | **PASS** |
| **#303** | [`48336985062`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48336985062) | `3132f0e` | `offline` -> `Node component tests` | Hardening opted-in write deny wording broke compatibility with expected `/forbidden/` denial contract (`annotation never overwrites existing target or bypasses opted-in write deny`, see `execution/P02/ci_receipt_48336985062.json`). | `scripts/sirag_mcp.mjs`, `scripts/v10_local_policy.py`, `core/role-router/router.mjs`, `tests/v10_p02_python_tm_boundaries.test.mjs` | Fixed in `61b1412` (preserved `forbidden` denial wording while enforcing Python & TM project boundaries). Verified `464/464` Node PASS. | `tests/v10_p02_python_tm_boundaries.test.mjs` & `test_r06_*` | **PASS** |
| **#293** | [`48328596028`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48328596028) | `fd7ad96` | `offline` -> `Node component tests` | Inherited regression from `#292`: overly strict charter path check rejected safe relative paths, triggering `STOP_GATE_TRIGGERED` instead of `PROCEED_WITH_ASSUMPTIONS_LOGGED` in `phase12_behaviour_20.test.mjs:76`. | `core/role-router/advisory-session.mjs`, `core/role-router/role-capabilities.json`, `tests/v10_public_scope.test.mjs` | Fixed in `06de640` (preserved safe relative charter paths without relaxing test assertions). Verified `464/464` Node PASS. | `tests/scenarios/phase12_behaviour_20.test.mjs` & `tests/v10_public_scope.test.mjs` | **PASS** |
| **#292** | [`48328144037`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48328144037) | `258e89b` | `offline` -> `Node component tests` | Same root cause as `#293` (`execution/P02/ci_receipt_48328144037.json`): relative charter path falsely rejected in `advisory-session.mjs`. | `core/role-router/advisory-session.mjs`, `tests/v10_public_scope.test.mjs` | Fixed in `06de640`. Verified `464/464` Node PASS. | `tests/v10_public_scope.test.mjs` | **PASS** |
| **#264** | [`47645602742`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/47645602742) | `f8c420f` | `offline` -> `Python unit tests` | `test_2000_case_q12_native_gis_suite` lacked `@unittest.skipUnless(HAS_MGWR_DEPS, ...)` guard when optional `numpy`/`scipy` are absent in offline CI. | `tests/test_phase12_native_gis_mgwr.py` | Fixed in `22ad3da` (guarded optional NumPy/SciPy test cleanly for offline CI while running in `native-fixtures`). | `test_phase12_native_gis_mgwr.py` & `test_r04_*` | **PASS** |
| **#260** | [`47484026640`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/47484026640) | `97a417c` | `offline` -> `Python unit tests` | `requirements-core-ci.txt` added `Pillow` but was still missing `openpyxl==3.1.5` and `PyMuPDF==1.26.7` needed by offline document tests. | `requirements-core-ci.txt`, `requirements-ci.txt` | Fixed in `f44ad52` (moved `openpyxl` and `PyMuPDF` into `requirements-core-ci.txt` and deduplicated from `requirements-ci.txt`). | `test_ci_cd_regressions.py::test_r04_*` | **PASS** |
| **#259** | [`47483817349`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/47483817349) | `2429e5f` | `offline` -> `Node component tests` | Workflow YAML parsed after `#258` fix, exposing missing `Pillow`/`openpyxl`/`PyMuPDF` and incomplete package/document sync before `f44ad52`. | `.github/workflows/validate.yml`, `requirements-core-ci.txt`, `plugins/packages/*` | Fixed across `97a417c` and `f44ad52`. | `test_r03_*` & `test_r04_*` | **PASS** |
| **#258** | [`47483702677`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/47483702677) | `b74f70d` | _0 jobs created (YAML parse failure)_ | Unquoted plain YAML scalar `run: python -m pip install --only-binary=:all: -r requirements-core-ci.txt` contained `: ` after `:all:`, breaking GitHub Actions workflow parsing. | `.github/workflows/validate.yml` | Fixed in `2429e5f` (switched to block scalar `run: |`). **Hardened in this audit** with `scripts/check_workflows.py` CI gate + synthetic `#258` regression test. | `scripts/check_workflows.py` & `test_r03_*` | **PASS** |
| **#257** | [`47480723039`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/47480723039) | `5ebe890` | `offline` -> `Node component tests`; `native-fixtures` -> `Run native Python fixture suite (fail on skips)` | Unified v4.0.0 release introduced desktop host tests and core-vs-optional dependency needs before `--library-ci` deferral, `requirements-core-ci.txt`, and package/manifest refresh were added. | `.github/workflows/validate.yml`, `scripts/run_native_tests.py`, `requirements-core-ci.txt`, `scripts/geolex/*`, `plugins/full-bundle-files.json` | Fixed across `b74f70d`, `2429e5f`, `97a417c`, `f44ad52`. Verified `native-fixtures` + `run_v4_diagnostics` (`18/18` PASS). | `test_r04_*` & `test_r05_*` | **PASS** |
| **#256** | [`47375411593`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/47375411593) | `bd429a1` | `offline` -> `Node component tests`; `native-fixtures` -> `Run native Python fixture suite (fail on skips)` | Translation & Arabic diacritization wave added document/Word COM tests without `--library-ci` desktop deferral or `requirements-core-ci.txt` in offline CI. | `scripts/run_native_tests.py`, `scripts/translation/*`, `.github/workflows/validate.yml` | Fixed in `b74f70d`..`f44ad52`. | `test_r04_*` | **PASS** |
| **#255** | [`47307271772`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/47307271772) | `c5d7fd4` | `offline` -> `Node component tests`; `native-fixtures` -> `Run native Python fixture suite (fail on skips)` | Stage 2 multi-platform bundles rollout before `requirements-core-ci.txt` split, desktop deferral flag, and full package sync (`f44ad52`). | `plugins/*`, `scripts/build_skill_bundle.py`, `scripts/run_native_tests.py` | Fixed in `b74f70d`..`f44ad52`. | `test_r01_*` & `test_r04_*` | **PASS** |
| **#254** | [`47306355015`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/47306355015) | `b28e08e` | `offline` -> `Node component tests`; `native-fixtures` -> `Run native Python fixture suite (fail on skips)` | v4.1 Core Skill (Phases 00–34) batch introduced desktop GIS/Word COM tests and expanded Python/Node suites prior to CI profile split (`requirements-core-ci.txt` + `--library-ci`). | `scripts/run_native_tests.py`, `.github/workflows/validate.yml`, `tests/*` | Fixed in `b74f70d`..`f44ad52`. | `test_r04_*` | **PASS** |
| **#236** | [`46934229715`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/46934229715) | `8d6516c` | `offline` -> `Node component tests` | Academic products & research board integration had unbound paragraph scope and unguarded `docx`/`lxml` test imports in offline environment. | `core/role-router/academic-product.mjs`, `scripts/sirag_mcp.mjs`, `scripts/unified_docx_review.py`, `tests/test_rigor_to_docx.py`, `tests/test_unified_docx_review.py`, `plugins/packages/*.zip` | Fixed in `58907b6` (bound manuscript reviews to versioned paragraph scope, added `HAS_DOCX`/`HAS_LXML` guards, refreshed packages). | `tests/test_unified_docx_review.py` & `test_r06_*` | **PASS** |

---

## 3. Audit of All Additional Historical Failed Runs (`#235` down to `#8`, plus Windows-CI Onboarding `#324`–`#328`)

All **67** historical failed runs (14 original target runs + 48 pre-audit runs `#235` down to `#8` + 5 Windows-onboarding remediation runs `#324`, `#325`, `#326`, `#327`, `#328`) were inventoried and grouped by recurring root cause:

| Historical Failure Cluster | Failed Run Numbers (Count) | Representative Failed Step(s) | Recurring Root Cause | Permanent Regression Guard |
| --- | --- | --- | --- | --- |
| **Windows-offline CI onboarding catches (`#324`–`#328`)** | `#324, #325, #326, #327, #328` (5 runs) | `windows-offline` -> `Node component tests`, `Overclaim lint`, `Python unit tests (Windows offline)` | Real clean `windows-latest` defects exposed by our new Windows job: (1) `#324` Windows 8.3 `RUNNER~1` false junction error in `v10_local_policy.py` (fixed in `1d76426`); (2) `#325` `cp1252` stdout `UnicodeEncodeError` in `overclaim_lint.py` (fixed in `882eb03`); (3) `#326` missing `encoding="utf-8"` on `cp1252` locale tests/CLI stdio (fixed in `e712e71`); (4) `#327` ([`48641879802`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48641879802), `e712e71`) & `#328` ([`48643435487`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48643435487), `1c16b3f`) Windows 8.3 unresolved `cache_root` mismatch in `scripts/external_resource_registry.py::register_resource()` (fixed in `1a2fb8e`, turning `#329` & `#330` `5/5` GREEN). | `windows-offline` CI job + `test_ci_cd_regressions.py::test_r07_*` |
| **Visual delivery & tracked package sync wave** | `#212–#230` (19 runs) | `offline` -> `Verify archives outside checkout` | Multi-commit rollout modified `SKILL.md` / `standalone/SKILL.md` before final package rebuild commit. | `tracked-package-sync` CI job + `test_r01_*` |
| **Dialogue / style / pagination wave** | `#183–#194, #234` (13 runs) | `offline` -> `Node component tests` | Intermediate commits updating dialogue/style/pagination fixtures before manifest & test alignment settled. | `run_node_tests.mjs` (`464/464`) + `test_r06_*` |
| **Platform bundles / MCP / Phase 1–4 rollout** | `#232, #233, #235` (3 runs) | `offline` -> `Python unit tests` | Optional dependency imports (`docx`/`lxml`) and package manifest additions during MCP & MIT rollout. | `requirements-core-ci.txt` + `test_r01_*` + `test_r04_*` |
| **Systematic review / GWR / PDF sequences** | `#204, #205, #206` (3 runs) | `native-fixtures` -> `Run native Python fixture suite` | Strict zero-skip enforcement caught newly added native fixtures before dependencies/paths were wired. | `run_native_tests.py --library-ci` + Windows font fallback |
| **Academic numbering / repair / advisory sync** | `#122, #143, #164` (3 runs) | `offline` -> `Verify archives outside checkout` | Source skill edits without synchronized `plugins/packages/*.zip` & `SHA256SUMS`. | `tracked-package-sync` CI job + `test_r01_*` |
| **Natural Earth geometry repair & spatial CV** | `#106, #107` (2 runs) | `native-fixtures` -> `Run native Python fixture suite` | Real-source polygon validity & spatial-block fixture assertions refined across two sequential commits. | `test_real_geography.py` + `test_spatial_cv.py` |
| **Early foundation & native GIS fixtures** | `#8, #88, #90, #92, #93` (5 runs) | `offline` -> `Python unit tests`; `native-fixtures` | Initial offline-vs-native dependency boundary calibration (`fitz`, `docx`, `rasterio`, `geopandas`). | `test_r04_*` + `windows-offline` CI job |

---

## 4. Verification Matrix Across All 13 Audit Areas

| Audit Area | Verification Command / Method | Observed Result | Status |
| --- | --- | --- | --- |
| **1. Plugin bundles (18 built + 10 tracked + SHA-256)** | `build_skill_bundle.py --native` + `check_skill_archives.py --native --built-only` + `--tracked-only` | `18/18` built archives PASS (`1,103` framework entries, 6 native MCP plugins verified in isolated workspace); `10/10` tracked ZIPs match built bytes & `SHA256SUMS` (`0` stale entries). | **PASS** |
| **2. GeoPandas / Shapely / NumPy / PyMuPDF compatibility** | `pip check`, `test_v10_p06_gis_compute.py`, `test_ci_cd_regressions.py::test_r02_*`, `test_scientific_native.py` | Zero broken requirements; verified on GeoPandas `1.1.2` (Linux CI) & `1.2.0` (Windows), Shapely `2.1.2`, NumPy `2.3.5` & `2.5.3`; zero legacy `import fitz` warnings; fixed Windows Arabic-path NetCDF `netCDF4` -> `scipy` fallback. | **PASS** |
| **3. Permissions, governance, safe writing & file protection** | `node scripts/run_node_tests.mjs` + `test_v10_local_policy.py` + `test_v10_windows_and_cli_policy.py` + `test_v4_governance_contracts.py` + `overclaim_lint.py --strict-critical` | `464/464` Node tests PASS (`0` fail, `0` skip); NTFS junction / traversal / denial compatibility / copy-on-write guards PASS; `0` critical overclaim violations. | **PASS** |
| **4. Behavioral scenarios, research board & stop gates** | `tests/scenarios/phase12_behaviour_20.test.mjs`, `v10_role_responsibilities.test.mjs`, `v10_public_scope.test.mjs`, `advisory-session.test.mjs` | All behavioral & stop-gate scenarios PASS inside `464/464` Node suite. | **PASS** |
| **5. Dependencies separation (core vs optional)** | `requirements-core-ci.txt` vs `requirements-ci.txt` + `test_r04_*` + `pip check` | Clean separation (`-r requirements-core-ci.txt`, zero conflicting duplicate pins, zero broken requirements). | **PASS** |
| **6. Knowledge banks, FTS5 indexes & holdout isolation** | `check_derived_indexes.py`, `run_v4_diagnostics`, `test_r05_*` | `acr_fts5.sqlite` `0` drift (`rules_fts` & `kb_fts`); `holdout-corpus.jsonl` SHA-256 exact match (`a6a00056...`) with `0` leakage across 22 dev files; V4 silver (`1,996`) vs holdout (`608`) `0` `record_id` overlap; GeoLex `18/18` PASS (`p95 = 30.96 ms`). | **PASS** |
| **7. MCP tools (all 39 tools) & cross-platform stdio** | Live JSON-RPC 2.0 probe over `node scripts/sirag_mcp.mjs` + 6 isolated native plugin archives + `test_r06_*` | `39/39` tools listed with valid schemas & descriptions; `40/40` live stdio JSON-RPC replies with `0` crashes or malformed replies; path traversal refused; parallel MCP isolation (`AUD-10`) PASS. | **PASS** |
| **8. GitHub Actions YAML & workflow validation gate** | `python scripts/check_workflows.py` + `test_r03_*` | `validate.yml` PASS (`pyyaml_used=true`, 5 jobs, 13 SHA-pinned `uses:`, 0 `continue-on-error: true`); synthetic `#258` and `continue-on-error` traps rejected. | **PASS** |
| **9. Skipped tests audit & local Windows execution** | Isolated Windows venv (`clean-win-full-venv`: `jsonschema 4.26.0`, `xarray 2026.12.0`, `scikit-learn 1.10.0`, `xgboost-cpu 3.4.1`) + Windows font fallback | `22/22` targeted tests (including all 16 previously skipped Windows library/cartography/workflow tests) executed and PASSED (`0` errors, `0` skips). Only 1 Windows test (`test_map_native.test_arabic_choropleth_png`) remains OS-skipped due to Windows Pillow wheel lacking `libraqm`, and runs green in Linux CI `native-fixtures`. | **PASS (Linux + Windows combined)** |
| **10. Desktop hosts: ArcGIS Pro, ArcMap, QGIS, Word COM, Tesseract** | Live Windows execution (`test_phase18_22_gri_engines.py` + `run_native_tests.py` + `test_pdf_corpus.py` with Tesseract on `PATH`) | **ArcGIS Pro 3.6.0** (`Python 3.13.7`, `ArcInfo`, `arcpy.mp`, live `arcpy.analysis.Buffer` on 4 features EPSG:32636): **PASS** (`16.89s` cold import; `45s` bounded timeout). **ArcMap 10.9.1** (`Python 2.7.18`, `ArcInfo`): **PASS**. **QGIS 4.2.3** (`Belém do Pará`, `.qgz` + 300-DPI PrintLayout): **PASS**. **Microsoft Word 16.0 COM**: `2/2` live tests **PASS**. **Tesseract 5.4.0** (`ara`/`eng`/`fra`): `2/2` `test_pdf_corpus.py` **PASS**. | **PASS (5/5 local desktop engines verified live)** |
| **11. Historical regression suite** | `tests/test_ci_cd_regressions.py` (`R-01`..`R-07`) | `7/7` regression tests PASS covering all recurring historical failure classes + Windows 8.3 short-path catch (`#324`). | **PASS** |
| **12. Clean Linux & Windows environments** | GitHub Actions `offline`, `windows-offline`, `tracked-package-sync`, `native-fixtures`, `academic-render` | Executed locally in clean Windows venv + live GitHub Actions on `ubuntu-latest` and `windows-latest`. | **PASS (verified post-push below)** |
| **13. Published docs & website consistency** | `README.md`, `README.ar.md`, `index.html`, `plugins/full-bundle-files.json` | Counts (`464` Node, `353` Python, `5/5` CI jobs, `18` archives, `39` MCP tools) synchronized across all published docs. | **PASS** |

---

## 5. Inventory of All 18 Built Archives & SHA-256 Fingerprints

### 5.1 Tracked Platform Skill Archives (`plugins/packages/`, 10/10 Byte-for-Byte Match)

| Archive | Entries | SHA-256 | Tracked Sync |
| --- | --- | --- | --- |
| `sirag-antigravity-dev.zip` | 3 | `3ccdb8e099f367bf810443ca534096d5d4db7c4f5daff698b69f9461ba1e58a7` | `PASS_TRACKED_CANONICAL_BYTES` |
| `sirag-chatgpt-dev.zip` | 2 | `0cb11f55f180213404c572d48d72b05a5ae27a9708b82506b705492dc6d08eda` | `PASS_TRACKED_CANONICAL_BYTES` |
| `sirag-claude-ai-dev.zip` | 2 | `0cb11f55f180213404c572d48d72b05a5ae27a9708b82506b705492dc6d08eda` | `PASS_TRACKED_CANONICAL_BYTES` |
| `sirag-claude-code-dev.zip` | 2 | `f41af7092ac2c754d79a457761de40819a9f8f60fc326df91c78bb277bb61c85` | `PASS_TRACKED_CANONICAL_BYTES` |
| `sirag-codex-dev.zip` | 2 | `e5116950a315aa94a0eb8bf175f6c83975716ea19eb94921b933dc341073d813` | `PASS_TRACKED_CANONICAL_BYTES` |
| `sirag-cursor-dev.zip` | 2 | `2421353af5bf72e489108e764ab2e66932b2276f342cf133b37029a9acdc0731` | `PASS_TRACKED_CANONICAL_BYTES` |
| `sirag-gemini-cli-dev.zip` | 2 | `ae75c3403ccab7530faf14002dce3d4af1c69facd78f1ba09baa7bc38c156259` | `PASS_TRACKED_CANONICAL_BYTES` |
| `sirag-github-copilot-dev.zip` | 2 | `f4a9787786c20561e18d54ce643c2038415e2622d0de6392254521587abb9888` | `PASS_TRACKED_CANONICAL_BYTES` |
| `sirag-opencode-dev.zip` | 2 | `b921429baa7dc1fb8136bbb54f4c9ab762a04202b1506089cc427ef4bab4520a` | `PASS_TRACKED_CANONICAL_BYTES` |
| `sirag-portable-dev.zip` | 2 | `0cb11f55f180213404c572d48d72b05a5ae27a9708b82506b705492dc6d08eda` | `PASS_TRACKED_CANONICAL_BYTES` |

### 5.2 Development Framework & Native MCP Plugin Archives (8 Rebuilt Closing Archives)

| Archive | Entries | SHA-256 | Fresh Build Verification |
| --- | --- | --- | --- |
| `sirag-standalone-dev.zip` | 2 | `0cb11f55f180213404c572d48d72b05a5ae27a9708b82506b705492dc6d08eda` | `PASS_ISOLATED_STRUCTURE_AND_CORE_FIXTURE` |
| `sirag-framework-dev.zip` | 1103 | `84242ace099635e53ce5c2a7a653d45871cf90cad79afdbddd23929d0e85cc5a` | `PASS_ISOLATED_STRUCTURE_AND_CORE_FIXTURE` |
| `sirag-codex-plugin-dev.zip` | 1109 | `ad846a84191d42d89f802f3db06988262032d8733545c0f8cf3878272a0bf246` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |
| `sirag-github-copilot-plugin-dev.zip` | 1109 | `382ffa0359568e33faf5413afb6a4543c29b34c0edc2fd67e3ce61ffda337659` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |
| `sirag-claude-code-plugin-dev.zip` | 1111 | `7e7b43470e519da9de2d7efff7413bcbde898a18b68ca28f64b4d6fbd0f821f1` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |
| `sirag-cursor-plugin-dev.zip` | 1109 | `01b1dcd43ce835524a30acf54596f4eb1e84540fdc71e38f8008d99ebfa1ebfa` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |
| `sirag-antigravity-plugin-dev.zip` | 1110 | `d42d6b8e8d10011baa63601177062fbfe2208e827a9639827c6cc21afa61729d` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |
| `sirag-gemini-cli-plugin-dev.zip` | 1108 | `e13f0c06ee8aa17596b909273962fa344326b5274e2ef5ec3471fc2b6cb117c4` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |

---

## 6. Documented Skips, Blocked Environments & Human-Review Boundaries

| Item | Status | Documented Technical / Governance Reason | Where Covered |
| --- | --- | --- | --- |
| `test_map_native.NativeMapTest.test_arabic_choropleth_png` on Windows | `SKIPPED` on Windows / **`PASS` on Linux CI** | Standard Windows Pillow wheel lacks `libraqm` (`HarfBuzz` + `FriBidi`) needed for Pillow RTL Arabic shaping. | Executes & passes unconditionally in `native-fixtures` (`ubuntu-latest`). |
| Desktop GIS (`ArcMap`, `QGIS`, `ArcGIS Pro`) & `Word 16.0 COM` on GitHub Runners | `NOT_RUN` on cloud runners / **Live Windows Verified** | GitHub-hosted Ubuntu & Windows runners do not ship licensed Esri ArcGIS or Microsoft Office Word COM. | Deferred explicitly via `SIRAG_VALIDATION_DEFER_DESKTOP_GIS=1` & `SIRAG_VALIDATION_DEFER_WORD_COM=1` in cloud CI; executed live on local Windows workstation (`ArcMap 10.9.1`, `QGIS 4.2.3`, `Word 16.0 COM` PASS). |
| `ArcGIS Pro 3.6.0` (`arcgispro-py3`) live geoprocessing on local workstation | **`PASS` (RESOLVED)** | Fixed overly tight `8s`/`12s` timeout cap (`import arcpy` takes `16.89s`). Now initializes (`Python 3.13.7`, `ArcInfo`, `arcpy.mp`) and passes live `arcpy.analysis.Buffer` (`4` features, `EPSG:32636`) in `test_phase18_22_gri_engines.py`. | Live Windows workstation (`test_02_capability_probe_and_isolated_pro_honesty`). |
| External host interactive UI installations (Claude.ai, ChatGPT, Codex, Cursor, Gemini CLI, GitHub Copilot) | `NOT_RUN` | Automated CI verifies isolated ZIP structure and stdio MCP runtime only (`host_install: NOT_RUN`); interactive vendor cloud uploads require authenticated host UI sessions. | `antigravity` host verified locally (`IN_SYNC`); `opencode v2.4.5` CLI live MCP connected (`✓ sirag connected`); others explicitly `NOT_RUN`. |
| Independent human expert adjudication (`HUMAN_GOLD`, `EXPERT_REVIEWED`) | `BLOCKED_HUMAN` | Requires domain geographer & Arabic linguist review outside automated CI (`0` claimed human Gold records). | Enforced by `overclaim_lint.py --strict-critical`. |

---

## 7. Final Commit & Live GitHub Actions Verification

- **Baseline SHA:** `74955c8031c3116b2df7f80963306c3a667e7b14`
- **Intermediate Remediation Commits Caught & Fixed by the New `windows-offline` Gate:**
  - `6c854c229ee1c1b474d690d9302e6279372aa845` ([Run `#324`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48637679825)): 4/4 Linux jobs PASS; new `windows-offline` job caught Windows 8.3 `RUNNER~1` short-path rejection in `scripts/v10_local_policy.py` (fixed in `1d76426`).
  - `1d764268f755d05163d124ebaabbbaca57509cfb` ([Run `#325`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48638921530)): 4/4 Linux jobs PASS + `windows-offline` Node tests PASS; caught `UnicodeEncodeError` (`cp1252` stdout) when `scripts/overclaim_lint.py` printed Arabic warning tokens on Windows console (fixed in `882eb03` via UTF-8 `sys.stdout`/`sys.stderr` reconfiguration + `cp1252` regression check in `test_r07`).
  - `882eb035ee6ac6d1f54edcac3470dfa0456949ec` ([Run `#326`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48639886349)): 4/4 Linux jobs PASS + `windows-offline` workflow/Node/index/overclaim gates PASS; caught US-English Windows (`cp1252`) locale `encoding="utf-8"` omissions in tests and CLI stdio (fixed in `e712e71`).
  - `e712e71313f5fc18a50249f36128222b1e02d912` ([Run `#327`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48641879802)): 4/4 Linux jobs PASS + `windows-offline` failed on sole remaining Windows 8.3 `cache_root` mismatch; added exact failure annotation telemetry in `1c16b3f`.
  - `1c16b3f237184d1a265c496387484ca3139a2283` ([Run `#328`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48643435487)): 4/4 Linux jobs PASS + 352/353 Windows Python tests PASS; exact failure annotation pinpointed the sole remaining Windows 8.3 short-path (`RUNNER~1`) mismatch in `scripts/external_resource_registry.py::register_resource()` where explicit `cache_root` was compared unresolved against `target.resolve()`. Fixed in `1a2fb8e` by resolving `cache_root` consistently and locked in `test_r07`.
- **Local Full-Suite Evidence (Windows `clean-win-full-venv` with Desktop GIS + Word COM + 8.3 TEMP + cp1252 repro):** `464/464` Node PASS (including under 8.3 short `TEMP`), `352/353` Python PASS + `1` documented Windows `libraqm` skip, `18/18` GeoLex PASS, `18/18` archives PASS, `10/10` tracked sync PASS, `0` critical lint violations.
- **Verified Remediation Code SHA:** `1a2fb8e7ad4bc474e83023f5079bd742351b9e8b`
- **Live GitHub Actions Run on `1a2fb8e7ad4bc474e83023f5079bd742351b9e8b` (`main`):**
  - [`SIRAG offline validation` Run `#329` (`48644341910`)](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48644341910): **`conclusion: success` (`5/5` jobs PASS)**
    - `offline` (`ubuntu-latest`): **PASS**
    - `windows-offline` (`windows-latest`): **PASS**
    - `tracked-package-sync` (`ubuntu-latest`): **PASS**
    - `native-fixtures` (`ubuntu-latest`): **PASS**
    - `academic-render` (`ubuntu-latest`): **PASS**
  - [`pages build and deployment` Run `#86` (`48644340062`)](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48644340062): **`conclusion: success`**

---

## 8. Phase 14 (`P14` & `P14b`) CI/CD Reconciliation, Live Desktop Evidence & Updated Inventory

### 8.1 Forensic 66 vs. 67 Historical CI Failure Reconciliation (`P14-CI-01`)
- Full paginated audit of all `419` GitHub Actions runs (`351` success, `67` failure, `1` cancelled run `#253` id `47160312172`) resolved the exact `66` vs. `67` discrepancy.
- Root cause: `GET /actions/runs?status=failure` returns `66` because it excludes early zero-job YAML-parse failure **Run `#88` (`id: 46431056847`, workflow `.github/workflows/validate.yml`, SHA `34bb1e6`, `2026-11-30T13:42:07Z`)**, whereas full paginated inspection across all runs counts all `67` failures (`62` in the pre-audit 403-run window + `5` Windows-onboarding runs `#324..#328`). Full machine-readable evidence is recorded in `execution/P14/ci_reconciliation.json`.
- Python skip parity (`F-15`): Local Windows Python `3.14.7` (with full optional GIS/document packages) records `20` documented skips vs. `75` skips on GitHub `offline` / `windows-offline` minimal `requirements-core-ci.txt` runners (Python `3.13`), while `native-fixtures` executes library fixtures with `0` unexpected skips.

### 8.2 Phase 14 Live Desktop, OCR, Arabic Map & Governance Verification (`P14-CI-02..05`)
- **Unified Governance (`F-10..F-14`):** Canonical 8-value `status_v14`, unified `E-T0..E-T5` ladder, `0` active `BLOCKED_HUMAN` blockers (`CONSOLIDATED_BLOCKERS_MASTER.json` `human_review_blockers == 0`), `owner_burden` critical guard in `scripts/overclaim_lint.py`, and **`0` warnings / `0` criticals** under `overclaim_lint.py execution reports --strict --strict-critical`.
- **Windows Arabic RTL Choropleth (`P14-CI-02`):** Verified 300-DPI connected Arabic RTL backend (`scripts/arabic_choropleth_win.py`, `arabic_reshaper` + `python-bidi` + `Pillow`/`Tahoma`) -> `PASS` (`execution/P14/receipt_p14_ci02_win_arabic_map.json`), while continuing to report Pillow `libraqm` honestly as `SKIPPED_NO_LIBRAQM_ON_WINDOWS_WHEEL`.
- **Live Microsoft Word 16.0 COM (`P14-CI-03`):** Verified P14 `annotated-full-copy` & `clean-revised-copy` DOCX->PDF roundtrip & PyMuPDF inspection -> `PASS` (`execution/P14/receipt_p14_ci03_word_com.json`).
- **Live Desktop GIS (`P14-CI-03`):** Verified `tests/test_phase18_22_gri_engines.py` -> **5/5 PASS** across `ArcGIS Pro 3.6.0`, `ArcMap 10.9.1`, `QGIS 4.2.3-Riga`, and Python Geo (`execution/P14/receipt_p14_ci03_gis_live.json`).
- **Live Multilingual Tesseract OCR (`P14-CI-04`):** `tesseract v5.4.0.20240606` verified on `eng` (`CER=0.0`), `fra` (`CER=0.0`), `ara` (`CER=0.0`), and `degraded_eng` (`CER=0.0185`) + SQLite FTS5 indexing (`4/4`) + OCR similarity overlap (`execution/P14/receipt_p14_ci04_ocr.json`).
- **Science & Compact Packaging (`AUD-06`, `AUD-07`, `F-09`, `F-13`):** PRISMA-27 κ improved `0.5107 -> 0.6067` (`>= 0.60`); ACR MERGE improved `12/25 -> 25/25` and Silver-300 `287/300 -> 300/300`; `SKILL.md` compacted `-74.43%` (61/61 skills, 10/10 rules); `docs/INDEX.md` catalogs all 83 docs with zero drift.
- **6-Layer Host Matrix (`P14-CI-05`):** All 10 hosts mapped across `PACKAGE_VERIFIED`, `MCP_PROTOCOL_VERIFIED`, `INSTALL_VERIFIED`, `TOOL_CALL_VERIFIED`, `INTERACTIVE_LLM_E2E_VERIFIED`, and `PRODUCT_VERIFIED` in `execution/P14/host_verification_matrix.json`.

### 8.3 Phase 14 Canonical Archive Inventory (`41` MCP Tools, `18` Built / `10` Tracked)

| Archive | Entries | SHA-256 |
| --- | --- | --- |
| `sirag-antigravity-dev.zip` | 3 | `c83fce2f753af7550cf021a68b3fc7ab70e9918555b0b5be444134328f695afd` |
| `sirag-antigravity-plugin-dev.zip` | 1126 | `392d8fc1ad40d8f9affeaa0c759de77e60e8ecb8038704e55ec94795cd6afcb8` |
| `sirag-chatgpt-dev.zip` | 2 | `53fb570cd78dd1392b620410ece3f33e79d90e5ebfb0692a3014432d6eeca8f6` |
| `sirag-claude-ai-dev.zip` | 2 | `53fb570cd78dd1392b620410ece3f33e79d90e5ebfb0692a3014432d6eeca8f6` |
| `sirag-claude-code-dev.zip` | 2 | `aedec19f886f6db7491560eba96fa70941d860480d6cb0f422c448265136725c` |
| `sirag-claude-code-plugin-dev.zip` | 1127 | `3651199f9907d2662ccb6120e44ab77d13911e638469957d3a31b3cbb27786f3` |
| `sirag-codex-dev.zip` | 2 | `e1345e54986792b7ddbdcf7fcaa09b231af8fff65ae4216e71b426dcb0356ba6` |
| `sirag-codex-plugin-dev.zip` | 1125 | `056501a8beba7be399c43e21063264c52b48660419d778a38403c985d79ec40c` |
| `sirag-cursor-dev.zip` | 2 | `2c5925c2e4d69f971a225dd2eaf42411c228916bfafd4a324ab2498b76c5d86b` |
| `sirag-cursor-plugin-dev.zip` | 1125 | `ca6c7f9425667d37f3ae3c1348f388039783d0649e6e7347eb683d124792c459` |
| `sirag-framework-dev.zip` | 1119 | `e15a2dbf0fa46a8ff84a5e0275b05bc1b6f3b49cc8976c2ad4498285e2ff9959` |
| `sirag-gemini-cli-dev.zip` | 2 | `413cbe2a2ba867abb8622844b865db810f929d3be268d22556475d6d85845fc5` |
| `sirag-gemini-cli-plugin-dev.zip` | 1124 | `0bd5fc2536bd7ab65591eb178a921135645f2a3e3ceb01d657ee4beaf568c6d3` |
| `sirag-github-copilot-dev.zip` | 2 | `46fe95b46da9dd869c706fb39d33f5e4a100cd2dd565f5d38b7011088eca2e59` |
| `sirag-github-copilot-plugin-dev.zip` | 1125 | `06d7f3bbe4666f3242a63e1ced6ba9ccb95177a5b4e9611d018a21f29a62c919` |
| `sirag-opencode-dev.zip` | 2 | `606edebdcd38e39d4381a01b539d69fdecee91cd2cd65687717a4ef05d8ef0b6` |
| `sirag-portable-dev.zip` | 2 | `53fb570cd78dd1392b620410ece3f33e79d90e5ebfb0692a3014432d6eeca8f6` |
| `sirag-standalone-dev.zip` | 2 | `53fb570cd78dd1392b620410ece3f33e79d90e5ebfb0692a3014432d6eeca8f6` |

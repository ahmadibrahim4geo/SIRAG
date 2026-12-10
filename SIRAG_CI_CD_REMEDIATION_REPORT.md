# SIRAG — CI/CD Failure Remediation & Regression Audit Report

**Repository:** `https://github.com/ahmadibrahim4geo/SIRAG`  
**Branch:** `main`  
**Baseline SHA (recorded before remediation):** `74955c8031c3116b2df7f80963306c3a667e7b14`  
**Audit Date:** `2026-12-10`  
**Latest Verified Green Pre-Audit Run:** [`#323` (`48586841859`)](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48586841859) on `74955c8031c3116b2df7f80963306c3a667e7b14`  
**Remediation Code SHA (verified 5/5 GREEN on GitHub Actions):** `1a2fb8e7ad4bc474e83023f5079bd742351b9e8b`  
**Verified Green CI Run (Linux + Windows, 5/5 jobs):** [`#329` (`48644341910`)](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48644341910) · Pages Deploy [`#86` (`48644340062`)](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48644340062)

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
   - **Published documentation & bundle manifest sync:** Registered `scripts/check_workflows.py` in [`plugins/full-bundle-files.json`](plugins/full-bundle-files.json) (`1,103` framework entries) and synchronized [`README.md`](README.md), [`README.ar.md`](README.ar.md), and [`index.html`](index.html) to reflect `464` Node tests, `353` Python tests, and `5/5` CI jobs (Linux + Windows).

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

## 3. Audit of All 48 Additional Historical Failed Runs (`#235` down to `#8`)

All 62 failed runs out of 403 total GitHub Actions runs were inventoried and grouped by recurring root cause:

| Historical Failure Cluster | Failed Run Numbers (Count) | Representative Failed Step(s) | Recurring Root Cause | Permanent Regression Guard |
| --- | --- | --- | --- | --- |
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
| **10. Desktop hosts: ArcMap, QGIS, Word COM, ArcGIS Pro** | Live Windows execution (`run_native_tests.py` without deferral + `geospatial_capabilities.probe_all_geospatial_engines`) | **ArcMap 10.9.1** (`Python 2.7.18`, `ArcInfo`): `INITIALIZED` + live `arcpy.Buffer_analysis` PASS. **QGIS 4.2.3** (`Belém do Pará`): `INITIALIZED` + live `.qgz` & 300-DPI PrintLayout PASS. **Microsoft Word 16.0 COM**: `2/2` live tests PASS (`test_word_refreshes_repaired_index_after_pagination_changes` + `test_microsoft_word_com_opens_and_exports_diacritized_docx`). **ArcGIS Pro**: `TIMED_OUT` within 15s isolation probe, honestly reported as `BLOCKED`/`TIMED_OUT` (`test_02_capability_probe_and_isolated_pro_honesty` PASS). | **PARTIAL (3/4 live PASS, ArcGIS Pro BLOCKED/TIMED_OUT honestly disclosed)** |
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

### 5.2 Development Framework & Native MCP Plugin Archives (8 Built Archives)

| Archive | Entries | SHA-256 | Fresh Build Verification |
| --- | --- | --- | --- |
| `sirag-standalone-dev.zip` | 2 | `0cb11f55f180213404c572d48d72b05a5ae27a9708b82506b705492dc6d08eda` | `PASS_ISOLATED_STRUCTURE_AND_CORE_FIXTURE` |
| `sirag-framework-dev.zip` | 1103 | `53fbcc885d3bfc88a51165f0fe7a797c44fd0541b0cb25244c1b9a6afb1f1850` | `PASS_ISOLATED_STRUCTURE_AND_CORE_FIXTURE` |
| `sirag-codex-plugin-dev.zip` | 1109 | `7f8004845dca58b92fe1637bd605f05b75178888649a33681ce87c781756ad6c` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |
| `sirag-github-copilot-plugin-dev.zip` | 1109 | `0b969e9e34866c6218cbae1922611217f2042e1a7d0ad73eca5c88908d8e94cd` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |
| `sirag-claude-code-plugin-dev.zip` | 1111 | `73a7b7195cdcd2e5d0558d2a77f30fb9c2d252e41cc154b346fdcb0cd1ec8b7d` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |
| `sirag-cursor-plugin-dev.zip` | 1109 | `5c659aefc61099f7635830673aa6d7371080b3ea5348183f0a86c9ee6afc6610` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |
| `sirag-antigravity-plugin-dev.zip` | 1110 | `3045c07e3c8801e0057eb3a782b717dc149f4c4ea67c6e9b730a055b35665bd6` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |
| `sirag-gemini-cli-plugin-dev.zip` | 1108 | `fb88c460547b04a5031256d1121484ee4a2f33c99c10de2e9ecd66b16d07ba4a` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (39 tools) |

---

## 6. Documented Skips, Blocked Environments & Human-Review Boundaries

| Item | Status | Documented Technical / Governance Reason | Where Covered |
| --- | --- | --- | --- |
| `test_map_native.NativeMapTest.test_arabic_choropleth_png` on Windows | `SKIPPED` on Windows / **`PASS` on Linux CI** | Standard Windows Pillow wheel lacks `libraqm` (`HarfBuzz` + `FriBidi`) needed for Pillow RTL Arabic shaping. | Executes & passes unconditionally in `native-fixtures` (`ubuntu-latest`). |
| Desktop GIS (`ArcMap`, `QGIS`, `ArcGIS Pro`) & `Word 16.0 COM` on GitHub Runners | `NOT_RUN` on cloud runners / **Live Windows Verified** | GitHub-hosted Ubuntu & Windows runners do not ship licensed Esri ArcGIS or Microsoft Office Word COM. | Deferred explicitly via `SIRAG_VALIDATION_DEFER_DESKTOP_GIS=1` & `SIRAG_VALIDATION_DEFER_WORD_COM=1` in cloud CI; executed live on local Windows workstation (`ArcMap 10.9.1`, `QGIS 4.2.3`, `Word 16.0 COM` PASS). |
| `ArcGIS Pro` (`arcgispro-py3`) live geoprocessing on local workstation | `BLOCKED` (`TIMED_OUT` in 15s isolation probe) | `arcgispro-py3` timed out during `arcpy` startup/license initialization; honestly disclosed by `arcgis_pro_adapter.probe_pro_isolation` and never spoofed as `PASS`. | Requires active Esri Named User / Concurrent license sign-in in ArcGIS Pro UI. |
| External host interactive UI installations (Claude.ai, ChatGPT, Codex, Cursor, Gemini CLI, GitHub Copilot) | `NOT_RUN` | Automated CI verifies isolated ZIP structure and stdio MCP runtime only (`host_install: NOT_RUN`); interactive vendor cloud uploads require authenticated host UI sessions. | `antigravity` host verified locally; `opencode` CLI layout verified; others explicitly `NOT_RUN`. |
| Independent human expert adjudication (`HUMAN_GOLD`, `EXPERT_REVIEWED`) | `BLOCKED_HUMAN` | Requires domain geographer & Arabic linguist review outside automated CI (`0` claimed human Gold records). | Enforced by `overclaim_lint.py --strict-critical`. |

---

## 7. Final Commit & Live GitHub Actions Verification

- **Baseline SHA:** `74955c8031c3116b2df7f80963306c3a667e7b14`
- **Intermediate Remediation Commits Caught & Fixed by the New `windows-offline` Gate:**
  - `6c854c229ee1c1b474d690d9302e6279372aa845` ([Run `#324`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48637679825)): 4/4 Linux jobs PASS; new `windows-offline` job caught Windows 8.3 `RUNNER~1` short-path rejection in `scripts/v10_local_policy.py` (fixed in `1d76426`).
  - `1d764268f755d05163d124ebaabbbaca57509cfb` ([Run `#325`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48638921530)): 4/4 Linux jobs PASS + `windows-offline` Node tests PASS; caught `UnicodeEncodeError` (`cp1252` stdout) when `scripts/overclaim_lint.py` printed Arabic warning tokens on Windows console (fixed in `882eb03` via UTF-8 `sys.stdout`/`sys.stderr` reconfiguration + `cp1252` regression check in `test_r07`).
  - `882eb035ee6ac6d1f54edcac3470dfa0456949ec` ([Run `#326`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48639886349)): 4/4 Linux jobs PASS + `windows-offline` workflow/Node/index/overclaim gates PASS; caught US-English Windows (`cp1252`) locale `encoding="utf-8"` omissions in tests and CLI stdio (fixed in `e712e71`).
  - `1c16b3f237184d1a265c496387484ca3139a2283` ([Run `#328`](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48643435487)): 4/4 Linux jobs PASS + 352/353 Windows Python tests PASS; exact failure annotation pinpointed the sole remaining Windows 8.3 short-path (`RUNNER~1`) mismatch in `scripts/external_resource_registry.py::register_resource()` where explicit `cache_root` was compared unresolved against `target.resolve()`. Fixed by resolving `cache_root` consistently and locked in `test_r07`.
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

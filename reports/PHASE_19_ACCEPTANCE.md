# SIRAG V2.0 Phase 19 Acceptance Report — Pre-Publish Verification, CI Portability, Security Hygiene & Bundle Packaging

**Phase:** 19 (Pre-Publish QA, CI Portability, Security & Hygiene Scan, Release Commit Preparation)  
**Target Release:** `4.1.0` (`main`, baseline `bd9199e371dfdae833393bc7ef37b970c83e054d`)  
**Status:** `PASS` (local pre-publish verification passed; human certification tiers `E5` and `20,000` Independent Gold remain honestly marked `BLOCKED_HUMAN`; remote GitHub Actions CI & Pages audit follows in Phase 20)

## 1. Pre-Publish Fixes Applied
1. **CI `offline` Job Portability (`scripts/mgwr_engine.py`, `tests/test_phase12_native_gis_mgwr.py`):**
   - Moved `numpy` and `scipy.spatial.distance.cdist` imports inside functions in `scripts/mgwr_engine.py` (matching existing repository convention in `scripts/advanced_spatial.py`).
   - Added `@unittest.skipUnless(HAS_MGWR_DEPS, ...)` around `test_mgwr_backfitting_converges_and_improves_over_ols` so `.github/workflows/validate.yml` (`offline` job installing only `requirements-core-ci.txt`) skips cleanly without `ModuleNotFoundError`, while `native-fixtures` (`requirements-ci.txt` with `numpy`/`scipy`) executes the MGWR test cleanly with `0` unexpected skips.
2. **GitHub Actions Security Hardening (`.github/workflows/validate.yml`):**
   - Added `persist-credentials: false` to all `3` `actions/checkout` steps (`offline`, `native-fixtures`, `academic-render`), reducing `zizmor .github/workflows` findings from `3` `artipacked` medium warnings to `0` (`exit code 0`, `4` upstream hash-pin suppressions untouched).

## 2. Observed Pre-Publish Verification Evidence
| Gate / Command | Observed Result | Scope / Disclosure |
| :--- | :--- | :--- |
| `node scripts/run_node_tests.mjs` | `PASS` (`320/320`, `0` fail, `0` skipped) | Includes `120/120` NL routing accuracy and live `2,000`-task `SIRAG-Bench` `extractTaskContract` |
| `python -m unittest discover -s tests -p "test_*.py" -v` (`DEFER_DESKTOP_GIS=1`, `DEFER_WORD_COM=1`) | `PASS` (`264` tests run, `0` fail, `22` expected optional/deferred skips) | Default Windows Python 3.13 without full `requirements-ci.txt` Geo/ML stack; `0` unexpected skips in Phases `01–17` |
| `python -m unittest tests/test_phase04_arabic_docx.py tests/test_phase11_hydraulics.py tests/test_phase12_native_gis_mgwr.py tests/test_tr_dia_documents.py -v` (`DEFER_WORD_COM=0`) | `PASS` (`16/16` OK, `0` skips) | Real Microsoft Word COM export/readback, real `runswmm.exe` 5.2.4, MGWR backfitting, OMML equations |
| `arcgispro-py3\python.exe -m unittest tests/test_contracts.py tests/test_phase12_native_gis_mgwr.py -v` | `PASS` (`5/5` OK) | Real ArcGIS Pro Python 3 environment (`numpy`, `scipy`, `jsonschema`) |
| `python -B -m scripts.geolex.run_v4_diagnostics` | `PASS` (`18/18` suites, `0` fail; GeoLex `p50=30.02ms`, `p95=36.19ms`) | `218,079` historical `B0+B1` runs kept separate; `gold_status=BLOCKED_HUMAN` |
| `python scripts/quality_max_registry.py generate --verify --receipt reports/quality_max_receipt.json` | `PASS` (`42,000/42,000` unique deterministic cases, `0` duplicates, `0` cross-split leaks) | `Q08=2,000` (`10×200`), `Q15=4,000`; `independent_gold_status=BLOCKED_HUMAN`, `human_expert_e5_status=BLOCKED_HUMAN` |
| `python scripts/anti_stub_scan.py` | `PASS` (`362` Python files scanned, `0` stub findings) | Static AST + pattern scan across `scripts/` & `tests/` |
| `node scripts/acceptance_snapshot.mjs` | `TRACKING_INVENTORY_ONLY` (`1,020` structure entries, `0` missing paths, `101` matrix methods + `27` in `V2_METHOD_ACCEPTANCE_MATRIX.json`) | Excludes Phase 18–20 reports from package bundle checksum gates when intentional |
| `zizmor .github/workflows` | `PASS` (`0` findings; exit code `0`) | `.github/workflows/validate.yml` (`persist-credentials: false` on all 3 checkouts) |
| `gitleaks detect --no-banner` (Git commit history) | `PASS` (`268` commits scanned, `0` leaks found) | Clean Git history; `gitleaks dir .` flagged `7` items inside local gitignored `dist/sirag-cursor-native-8b70b6c/` browser cache only, `0` findings in tracked/untracked repository files |
| `osv-scanner scan -r .` | `INFORMATIONAL` (`Pillow==12.3.0` & transitive `certifi==2026.7.22` flagged in legacy CI lockfiles) | Left `Pillow==12.3.0` matched to tested local environment rather than upgrading CI blindly to untested major `13.0.0`; disclosed openly |
| Package rebuild & archive integrity (`--packages`, `--native`, `check_skill_archives.py`) | Executed & verified after final tracker edit | Re-run after final tracker edit prior to git commit/push |

## 3. Honest Capability & Human-Certification Boundaries
- **Installed & live-verified locally:** Python `3.13`, Node.js, Git, Microsoft Word (`WINWORD.EXE` COM), EPA SWMM `5.2.4` (`runswmm.exe`), QGIS `4.2.3`, ArcMap `10.8`, ArcGIS Pro `3.13.7` Python (`arcgispro-py3`), HEC-HMS `4.12` CLI detected.
- **Honestly absent on local workstation (no auto-install performed):** `mf6`, `flopy`, `phreeqc`, `RAQM` for Pillow, `soffice`, `tesseract`, `scikit-learn`, `xgboost`, `torch`, `paho-mqtt`.
- **Blocked pending independent human certification:** `20,000` Independent Gold benchmark set and all `128` method `E5` independent human field-evaluation statuses remain `BLOCKED_HUMAN`.

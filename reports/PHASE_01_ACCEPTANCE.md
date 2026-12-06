# Phase 01 Acceptance Report — Architecture, TaskContract, Capability Probes & Lazy Tiers

- **Phase:** `01` (المعمارية والموجه — Architecture & Router)
- **Date:** `2026-12-06`
- **Baseline SHA:** `bd9199e371dfdae833393bc7ef37b970c83e054d`
- **Phase Status:** **`PASS`**

---

## 1. Requirements → Evidence

| Requirement / Plan Ref | Implementation Artifact | Verification Test / Evidence | Status |
|---|---|---|---|
| §3.1 `TaskContract` extended fields (`input_language`, `output_language`, `review_type`, `domain`, `specialization`, `country_code`, `code_standard`, `compute_tier`, `compute_budget`, `risk_level`, `dialogue_depth`, `loaded_modules`, `excluded_modules`) | `core/scope-contracts/task-contract.schema.json`, `core/role-router/router.mjs` (`extractTaskContract`) | `tests/unit/phase01_architecture.test.mjs`, `tests/test_phase01_architecture.py` | `PASS` |
| §3.1 Selective loading & explicit exclusions across Arabic proofreading, French/foreign review, flood report translation, well report review, groundwater research (§7.6), groundwater modeling, spatial analysis, imagery classification, medical study review | `core/capability-discovery/select.mjs` (`selectModulesForIntent`), `core/role-router/router.mjs` | `tests/unit/phase01_architecture.test.mjs` (`TaskContract selective loading`) | `PASS` |
| §3.2 Compute Tiers (`T0`, `T1`, `T2`), optional extras (`core`, `documents`, `language-*`, `geolex`, `geo`, `geoai`, `eo`, `iot`, `hydrology`, `hydraulics`, `groundwater`, `native-*`, `mcp`, `dev-test`), `auto_install: false`, bounded timeouts/memory, manual fallback | `core/capability-discovery/extras.json`, `core/capability-discovery/select.mjs` (`evaluateComputeTier`) | `tests/unit/phase01_architecture.test.mjs` | `PASS` |
| §3.2 Lazy capability probe without importing heavy packages (`importlib.util.find_spec`) + binary detection (`runswmm`, `HEC-HMS`, `HEC-RAS`, `qgis`, `mf6`, `phreeqc`, fonts, SQLite FTS5) | `scripts/capability_probe.py` | `python scripts/capability_probe.py` & `test_capability_probe_is_lazy_and_never_imports_heavy_libs` | `PASS` |
| §3.2 Offline T0 execution without loading GIS/GeoAI/MODFLOW | `scripts/arabic_proofread.py` + isolated subprocess check | `test_t0_text_proofreading_runs_offline_without_gis_or_geoai` (`heavy == []`) | `PASS` |

---

## 2. Commands & Measured Counts

- `node --test tests/unit/phase01_architecture.test.mjs`: `2 / 2 PASS`
- `node scripts/run_node_tests.mjs`: `305 / 305 PASS` (`0` fail, `0` skip)
- `python -m unittest tests/test_phase01_architecture.py -v`: `3 / 3 PASS`
- `python scripts/capability_probe.py`: `auto_install: false`, `elevated_privileges: false`, `lazy_probe_only: true`; SQLite FTS5 `true`; Arabic fonts found (`Amiri-Regular.ttf`, `arial.ttf`, `tahoma.ttf`); `runswmm.exe`, `HEC-HMS.exe`, `Ras.exe` discovered; `mf6`, `phreeqc`, `flopy`, `torch`, `sklearn`, `xgboost`, `xarray`, `zarr`, `jsonschema` accurately marked unavailable with explicit `manual_fallback`.
- `python scripts/anti_stub_scan.py`: `PASS`, `340` files scanned, `0` findings.

---

## 3. Risks, Limits & Next Gate

- `capability_probe.py` uses lazy metadata/binary checks only; actual native execution of optional engines (`QGIS`, `SWMM`, `HEC-HMS`, `HEC-RAS`) is separately tested in Phases 10–12.
- `plugins/full-bundle-files.json` will be updated in Phase 18 (or verified prior to bundle rebuild) to include `core/capability-discovery/extras.json` and `scripts/capability_probe.py`.
- **Exit Gate:** All Phase 01 acceptance checks passed with zero regressions. Proceed to **Phase 02 (Quality Architecture)**.

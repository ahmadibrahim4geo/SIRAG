# PH-00: Translation & Arabic Diacritization Inventory and Baseline

- **Date:** 2026-12-04
- **Baseline Git HEAD:** `c5d7fd4` (`Release SIRAG v4.1 Stage 2 Plugins & Multi-Platform Bundles (0.9.0-rc)`) on branch `main` tracking `origin/main`
- **Working Tree at Start:** `80` modified tracked files and `6` untracked files from ongoing V4.1 reaudit (`reports/V41_IMPLEMENTATION_REAUDIT.ar.md`, `reports/V41_REQUIREMENT_CROSSWALK.ar.md`, `reports/V41_REFERENCE_LIBRARY_CONTINUATION.ar.md`, `knowledge/arabic-academic/model-bank/research-model-{index,readings}.json`, `tests/scenarios/examiner_60.test.mjs`). Preserved per owner decision `A2`.
- **Plan Reference Status:** `SIRAG_TRANSLATION_ENGINE_PLAN_v1.md` was NOT found in `D:\My Software\Skills\`, `d:\My Software\Skills\SIRAG\`, or Git history. Present governing documents: `docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md`, `D:\My Software\Skills\SIRAH_MASTER_DEVELOPMENT_PLAN_v2_0.md`, `D:\My Software\Skills\SIRAG_MASTER_INTEGRATED_DEVELOPMENT_PLAN_v4.0.md`, `D:\My Software\Skills\SIRAG_MASTER_INTEGRATED_DEVELOPMENT_PLAN_v4.1.md`, 6 addenda in `docs/`, and `D:\My Software\Skills\SIRAG_TRANSLATION_AND_ARABIC_DIACRITIZATION_MASTER_ADDENDUM_v1.0.md`. Per owner decision `A1`, `TR1–TR10` are transparently reconstructed from the Master Addendum §2/§3 and existing `skills/academic-translation/SKILL.md`.

## Owner Decisions Recorded (`2026-12-04`)

1. **A1 (Plan & Scale Scope):** Implement full TR and DIA engines; reconstruct `TR1–TR10` explicitly from the addendum; execute **B0 & B1** locally while keeping **B4/B5** scale architecture ready without running millions of cases locally; classify human-reviewed **Gold** (`20,000 + 20,000`), `human_eval`, and **T3** languages honestly as `BLOCKED` until human specialists/approved corpora exist.
2. **A2 (Git State, N6 Fix, Skill Count):** Preserve all useful uncommitted V4.1 changes, repair the baseline `Phase 15 N6` offline-determinism mismatch in `tests/benchmarks/phase15_citations_60.test.mjs`, and add a standalone 61st specialist skill `skills/arabic-diacritization/SKILL.md` (`Mode DIA` / `arabic-diacritization`) while updating `scripts/build_skill_bundle.py`, docs, and tests cleanly.
3. **A3 (Network, Word COM, Local Host Tools):** Allow read-only public web verification of §7 resources & licenses (no private data transmitted, no mandatory paid services or large weight downloads); verify DOCX/Arabic diacritization via local **Microsoft Word 16 COM**; mark absent `LibreOffice`, `Tesseract OCR`, and uninstalled external host CLIs as `NOT_RUN` alongside `--native` isolated MCP archive verification.

## Baseline Suite Measurements

- **Node (`node scripts/run_node_tests.mjs` on Node v26.7.0):** `285` tests — `284` passed, `1` failed (`tests/benchmarks/phase15_citations_60.test.mjs:52`, `Phase 15 N6`, fixed immediately in PH-00 because `citation_integrity.mjs` added DataCite fallback without mock `fetcher` in the test).
- **Python (`python -B -m unittest` on Python 3.14.7):** `48` non-GRI test files all passed (`14` skipped for optional OS/symlink/dependency gates); `TestPhases20To22OfflinePlan` (`3/3`) passed; live `TestPhases20To22GRI` excluded in fast pass due to known `ArcGIS Pro` probe timeout.
- **Anti-Stub Scan (`scripts/anti_stub_scan.py`):** `PASS` (`241` files scanned, `0` findings).
- **Workspace Sync (`scripts/install_local_skill.py --target workspace --check`):** `IN_SYNC`.
- **Host Tools Detected:** Python `3.14.7`, Node `v26.7.0`, `git.exe` (GitHub Desktop `3.7.1`), Microsoft Word 16 (`WINWORD.EXE` present), `pyarrow 26.0.1`, `python-docx 1.2.0`, `lxml 6.1.3`, `pymupdf 1.28.2`, `pdfplumber 0.11.10`, `openpyxl 3.1.5`, `scipy 1.18.1`, `defusedxml 0.7.1`, `pydantic 2.14.4`. Absent: `soffice.exe` (LibreOffice), `tesseract.exe`, `win32com`, `pyarabic`, `mishkal`, `camel_tools`, `sacrebleu`, external host CLIs on PATH (`agy`, `codex`, `claude`, `gemini`, `copilot`, `opencode`, `cursor`).

## PH-00 Capability Crosswalk (`Existing / Extend / Missing / Conflict / Deferred`)

| Area | Current State | Disposition | Target Path / Resolution |
|---|---|---|---|
| Base Translation Plan `SIRAG_TRANSLATION_ENGINE_PLAN_v1.md` | Not found on disk or Git | **MISSING / RECONSTRUCT** | Document absence; reconstruct `TR1–TR10` explicitly + add `TR11–TR20` |
| `skills/academic-translation/SKILL.md` | Minimal 28-line skill (`0.2.0-dev`) | **EXTEND** | Expand to full S0–S8, L0–L3, T1–T3, TR1–TR20, S1b/S6b DIA integration |
| `skills/arabic-diacritization/SKILL.md` (`Mode DIA`) | Missing | **MISSING -> ADD (61st skill)** | Create standalone skill + register in `router.mjs` & `build_skill_bundle.py` (`61`) |
| `scripts/multilingual.mjs` (`translationCheck`, `localeContract`) | Basic token parity & locale check | **EXTEND** | Preserve backward compatibility; add contextual numeric/unit/entity helpers & bridge |
| `scripts/translation/` | Directory absent | **MISSING -> ADD** | `glossary.py`, `translation_memory.py`, `claim_and_numbers.py`, `pipeline.py`, `evaluator.py`, `doc_pipeline.py` |
| `scripts/diacritization/` | Directory absent (`extraction-ledger` has `EXTR-44/45` only) | **MISSING -> ADD** | `unicode_contract.py`, `protected_spans.py`, `morph_syntax_analyzer.py`, `selective_engine.py`, `operations.py`, `reviewer.py`, `evaluator.py`, `doc_adapter.py`, `cli.py` |
| `scripts/benchmark/` (`sirag_bench`) | Directory absent | **MISSING -> ADD** | `cli.py`, `generators.py`, `runner.py`, `metrics.py`, `manifest.py` + `benchmarks/` |
| `core/role-router/router.mjs` | 29 modes (`Mode D` = Data/GIS Role `D`) | **CONFLICT RESOLVED -> EXTEND** | Keep Role `D` for GIS; add `arabic-diacritization` (`Mode DIA` / `intent=diacritization`) + `«ترجم واضبط»` compound routing + distinguish `«شكل الخريطة»` vs `«شكّل النص»` |
| `core/contracts/` vs `schemas/` | `core/contracts/` already holds JSON 2020-12 schemas | **EXTEND EXISTING** | Place new TR, DIA, Glossary & Benchmark schemas inside `core/contracts/` (avoid parallel `schemas/`) |
| `scripts/arabic_proofread.py`, `unified_docx_review.py`, `cross_run_review.py`, `docx_review.py` | Working OOXML & span-level editing (`PROTECT` regex, `safe_members`, SHA-256) | **EXTEND / REUSE** | Reuse `safe_members`, `load_main`, `digest`, `PROTECT` guards in DIA & TR DOCX adapters |
| `scripts/sirag_mcp.mjs` & `operation_registry.mjs` | 23 MCP tools + JSON CLI ops | **EXTEND** | Add `sirag_diacritize_arabic`, `sirag_translate_audit`, `sirag_translation_memory`, `sirag_benchmark_status` + CLI ops |
| `knowledge/arabic-academic/` & `knowledge/terminology/` | 196 sources, 76 rhetoric functions, 309 phrases, `geographic-ar-en.csv` (294 entries), `EXTR-44/45` | **EXTEND / INTEGRATE** | Link to `knowledge/arabic/diacritization/` & `knowledge/translation/packs/`; share `source-registry.json` without duplicate rules |
| `README.md`, `README.ar.md` | Up to V4.1 (`0.9.0-rc`), lacks TR & DIA sections & benchmark tables | **EXTEND (PH-11)** | Improve after core & benchmarks pass, keeping approved banner & identity |
| `index.html` & Markdown Index | `index.html` is live GitHub Pages UI (stale `v0.4.0-dev` / `17 MCP tools` badges); no `DIA` or `TR` workbench | **EXTEND (PH-11)** | Update badges, add TR & DIA D0–D5 presets/demos, real Benchmark status, RTL/LTR a11y + sync Markdown index `docs/KNOWLEDGE_INDEX.md` |
| `plugins/` & `scripts/build_skill_bundle.py` | 10 platform bundles + 6 `--native` MCP archives; hardcodes `60` skills | **EXTEND (PH-12)** | Update after README & Index: `61` skills, new MCP tools, rebuild & run `--native` smoke tests |
| Gold Corpora (`20k+20k`), `human_eval`, `T3` | No human Arabic/foreign linguists or Gold corpora on disk | **DEFERRED / BLOCKED** | Marked `BLOCKED` honestly per `A1`; run `B0/B1` synthetic & verified fixtures only |

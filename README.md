<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.png" alt="سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي | SIRAG" width="100%">
</p>

# SIRAG | سِرَاج

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

Open-source research, Arabic/English academic review, **Scientific Translation (`TR`)**, **Arabic Diacritization (`DIA`)**, and Geospatial Research Intelligence framework (`0.9.0-rc`, MIT). Combines **61 specialist skills/modes**, **101 method cards**, **51 task recipes** (`14` core + `20` translation + `17` Arabic diacritization), **27 local MCP tools**, and verified Python/Node engines across roles **R** (Review), **P** (Plan/Produce), **S** (Supervision), **D** (Data/GIS Execution), **A** (Advisor), and **E** (Examiner).

[العربية](README.ar.md) · [Knowledge Index](docs/KNOWLEDGE_INDEX.md) · [How to use](docs/HOW_TO_USE.md) · [Install guide](plugins/INSTALL_EN.md) · [Compatibility matrix](docs/PLATFORM_COMPATIBILITY.md) · [Limitations](docs/LIMITATIONS.md) · [Web workbench](index.html) · [Acceptance Matrix](reports/TRANSLATION_DIACRITIZATION_ACCEPTANCE_MATRIX.md)

## Quick Start & Direct Local Execution (No Plugin Required)

SIRAG works directly from `skills/` or the repository root without paid APIs or mandatory external plugins (plugins below are optional convenience wrappers):

```sh
python scripts/install_local_skill.py --target workspace --force
python scripts/install_local_skill.py --target workspace --check
node scripts/run_node_tests.mjs
python -m unittest discover -s tests -p "test_*.py" -v
python -m scripts.diacritization.cli --op ADD --mode D1 --text "يعد البعد المكاني مؤشرا رئيسيا."
python -m scripts.translation.cli --source "Rainfall was 12.5 km²." --target "بلغ الحوض 12.5 km²." --direction en-ar
python scripts/sirag_bench.py inventory --manifest benchmarks/manifests/b0_manifest.json
python scripts/anti_stub_scan.py
```

Invoke `/sirag` in Antigravity, Claude Code, Cursor, or Copilot; `$sirag` in Codex CLI; or `@sirag` in OpenCode v2. Use `[Mode: Guided]` for two-way interactive planning (`<= 2` questions/round), `[Mode: Quick]` for fast bounded tasks, `[Mode: Expert]` for theses/GIS/DOCX verification, `Mode DIA` for Arabic vocalization, or `Delegated` (`فوّضتك`) to log assumptions with hard stop gates.

## Scientific Translation Engine (`TR`)

SIRAG validates academic & geospatial translation across `S0→S1→S1b(DIA)→S2→S3→S3b→S4(RV)→S5(RW)→S6(PR)→S6b(DIA)→S7(FV)→S8` ([details](docs/TRANSLATION_ENGINE.md), [limits](docs/TRANSLATION_LIMITS.md)):
- **Supported Directions & Assurance Levels:** `T1` (`AR↔EN`) and `T2` (`AR↔FR/ES/DE/RU/ZH`, no hidden English pivot) support deterministic `L0–L3` auditing (labeled `L3 = Ready for final human review`, never automatic certification); `T3` (`AR↔TR/FA/UR/JA/PT`) is experimental and strictly capped at `L0–L1`.
- **Scientific Safeguards:** Contextual entity–value–unit pairing (catches swapped values like Cairo vs Luxor even when number totals match), claim-strength guard (`associated with` ≠ causal), negation & statistical significance parity, morphological inflection tolerance on locked glossaries (`knowledge/translation/shared_glossary.json`), `defusedxml` TMX/XLIFF project isolation, and distinct MQM scoring (`SIRAG-MQM-derived-1-5-10` vs `MQM-0-1-5-25`, CJK character denominator on `zh`).
- **Recipes (`TR01–TR20`):** `workflows/recipes/translation/README.md` (`TR01–TR10` transparently reconstructed from the Addendum & `skills/academic-translation/SKILL.md` because `SIRAG_TRANSLATION_ENGINE_PLAN_v1.md` is absent; `TR11–TR20` new selective/compare/TM/GIS/long-context workflows).

## Arabic Diacritization Engine (`DIA / سِرَاج ضَبْط`)

Accessible both standalone (`skills/arabic-diacritization/SKILL.md` / `Mode DIA` / `sirag_diacritize_arabic`) and inside translation (`S1b`, `S6b`), writing, proofreading, and GIS labeling ([details](docs/ARABIC_DIACRITIZATION.md), [limits](docs/DIACRITIZATION_LIMITS.md)):
- **Display Modes (`D0–D5`):** `D0` (preserve original), **`D1` (Smart Selective Default)** — minimal marks disambiguating meaning (`يعد البعد المكاني` → `يُعَدّ البُعْد المكاني`), `D2` (extended partial + verified scientific terms & gazetteer), `D3` (morphological internal stems & structural endings), `D4` (full connected vocalization with explicit partial flag on ambiguity), and `D5` (syntactic case endings preserving internal marks).
- **Nine Independent Operations:** `ADD`, `COMPLETE` (100% preservation of existing marks), `REVIEW` (11 §14.2 issue types), `CORRECT`, `REMOVE` (`all`/`keep_shadda`/`keep_tanwin`/`custom`), `COMPARE`, `EXPLAIN`, `PRONUNCIATION_GUIDE`, and `CUSTOM_SCOPE`.
- **Content Preservation & Abstention:** Restricts mutations to `U+064B..U+0652` outside protected spans (`EPSG`, `DOI`, URLs, `$math$`, code, `﴿...﴾`, literal `«...»`), leaves base letters (`أ/إ/آ/ا`, `ى/ي`, `ة/ه`, hamza) untouched, abstains on unverified local names (`NAME_UNVERIFIED`), and covers `19` core ambiguity seeds + `561` unique starter terms (`knowledge/arabic/diacritization/`).

## Benchmarks & Quality Gates (`B0–B5`) — Target vs. Executed vs. Gold

Full metrics, split policy, and SHA-256 hashes: [BENCHMARKS_AND_QUALITY.md](docs/BENCHMARKS_AND_QUALITY.md) & [Acceptance Matrix](reports/TRANSLATION_DIACRITIZATION_ACCEPTANCE_MATRIX.md).

| Stage / Suite | Target | Locally Generated & Executed | Passed / Failed | Gold / Review Status |
|---|---|---|---|---|
| **B0 Diagnostic (`smoke`)** | `79` diagnostic | **`79`** (`51` DIA + `28` TR) | **`79 / 0`** (`PASS`) | Diagnostic only (`NOT GOLD`) |
| **B0 Synthetic (`DIA` + `TR`)** | `18,000` (`9k + 9k`) | **`18,000`** (`dist/benchmarks/b0/`) | **`18,000 / 0`** (`PASS`) | Synthetic property invariants |
| **B1 Synthetic (`DIA` + `TR`)** | `200,000` (`100k + 100k`) | **`200,000`** (`dist/benchmarks/b1/` Parquet) | **`200,000 / 0`** (`PASS`, `< 23 MB` RAM) | Synthetic property invariants |
| **B4 Target (`Gold + Silver + Syn`)** | `2,240,000` (`1.12M` / track) | `0` (streaming generator ready; not run locally) | `NOT_RUN` (`B4`) | **`BLOCKED`** on `40,000` human Gold |
| **B5 Stress Target (Optional)** | `10,240,000+` | `0` (optional scale target) | `NOT_RUN` (`B5`) | Optional / **`BLOCKED`** Gold |
| **`gold_release` & `human_eval`** | `40,000` Gold | `0` human Gold records on disk | `0 / 0` | **`BLOCKED`** (requires human reviewers) |

## All 51 Task Recipes (`workflows/recipes/`)

| Suite | Count & Scope | Entry |
|---|---|---|
| Core V4.1 (`R1..R4`, `P1..P3`, `S1`, `E1..E4`, `G1..G2`) | `14` research, review, examiner, GIS & proposal workflows | [recipes](workflows/recipes/) |
| Scientific Translation (`TR01..TR20`) | `20` bilingual scientific, MQM, TM, & DIA-integrated recipes | [translation recipes](workflows/recipes/translation/README.md) |
| Arabic Diacritization (`DIA01..DIA17`) | `17` D0–D5, 9 ops, DOCX/XLSX/CSV, & disambiguation recipes | [DIA recipes](workflows/recipes/diacritization/README.md) |

## Observed Core Quality & Runtime Snapshot (`0.9.0-rc`)

- **Shared Knowledge & Arabic Holdout (Phase 10):** On `300` holdout items (`sha256: 1117b239...0727b2`), deterministic rules achieved `l1_precision: 1.0`, `l1_recall: 0.23`, `valid_false_alarm_rate: 0.0`, `protected_span_violations: 0`, and `geospatial_selection_accuracy: 1.0` (`20/20`).
- **Routing & Behavioral Scenarios (Phases 12 & 29 + Mode DIA):** `119/120` role accuracy, `117/120` mode accuracy, `39/39` GRI intent match, `41/42` cross-role scenarios, plus `Mode DIA` routing keeping `شكل الخريطة` on cartography and compound `TR→DIA` ordering.
- **Document Formatting & Word COM (`test_tr_dia_documents.py`):** **Microsoft Word 16 COM** (`WINWORD.EXE`) opened diacritized Arabic DOCX, exported PDF, and passed `pymupdf` readback (`PASS`); DOCX hyperlinks/equations/tables, CSV/XLSX formulas, and PDF scanned-OCR warnings verified (`LibreOffice soffice` and `Tesseract OCR` remain `NOT_RUN` — binaries absent).
- **Geospatial Research Intelligence (Phases 18–27):** Verified real buffer/layout/choropleth execution on **ArcMap 10.9.1** (`arcpy` 2.7), **QGIS 4.2.3-Belém do Pará**, and Python (`GeoPandas`/`PyMuPDF`); `ArcGIS Pro` (`arcgispro-py3`) timed out on host (`BLOCKED`).

## Security, Integrity & Licensing

Zero external network transmission during offline DIA/TR/benchmark execution; `defusedxml` blocks XXE/DTD on TMX/XLIFF/DOCX; confidential translation memories stay isolated by project; SHA-256 hashes preserve all inputs. Licensed under [MIT](LICENSE); third-party notices in [NOTICE.md](NOTICE.md). See [Platform Compatibility](docs/PLATFORM_COMPATIBILITY.md) and [Limitations](docs/LIMITATIONS.md) for host checks vs `NOT_RUN` environments.

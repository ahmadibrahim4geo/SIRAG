<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.png" alt="سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي | SIRAG" width="100%">
</p>

# SIRAG | سِرَاج

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

Open-source research, Arabic/English academic review, and Geospatial Research Intelligence framework (`0.9.0-rc`, MIT). Combines **60 specialist skills/modes**, **101 method cards**, **14 task recipes**, **23 local MCP tools**, and verified Python/Node engines across roles **R** (Review), **P** (Plan/Produce), **S** (Supervision), **D** (Data/GIS Execution), **A** (Advisor), and **E** (Examiner).

[العربية](README.ar.md) · [How to use](docs/HOW_TO_USE.md) · [Install guide](plugins/INSTALL_EN.md) · [Compatibility matrix](docs/PLATFORM_COMPATIBILITY.md) · [Limitations](docs/LIMITATIONS.md) · [Web workbench](index.html) · [Benchmark report](reports/BENCHMARK_REPORT.md)

## Quick Start & Direct Local Execution

```sh
python scripts/install_local_skill.py --target workspace --force
python scripts/install_local_skill.py --target workspace --check
node scripts/run_node_tests.mjs
python -m unittest discover -s tests -p 'test_*.py' -v
python scripts/anti_stub_scan.py
```

Invoke `/sirag` in Antigravity, Claude Code, Cursor, or Copilot; `$sirag` in Codex CLI; or `@sirag` in OpenCode v2. Use `[Mode: Guided]` for two-way interactive planning (`<= 2` questions/round), `[Mode: Quick]` for fast bounded tasks, `[Mode: Expert]` for theses/GIS/DOCX verification, or `Delegated` (`فوّضتك`) to log assumptions with hard stop gates.

## 14 Task Recipes (`workflows/recipes/`)

| ID | Focus | Recipe File |
|---|---|---|
| `R1..R4` | Full document review, language-only (`#C00000`/track), weak paragraphs (`WP-01..10`), revision check | [R1](workflows/recipes/R1-review-whole-document.md), [R2](workflows/recipes/R2-language-only.md), [R3](workflows/recipes/R3-weak-paragraphs.md), [R4](workflows/recipes/R4-revision-check.md) |
| `P1..P3` | Research proposal/charter, sourced technical report, data-to-figures | [P1](workflows/recipes/P1-research-proposal.md), [P2](workflows/recipes/P2-technical-report.md), [P3](workflows/recipes/P3-data-to-figures.md) |
| `S1` | Structured supervision & round-by-round progress log | [S1](workflows/recipes/S1-supervision-round.md) |
| `E1..E4` | Standalone Examiner critique (`R+E`), viva prep, reviewer rebuttal, defense brief | [E1](workflows/recipes/E1-standalone-examiner.md), [E2](workflows/recipes/E2-viva-prep.md), [E3](workflows/recipes/E3-reviewer-rebuttal.md), [E4](workflows/recipes/E4-defense-brief.md) |
| `G1..G2` | Folder locator map only (`MAP_ONLY`) and validated GIS DAG (`GRI-01..18`) | [G1](workflows/recipes/G1-map-only-from-folder.md), [G2](workflows/recipes/G2-spatial-analysis-dag.md) |

## Core Architecture & V4.1 Capabilities

| Path | Role |
|---|---|
| `AGENTS.md`, `SKILL.md`, `standalone/SKILL.md` | Agent policies, canonical workflow, portable instructions (`v0.9.0-rc`) |
| `core/behavior/`, `core/scope-contracts/`, `core/contracts/` | NL router (`classifyNaturalIntent`), `SessionCharter`, GRI research/visual schemas |
| `core/role-router/`, `workflows/recipes/` | Roles `R/P/S/D/A/E`, weak-paragraph detector, supervision `S`, Examiner `E` |
| `knowledge/arabic-academic/`, `knowledge/geospatial-research/`, `knowledge/academic-examiner/` | `76` rhetoric functions, `309` phrases, `160` error/counter pairs, `300`-item frozen holdout, `291` geo concepts, `30` map types, `20` palettes, `60` cartographic error rules, `101` method guides, examiner lenses |
| `adapters/geospatial/`, `scripts/` | ArcMap `10.9.1` (Py 2.7), QGIS `4.2.3` (PyQt6), Python Geo stack, `unified_docx_review.py`, `numeric_consistency.py` (SciPy + GRIM), `geospatial_delivery.py`, `23` MCP tools (`sirag_mcp.mjs`) |
| `plugins/`, `docs/`, `tests/`, `reports/` | 10 platform bundles, architecture/GRI guides, benchmarks, acceptance artifacts |

## Observed Quality & Runtime Snapshot (`0.9.0-rc`)

- **Shared Knowledge & Arabic Holdout (Phase 10):** On `300` holdout items (`sha256: 1117b239...0727b2`), deterministic rules achieved `l1_precision: 1.0`, `l1_recall: 0.23` (conservative closed-vocab baseline), `valid_false_alarm_rate: 0.0`, `protected_span_violations: 0`, and `geospatial_selection_accuracy: 1.0` (`20/20`).
- **Routing & Behavioral Scenarios (Phases 12 & 29):** `119/120` (`99.17%`) role accuracy, `117/120` (`97.50%`) mode accuracy, `39/39` (`100%`) GRI intent match across `ar`, `ar-EG`, `en`, `ar-en`; `41/42` (`97.62%`) on cross-role scenarios; `RECONCILED_R_PLUS_E` and viva defense safeguards verified.
- **Deterministic Numerics, Citations & Stress Benchmarks (Phases 14, 15, 25, 30):** `64/64` SciPy/GRIM statistical checks; `60`-ref citation integrity benchmark; `25/25` planted defects caught on a `202`-page synthetic thesis; `35` findings on a `50`-page thesis (`l1_precision: 1.0`, `l3_recall: 1.0`, `l3_precision: 1.0`, `unified_reconciled: 36`).
- **Geospatial Research Intelligence (Phases 18–27):** Real local buffer/layout/choropleth runs passed on **ArcMap 10.9.1** (`ArcInfo`, Python 2.7.18), **QGIS 4.2.3-Belém do Pará** (Qt6), and Python (`GeoPandas`/`PyMuPDF`), with zero-orphan manifests, shapefile sidecars, and Arabic DOCX+PDF asset verification.

## Honest Scope & Known Limits

1. **ArcGIS Pro & Headless Office:** `ArcGIS Pro` (`arcgispro-py3`) timed out on the local Windows host (`BLOCKED`), and native LibreOffice/Word COM rendering (`soffice: None`, `win32com: False`) remained `NOT_RUN` — see [LIMITATIONS.md](docs/LIMITATIONS.md) and [ARCGIS_DESKTOP_COMPATIBILITY.md](docs/ARCGIS_DESKTOP_COMPATIBILITY.md).
2. **Closed-Vocab Arabic Recall & Live Hosts:** Deterministic regex rules intentionally trade recall (`0.23`) for zero false alarms on clean prose (`0.0`); broad syntactic/semantic review requires the agent/model layer.
3. **Platform Plugin Verification:** Stage 2 package rebuilds and per-host checks are tracked cleanly in [PLATFORM_COMPATIBILITY.md](docs/PLATFORM_COMPATIBILITY.md).

## Security, Integrity & Licensing

No fabricated DOIs, citations, page numbers, statistics, CRS guesses, or mock runtime claims. Original files keep cryptographic SHA-256 verification. Licensed under [MIT](LICENSE); third-party notices in [NOTICE.md](NOTICE.md).

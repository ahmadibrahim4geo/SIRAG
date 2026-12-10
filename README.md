<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.webp" alt="SIRAG | سِرَاج" width="100%">
</p>

# SIRAG | سِرَاج

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

SIRAG is a bilingual research skill and local toolkit for source discovery, academic review, Arabic diacritization, scientific translation auditing, academic content rationalization (`ACR`), hydrology/groundwater/hydraulics analysis, GeoAI/EO, read-only IoT QC, and geospatial analysis. The **`v4.2.0-rc.1` release candidate** (`4.1.0` component manifests) includes **61 specialist skills**, **16 research board roles**, **128 tracked methods** (`101` baseline + `27` v2.0), **39 local MCP tools**, **30 geographic branch packs**, **12 ACR knowledge banks** (`600` seed records + `25` rules), and **20,263 GeoLex concepts** (`2,484` verified Arabic equivalents, `134` acronyms).

[العربية](README.ar.md) · [Web workbench](https://ahmadibrahim4geo.github.io/SIRAG/) · [Complete Usage Guide](https://ahmadibrahim4geo.github.io/SIRAG/guide.html) · [Release tag `v4.2.0-rc.1`](https://github.com/ahmadibrahim4geo/SIRAG/releases/tag/v4.2.0-rc.1) · [Standalone skill](standalone/SKILL.md) · [User guide](docs/USER_GUIDE_V4.md) · [Knowledge index](docs/KNOWLEDGE_INDEX.md)

## Get started

- **Use the web workbench.** Build a prompt, browse candidate data sources, and explore methods in Arabic or English. The page generates and copies prompts. File processing runs in your host or local toolkit.
- **Use the standalone skill.** Load [SKILL.md](standalone/SKILL.md) in a compatible host. The workflow uses the tools available in that host.
- **Run the local toolkit.** From a checkout of the repository, use Python 3.13+ and Node.js 22 or newer. These commands use the bundled examples and knowledge banks.

```sh
python -m scripts.diacritization.cli --op ADD --mode D1 --text "يعد البعد المكاني مؤشرا."
python -m scripts.geolex.lookup --query "Miocene" --track G-04
python -m scripts.geolex.entity_resolver "إسنا" --context-type place --country EG
node scripts/sirag.mjs equation examples/standardized-mortality-ratio.json
```

For the full local validation suite, install the pinned dependencies from [requirements-ci.txt](requirements-ci.txt) into an isolated Python environment and run `python scripts/run_validation.py`, or run `node scripts/run_node_tests.mjs` (`464` tests), `python scripts/check_derived_indexes.py`, and `python scripts/overclaim_lint.py execution reports --strict-critical`. See [Dependencies](docs/DEPENDENCIES.md) for local MCP and feature prerequisites.

## Research workflows

| Work | SIRAG support |
| --- | --- |
| Sources and evidence | Catalog discovery, reference matching (`Crossref`/Retraction Watch `CC0`), claim-to-passage records, and systematic review (`PRISMA 2020` 27-item OA JATS structural audit). [Research workflows](docs/GENERAL_RESEARCH_WORKFLOW.md) |
| Manuscripts, Word & ACR | Scoped review, advisory edits, non-destructive Academic Content Rationalization (`ACR`: 12 banks, 600 seed records, Silver-300 `95.67%` exact / `0` fact loss / `0` auto-deletes), and configurable bilingual DOCX output verified via live `Word 16.0 COM` + `PyMuPDF` multi-page TOC checks. [Document workflows](docs/RESEARCH_PRODUCTION_ROUTES.md) |
| Translation and diacritization | Rule-based verification (`S0–S8`), `FLORES-200` (`CC BY-SA 4.0`) primary open benchmark (blind paired `N=80`: `Arm B +2.19 chrF++`; `FLORES+` optional), and bounded Arabic diacritization (`D0–D5` selective/full modes: `Q3 99.01%` against `QAC 0.4` + `Tanzil`, `MSA-20 98.48%` @ `50.38%`, `MSA-100 96.50%` @ `47.19%`). [Translation limits](docs/TRANSLATION_LIMITS.md) · [Diacritization limits](docs/DIACRITIZATION_LIMITS.md) |
| GIS, Hydrology, OCR & GeoLex | Library-first spatial workflows, `MODFLOW 6.8.2`/`FloPy 3.12.0`, `USGS PHREEQC 1.6.2`, `EPA SWMM 1.0.1`, `QGIS 4.2.3`/`GDAL 3.13.3`/`Rasterio 1.5.2`, open local remote sensing (`NDVI`/`NDWI`/`NBR`; `GEE` optional), `ArcMap 10.9.1`, user-space `Tesseract 5.4.0` (`ara`/`eng`/`fra`), and GeoLex (`20,263` concepts enriched with `ISO/TC 211 MLGT`, `UNESCO Thesaurus`, and `GEMET SKOS`). [GIS guide](docs/GEOSPATIAL_RESEARCH_INTELLIGENCE.md) |

## Verification and data rights

- **Automated CI & integrity (`v4.2.0-rc.1`):** `464/464` Node tests, `353` Python tests (including CI/CD regression suite `test_ci_cd_regressions.py`, workflow YAML gate `scripts/check_workflows.py`, live `Word 16.0 COM` + `ArcMap 10.9.1` + `QGIS 4.2.3`, and `5/5` CI jobs across Linux & Windows on [GitHub Actions](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml?query=branch%3Amain)), `0` derived SQLite FTS5 index drift (`GeoLex` warm P95 `0.098 ms`, `ACR` warm P95 `0.027 ms`), `0` critical overclaim violations, and `18/18` byte-for-byte reproducible archives (`10/10` tracked ZIPs synced).
- **Verified open/desktop engines (`WP-03` & `WP-05`):** Live `REFERENCE_VERIFIED` analytical/reference benchmarks on `MODFLOW 6.8.2 + FloPy 3.12.0` (`0.0 m` head error, `0.0%` mass balance), `USGS PHREEQC 1.6.2` (isolated Py3.12, `SI_calcite -> 0.0`), `EPA SWMM 1.0.1` (`0.0%` continuity error), `QGIS 4.2.3 / GDAL 3.13.3 / Rasterio 1.5.2`, `open_remote_sensing_local` (`NDVI`/`NDWI`/`NBR` + `NoData`), `ArcMap Desktop 10.9.1` (Py2.7), user-space `Tesseract 5.4.0` (`ara`/`eng`/`fra`, `CER = 0.0`, no Admin), and `22`-page bilingual `Microsoft Word 16.0 COM` (`5/5` live TOC printed pages matched). Optional cloud/gated services (`Google Earth Engine`, `FLORES+`) remain clearly separated and non-blocking.
- **GeoLex & terminology (`WP-18`):** `20,263` concepts (`134` acronyms, `2,484` verified Arabic script equivalents, `79` multi-source `SOURCE_CORROBORATED` across `ISO/TC 211 MLGT`, `UNESCO Thesaurus`, and `GEMET SKOS`, `2,296` multilingual aligned glossary entries) alongside `30` §5.1 geographic branch packs, `10` groundwater subfields / `9` research indexes, `9` drainage jurisdiction profiles, and `42,000` Quality Max V2 checks (`218,079` historical diagnostic runs kept separate). [Limits](docs/LIMITATIONS.md) · [Benchmark methodology](docs/BENCHMARKS_AND_QUALITY.md) · [Closure matrix](execution/P13/aud01_12_closure_matrix.json)

The source code uses the [MIT License](LICENSE). Distributed datasets and vocabulary retain their upstream terms and attribution. [Data licenses](DATA_LICENSES.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

> **Verification Disclosure (P13 §9):** Independent pre-release human expert adjudication (`HUMAN_GOLD`, `EXPERT_REVIEWED`, `INDEPENDENT_ACCEPTED`) is explicitly **deferred to post-release researcher/user evaluation** and is never fabricated (`0` claimed human Gold records). Verification relies on: (1) deterministic automated test suites and CI gates, (2) published human-created external references — including `Tanzil` + `QAC 0.4`, `ISO/TC 211 MLGT`, `UNESCO Thesaurus`, `GEMET SKOS`, `FLORES-200`, `Crossref`/Retraction Watch (`CC0`), and worked analytical/USGS benchmarks, and (3) evidence-backed AI critical review (`SILVER`). All outputs remain `suggest-only` under the researcher's final scientific responsibility. Feedback is welcomed via the [Researcher Feedback template](.github/ISSUE_TEMPLATE/researcher-feedback.yml).

## Platform packages

- **Portable skill (`v4.2.0-rc.1` / `4.1.0` manifests).** Choose a ZIP from [platform downloads](https://github.com/ahmadibrahim4geo/SIRAG/tree/main/plugins/packages) (10 platform-staged archives) and match it against [SHA256SUMS](https://ahmadibrahim4geo.github.io/SIRAG/plugins/packages/SHA256SUMS).
- **Native plugin with local MCP.** Codex, Claude Code, Copilot CLI, Cursor, Antigravity, and Gemini CLI have native packages (`39` MCP tools + full `core/` including `ACR` + `knowledge/`). Download `sirag-development-packages` from **Artifacts** in a green [GitHub Actions run on main](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml?query=branch%3Amain), or build locally via `python scripts/build_skill_bundle.py --native --out dist/native`. [Install guide](plugins/INSTALL_EN.md#native-plugins-with-local-mcp) · [Compatibility](docs/PLATFORM_COMPATIBILITY.md)

<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.webp" alt="SIRAG | سِرَاج" width="100%">
</p>

# SIRAG | سِرَاج

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

SIRAG is a bilingual research skill and local toolkit for source discovery, academic review, Arabic diacritization, translation auditing, hydrology/groundwater/hydraulics analysis, GeoAI/EO, read-only IoT QC, and geospatial analysis. The **4.1.0 development version** includes **61 specialist skills**, **128 tracked methods** (`101` baseline + `27` v2.0), **39 local MCP tools**, **30 geographic branch packs**, and **20,263 GeoLex concepts**.

[العربية](README.ar.md) · [Web workbench](https://ahmadibrahim4geo.github.io/SIRAG/) · [Standalone skill](standalone/SKILL.md) · [User guide](docs/USER_GUIDE_V4.md) · [Knowledge index](docs/KNOWLEDGE_INDEX.md)

## Get started

- **Use the web workbench.** Build a prompt, browse candidate data sources, and explore methods in Arabic or English. The page generates and copies prompts. File processing runs in your host or local toolkit.
- **Use the standalone skill.** Load [SKILL.md](standalone/SKILL.md) in a compatible host. The workflow uses the tools available in that host.
- **Run the local toolkit.** From a checkout of the repository, use Python 3.13 and Node.js 22 or newer. These commands use the bundled examples and knowledge banks.

```sh
python -m scripts.diacritization.cli --op ADD --mode D1 --text "يعد البعد المكاني مؤشرا."
python -m scripts.geolex.lookup --query "Miocene" --track G-04
python -m scripts.geolex.entity_resolver "إسنا" --context-type place --country EG
node scripts/sirag.mjs equation examples/standardized-mortality-ratio.json
```

For the full local validation suite, install the pinned dependencies from [requirements-ci.txt](requirements-ci.txt) into an isolated Python 3.13 environment and run `python scripts/run_validation.py`. The command saves a receipt and test logs in a new directory under `dist/validation/`. Add `--desktop-gis` only for desktop GIS host checks. See [Dependencies](docs/DEPENDENCIES.md) for local MCP and feature prerequisites.

## Research workflows

| Work | SIRAG support |
| --- | --- |
| Sources and evidence | Catalog discovery, reference matching, claim-to-passage records, and systematic review. [Research workflows](docs/GENERAL_RESEARCH_WORKFLOW.md) |
| Manuscripts and Word | Scoped review, advisory edits, evidence-linked drafting, and configurable document output. Inspect the rendered pages and printed index targets for the delivered document. [Document workflows](docs/RESEARCH_PRODUCTION_ROUTES.md) |
| Translation and diacritization | Rule-based verification of a supplied bilingual pair and bounded Arabic vocalization. `S7` reports deterministic checks. Read the assurance level and complete the outstanding review stages. [Translation limits](docs/TRANSLATION_LIMITS.md) · [Diacritization limits](docs/DIACRITIZATION_LIMITS.md) |
| GIS and GeoLex | Library-first spatial workflows, cartographic checks, local terminology search, and context-aware place lookup. [GIS guide](docs/GEOSPATIAL_RESEARCH_INTELLIGENCE.md) |

## Verification and data rights

The GeoLex inventory contains **20,263 concepts** (`134` acronyms, `2,296` aligned glossary entries) alongside `30` §5.1 geographic branch packs, `10` groundwater subfields / `9` interconnected research indexes, `9` Middle East drainage jurisdiction profiles (project-issued code versions required), and `42,000` deterministic Quality Max V2 checks + `2,000`-task `SIRAG-Bench` `Q08`. Historical B0+B1 diagnostic runs (`218,079`) remain strictly separated, and independent `20,000` Human Gold & `E5` domain-expert sign-off remain **`BLOCKED_HUMAN`**. Historical host verification records report `QGIS 4.2.3`, `ArcMap 10.8`, `ArcGIS Pro 3.13.7` probe, `EPA SWMM 5.2.4` (`0.02%` routing continuity error), and `Microsoft Word 16.0 COM`; absent host engines (`mf6`, `flopy`, `phreeqc`, `soffice`, `tesseract`, `RAQM`, `scikit-learn`, `torch`) fail closed without auto-installation. [Limits](docs/LIMITATIONS.md) · [Benchmark methodology](docs/BENCHMARKS_AND_QUALITY.md)

The source code uses the [MIT License](LICENSE). Distributed datasets and vocabulary retain their upstream terms and attribution. [Data licenses](DATA_LICENSES.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

> **Verification Disclosure (P13 §9):** SIRAG has not undergone independent pre-release human expert certification. Verification relies on: (1) deterministic automated test suites, (2) published human-created external references — including the verified Tanzil Quran text (`classical_quranic` stratum), ISO/TC 211 MLGT, Crossref/Retraction Watch (CC0), and worked scientific/USGS examples, and (3) evidence-backed AI critical review (`SILVER`). All outputs remain `suggest-only` under the researcher's final scientific responsibility. Feedback is welcomed via the [Researcher Feedback template](.github/ISSUE_TEMPLATE/researcher-feedback.yml).

## Platform packages

- **Portable skill.** Choose a 4.1.0 ZIP from [platform downloads](https://github.com/ahmadibrahim4geo/SIRAG/tree/main/plugins/packages) and stage it in your host. Each ZIP carries the canonical workflow and notice. Match the file against the [SHA-256 list](https://ahmadibrahim4geo.github.io/SIRAG/plugins/packages/SHA256SUMS).
- **Plugin with local MCP.** Codex, Claude Code, Copilot CLI, Cursor, Antigravity and Gemini CLI have native packages (`39` MCP tools including `sirag_extract_task_contract` and `sirag_export_provenance`). Sign in to download `sirag-development-packages` from the **Artifacts** section of a successful [GitHub Actions run on main](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml?query=branch%3Amain), or build locally via `python scripts/build_skill_bundle.py --native`. [Install guide](plugins/INSTALL_EN.md#native-plugins-with-local-mcp) · [Compatibility](docs/PLATFORM_COMPATIBILITY.md)

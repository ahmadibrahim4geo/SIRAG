<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.webp" alt="SIRAG | سِرَاج" width="100%">
</p>

# SIRAG | سِرَاج

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

SIRAG is a bilingual research skill and local toolkit for source discovery, academic review, Arabic diacritization, translation auditing, and geospatial analysis. The **4.0.1 development version** includes 61 specialist skills, 101 method cards, and 37 local MCP tools.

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

The GeoLex inventory contains 20,165 records. Of these, 17,958 have an unresolved Arabic equivalent and the scientific review status is pending across the inventory. The 608-item stratified sample is part of that same searchable inventory. Human Gold validation for translation and diacritization remains pending. [Limits](docs/LIMITATIONS.md) · [Benchmark methodology](docs/BENCHMARKS_AND_QUALITY.md)

The source code uses the [MIT License](LICENSE). Distributed datasets and vocabulary retain their upstream terms and attribution. [Data licenses](DATA_LICENSES.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Platform packages

- **Portable skill.** Choose a 4.0.1 ZIP from [platform downloads](https://github.com/ahmadibrahim4geo/SIRAG/tree/main/plugins/packages) and stage it in your host. Each ZIP carries the canonical workflow and notice. Match the file against the [SHA-256 list](https://ahmadibrahim4geo.github.io/SIRAG/plugins/packages/SHA256SUMS).
- **Plugin with local MCP.** Codex, Claude Code, Copilot CLI, Cursor, Antigravity and Gemini CLI have native packages. Sign in to download `sirag-development-packages` from the **Artifacts** section of a successful [GitHub Actions run on main](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml?query=branch%3Amain). The artifact expires after 14 days. The install guide includes the local build command. The extracted servers listed 37 tools and ran 11 calls each in isolation. Interactive host execution for 4.0.1 remains unverified. [Install guide](plugins/INSTALL_EN.md#native-plugins-with-local-mcp) · [Compatibility](docs/PLATFORM_COMPATIBILITY.md)

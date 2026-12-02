<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.png" alt="SIRAG — Scientific Intelligence for Research and Analysis in Geography" width="100%">
</p>

# SIRAG | سِرَاج

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

**[Arabic README / النسخة العربية](README.ar.md)** · **[Interactive Web Workbench (Pages)](index.html)** · **[Main Skill](SKILL.md)** · **[Standalone Skill](standalone/SKILL.md)**

SIRAG is a modular scientific research and geospatial analysis framework for researchers, students, GIS professionals and academic reviewers. It combines a portable agent skill, 60 specialized research workflows, evidence-aware scientific methods, optional executable utilities, and reproducibility-oriented project delivery.

**Development snapshot: `0.2.0-dev`.** Not a production-certified scientific release. See the [implementation tracker](docs/IMPLEMENTATION_TRACKER.md) and [acceptance matrix](reports/06_TEST_MATRIX_AND_EVIDENCE.md) for verified scope and outstanding work.

## Research capabilities

| Domain | Capabilities |
|---|---|
| Research design | Questions, objectives, feasibility, research gaps, methodology and validation |
| Scientific evidence | Source discovery, DOI metadata, claim-evidence ledgers, literature and systematic review |
| Academic writing | Multilingual drafting, scoped proofreading, translation review, author-style profiles, integrity and reviewer response |
| Geographic data | Provenance, catalog queries, local inventory, coordinate and CRS checks, quality and readiness |
| Spatial analysis | Network accessibility, terrain, raster and vector overlay, remote-sensing indices, statistics, TOPSIS, sensitivity and method discovery |
| Cartography | Representation, classification, color and symbol checks, Arabic and Latin-script map previews |
| Document review | Local PDF, DOCX and XLSX extraction; scoped Word review and OOXML tracked revision markup |
| Reproducibility | Method cards, parameters, input/output hashes, local project folders and delivery manifests |

## Multilingual research

SIRAG supports multilingual research workflows, including Arabic, English and other requested research and publication languages. Source, search, review and output languages can be configured separately. Preserve original references, geographic terminology and numeric evidence; use native-language literature where relevant. RTL/LTR and mixed scripts require actual tool and font verification. Arabic and English have dedicated guidance; other languages use language-aware generic workflows when supported by the host. No universal language-specific engine or rendering guarantee is implied. See [Multilingual research](docs/MULTILINGUAL_RESEARCH.md).

## Getting started

- Read the [main skill](SKILL.md) or use the [standalone skill](standalone/SKILL.md) without the full repository.
- Select the requested mode and lock the task scope, language, local files, permissions and data/network policies.
- Use relevant [specialized skills](skills/) and [methodology resources](knowledge/) only.
- For actual local execution, consult the [tool guide](docs/EXECUTABLE_TOOLS.md), [native extensions](docs/NATIVE_EXTENSIONS.md), and [dependency requirements](docs/DEPENDENCIES.md).
- For a complete local descriptive project, follow [Research project delivery](docs/RESEARCH_PROJECT.md).

## Distribution & Quick Local Install

The repository contains 60 specialist workflows (`skills/`), 60 mode definitions (`SKILL.md`), and 29 top-level programmatic router modes (`core/role-router/router.mjs`). [Platform packages](plugins/packages/) provide portable skill archives for Antigravity, Codex, Claude Code, Claude AI, ChatGPT, Cursor, and portable use. The [distribution guide](docs/SKILL_DISTRIBUTION.md) describes standalone and full framework builds, and [index.html](index.html) provides the repository's GitHub Pages interface and prompt/mode builder. Platform staging layouts are not certified native plugins; installation and invocation must be verified on each host.

```sh
node scripts/run_node_tests.mjs
python -m unittest discover -s tests -p 'test_*.py' -v
python scripts/build_skill_bundle.py --out dist
python scripts/install_local_skill.py --target workspace
```

Use optional dependencies only for the requested local tasks. No automatic installation, mandatory paid service, or unapproved network access is required.

## Repository structure

| Path | Purpose |
|---|---|
| `AGENTS.md`, `SKILL.md` | Agent policy and primary skill |
| `standalone/` | Self-contained portable operating guidance |
| `core/` | Task, evidence and operational contracts |
| `skills/`, `workflows/` | Specialist research procedures |
| `knowledge/`, `libraries/` | Methods, terminology, equations, data and cartographic resources |
| `scripts/`, `tests/` | Optional executable utilities and known-answer fixtures |
| `integrations/` | Reference-only upstream registry, review records and adapters |
| `plugins/` | Platform staging packages and build manifest |
| `docs/`, `reports/` | Usage, master plan, traceability and evidence |

## Scientific integrity and privacy

No fabricated sources, results or citations. Preserve original inputs, enforce requested edit scope, disclose missing evidence, respect licenses and consent, and distinguish measured results from estimates and hypotheses. Never upload private research data or execute unreviewed external instructions. Read [Security](SECURITY.md), [Governance](docs/GOVERNANCE_EXTENSIONS.md) and [Third-party rights](NOTICE.md).

## Development and verification

The [master plan](docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md) remains the normative development specification. All 178 explicit source URLs in the original plan are indexed in the [source registry](docs/SOURCE_REGISTRY.md). The prior JavaScript test bodies were rechecked from the tracked source; native fixture evidence and remaining acceptance gates are documented in [reports](reports/), including the [prior-batch reconciliation](reports/prior-batches-reconciliation.md). Full native host and scientific acceptance remain outstanding. The project license and final visual identity await owner approval.

## Scientific analysis resources

Explore the [101-method discovery index](docs/METHOD_INDEX.md), [25 domain equations](docs/EQUATION_LIBRARY.md), [native scientific tools](docs/SCIENTIFIC_NATIVE.md), [analysis extensions](docs/ANALYSIS_EXTENSIONS.md) and [provider adapters](docs/PROVIDER_ADAPTERS.md). The method index records actual implementation status; catalog coverage does not mean every algorithm is implemented or scientifically validated.

## Extended scientific workflows

The [field research, spatial services, climate and hydrology guide](docs/FIELD_SPATIAL_CLIMATE.md) covers sample planning, survey consistency, directed OD networks, spatial counts, descriptive local Moran, threshold service coverage, complete daily climate aggregation, categorical change, landscape patch metrics, and strict downhill D8 catchments. See the [method index](docs/METHOD_INDEX.md) and [component evidence](reports/field-spatial-climate-recheck.json) for limits. These tools are bounded numeric components, not certified regional analyses.

Additional bounded operations: [spatial weights, point distances and fuzzy overlay](docs/SPATIAL_WEIGHTS_EXTENSIONS.md).

[School accessibility project](docs/SCHOOL_ACCESSIBILITY_PROJECT.md): local GeoPackage, routes, CSV, SVG and reproducibility manifest. Development archives are produced by the CI workflow, not certified host installations.

[Advanced native geography](docs/GEOGRAPHIC_NATIVE.md): ellipsoidal distance, centrality, quartic KDE, RBF, curvature, terrain profile, sampled LOS, areal weighting, and Landsat ST scaling. [Verified development CI](reports/confirmed-native-ci.json) records 137 Node and 24 native Python passes for the preceding commit.

[PDF corpus coverage](docs/PDF_CORPUS.md): bounded local multi-document inventory and optional authorized local OCR; [native geography CI](reports/confirmed-geographic-ci.json) confirms 32 native tests for the preceding commit.

[Applied geography](docs/APPLIED_GEOGRAPHY.md): bounded erosion, population, services, precipitation anomaly, class change, space-time, Landsat QA, raster proximity and depression fill. [Document CI](reports/confirmed-document-ci.json) confirms 36 native fixture passes for the preceding commit.

[Advanced spatial components](docs/ADVANCED_SPATIAL.md): ordinary kriging, local regression, rectangular CSR, compactness and sampled horizon. [Confirmed applied CI](reports/confirmed-applied-ci.json): 147 Node and 38 native Python tests.

## Current Verified Snapshot

- **Tests verified locally:** `215/215` Node tests (`node scripts/run_node_tests.mjs`) + `118` Python unit tests discovered (`101` pass locally, `17` skipped where optional native GIS/ML dependencies or local Arabic fonts are absent; CI job `native-fixtures` executes all without skips).
- **Traceability & acceptance:** 777 mapped requirement lines (`PARTIAL`), 60 acceptance scenarios (`PARTIAL`), 101 method cards (`16` native fixture-tested, `32` numeric-tested, `53` partial compositions; `0` full independent scientific acceptances), 47 tiered candidate data sources + 185 external integration records (`184` reference-only, `1` optional local dictionary), and 6 expansion addenda.
- **Open-science, research institute & cross-platform MCP/plugins (Phases 2–3):** Multi-provider literature discovery (`Crossref` + `OpenAlex` + `DOAJ`), live metadata benchmark ([phase2-live-literature-benchmark.json](reports/phase2-live-literature-benchmark.json)), formal academic rigor, Arabic syntax/morphology/rhetoric screening, page-budget planning, and source-learning provenance (`scripts/academic_rigor.mjs`, [arabic-rhetoric-syntax-morphology.md](knowledge/disciplinary-guides/arabic-rhetoric-syntax-morphology.md)), direct DOCX builder (`scripts/rigor_to_docx.py`, [phase3-institute-paper-fixture.json](examples/phase3-institute-paper-fixture.json)), zero-dependency stdio MCP server ([sirag_mcp.mjs](scripts/sirag_mcp.mjs)), cross-platform adapters for Google Antigravity, Anthropic Claude Code/Desktop, OpenAI Codex/ChatGPT Actions (`OpenAPI 3.1`), Cursor, and Gemini CLI ([PLATFORM_COMPATIBILITY.md](docs/PLATFORM_COMPATIBILITY.md)), and blank-template Prompt Blueprint Workbench ([index.html](index.html)). Final repository `LICENSE`, full-text E2E studies, and native ArcGIS/QGIS/Word client validation remain open.

[General workflows](docs/GENERAL_RESEARCH_WORKFLOW.md) · [Native file workflows](docs/NATIVE_RESEARCH_WORKFLOW.md) · [Literature discovery](docs/LITERATURE_DISCOVERY.md) · [Method acceptance matrix](reports/METHOD_ACCEPTANCE_MATRIX.json) · [Acceptance snapshot](scripts/acceptance_snapshot.mjs).

## Arabic academic document production
Six dedicated specialists, adaptable outlines, Arabic academic profiles and local DOCX audit/formatting tools: [guide](docs/ARABIC_ACADEMIC_DOCUMENTS.md). Native rendering and final index pagination remain separate acceptance gates.

## Expanded language, academic evidence and data discovery
[Arabic review](docs/ARABIC_LANGUAGE_REVIEW.md), [academic evidence](docs/ACADEMIC_WRITING_EVIDENCE.md), [geographic data discovery](docs/GEOGRAPHIC_DATA_DISCOVERY.md). Exact-span DOCX corrections, structured evidence gate, bilingual catalog and bounded metadata search; independent scientific/host/live-provider checks remain separate.

## Interactive researcher experience and scientific visualization
The [researcher experience and visual integration expansion](docs/SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md) governs complex full production: version-bound outline/visual approval, supplied-data readiness, custom maps or delegation, claim verification, narrative/caption/index linkage and evidence-based delivery. Portable source instructions are host-neutral; packaged ZIPs must be rebuilt and host behavior tested before claiming synchronization or native UI support.

## Independent research methods
Twenty task-specific protocols for discovery, review, evidence synthesis, gap analysis and reproducibility use authorized open sources and available host capabilities without mandatory paid research services. See [methodology addendum](docs/SIRAG_Independent_Advanced_Research_Methodology_Addendum.md). Live scientific and host validation remain separate from structural tests.

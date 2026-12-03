<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.png" alt="SIRAG — Scientific Intelligence for Research and Analysis in Geography" width="100%">
</p>

# SIRAG | سِرَاج

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

**[Arabic README / النسخة العربية](README.ar.md)** · **[Web workbench source](index.html)** · **[Main Skill](SKILL.md)** · **[Standalone Skill](standalone/SKILL.md)**

SIRAG is a modular scientific research and geospatial analysis framework for researchers, students, GIS professionals and academic reviewers. It combines a portable agent skill, 60 specialized research workflows, evidence-aware scientific methods, optional executable utilities, and reproducibility-oriented project delivery.

**Development snapshot: `0.4.0-dev`.** Not a production-certified scientific release. See the [implementation tracker](docs/IMPLEMENTATION_TRACKER.md), [Phase 4 acceptance report](reports/PHASE_04_FINAL_ACCEPTANCE.md), and [acceptance matrix](reports/06_TEST_MATRIX_AND_EVIDENCE.md) for verified scope and outstanding work.

## Quick Start & Chat Invocation (30 Seconds)

- **Install locally:** `python scripts/install_local_skill.py --target workspace --force` (or `--target claude-code`, `cursor`, `gemini-cli`, `github-copilot`, `opencode`). See [INSTALL_EN.md](plugins/INSTALL_EN.md) | [INSTALL_AR.md](plugins/INSTALL_AR.md).
- **Explicit chat triggers** `/sirag` in Antigravity, Claude Code, Cursor or Copilot, `$sirag` in Codex, and `@sirag` in OpenCode v2. See the [installation guide](plugins/INSTALL_EN.md) for file references and uploads.
- **Dialogue modes:** Start in `[Mode: Guided]` (default for open/ambiguous requests: Goal-First card + 1-2 targeted questions per round), `[Mode: Quick]` (direct scoped edits), or `[Mode: Expert]` (deep architectural/methodological review).
- **Working routes:** The full framework offers 17 MCP tools. The workbench prepares prompts in the browser. Local assembly uses approved outlines and supported Word sample formatting. Arabic review can show exact replacement proposals, and data discovery can plan and run approved DataCite, NASA CMR and HDX metadata queries. [Research and manuscript production](docs/RESEARCH_PRODUCTION_ROUTES.md) · [Arabic review evidence](docs/ARABIC_LANGUAGE_REVIEW.md)

### Start from what you have

| Request | SIRAG workflow |
|---|---|
| “Continue this thesis chapter using my approved outline and reference folder.” | Capture the product, work mode and allowed sections. Use the authorized sources with file and passage locators, then validate the assembled document against its outline. |
| “Review the grammar of these two paragraphs and show proposed edits.” | Audit the pasted excerpt or the selected Word paragraphs within the advisory session. Show exact spans, reasons and alternatives for the researcher’s decision. |
| “Find sources for free and paid elevation models in Egypt.” | Discover candidate products and review each provider’s coverage, price and usage rights. Choose a numbered source table or a full report ending in a linked site index. |

The advisory session coordinates functional research roles and records evidence by role. It preserves the researcher’s decisions on structure and delivery. The framework can assemble a researcher-attributed document without a default skill stamp. [Arabic review](docs/ARABIC_LANGUAGE_REVIEW.md) · [Delivery and platform checks](docs/IMPLEMENTATION_TRACKER.md)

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

The repository includes 60 specialist workflows and 29 programmatic router modes. Ten portable archives stage the skill. Six additional development packages bundle the skill and local MCP for Codex, Copilot CLI, Claude Code, Cursor, Antigravity and Gemini CLI. Codex CLI and Gemini CLI installed their packages and connected to MCP in isolated profiles. Antigravity CLI passed strict validation and installed its compact entry with the full workflow alongside it. OpenCode Desktop v2.4.3 loaded its workspace skill and connected to local MCP. [Platform packages](plugins/packages/) · [Native installation](plugins/INSTALL_EN.md#native-plugins-with-local-mcp) · [Compatibility matrix](docs/PLATFORM_COMPATIBILITY.md) · [Web workbench source](index.html)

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

The [master plan](docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md) remains the normative development specification. All 178 explicit source URLs in the original plan are indexed in the [source registry](docs/SOURCE_REGISTRY.md). The prior JavaScript test bodies were rechecked from the tracked source; native fixture evidence and remaining acceptance gates are documented in [reports](reports/), including the [prior-batch reconciliation](reports/prior-batches-reconciliation.md). Full native host and scientific acceptance remain outstanding. Licensed under the open-source [MIT License](LICENSE); final brand/release certification awaits owner sign-off.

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

- **Local test evidence:** 224 Node cases passed. The document environment passed 73 of 135 Python cases and skipped 62. [Implementation tracker](docs/IMPLEMENTATION_TRACKER.md)
- **Traceability & acceptance:** 777 mapped requirement lines (`PARTIAL`), 60 acceptance scenarios (`PARTIAL`), 101 method cards (`16` native fixture-tested, `32` numeric-tested, `53` partial compositions; `0` full independent scientific acceptances), 47 tiered candidate data sources + 185 external integration records (`184` reference-only, `1` optional local dictionary), and 6 expansion addenda.
- **Phase 4 Interactive Intelligence, Unified DOCX Redline & Multi-Platform Ecosystem:**
  - **Bidirectional Dialogue Engine (`Quick` / `Guided` / `Expert`):** Goal-First Understanding Card, mid-session Q&A, explicit delegation, and font/output negotiation (`knowledge/disciplinary-guides/interactive-research-dialogue-engine.md`, `core/role-router/advisory-session.mjs`, `scripts/advisory_session.mjs`).
  - **Unified DOCX Redline & Rhetoric Engine:** Shared declarative Arabic rhetoric/syntax rules (`knowledge/terminology/arabic-rhetoric-syntax-rules.json`) + `scripts/unified_docx_review.py` separating `CONFIRMED_ERROR`, `LIKELY_ERROR`, `STYLE_SUGGESTION`, and `SCIENTIFIC_REVIEW` across `audit`, `mark-red` (`#C00000` cross-run without changing text), `red-comments` (`word/comments.xml`), `track` (`w:ins`/`w:del`), `corrected-copy`, and `corrected-paragraphs`, preserving original SHA-256.
  - **Configurable Typography & Style Extractor:** 8 bilingual academic profiles (`templates/academic-documents/profiles.json`) + `--profile`, `font_overrides`, `font_availability_notice` in `scripts/rigor_to_docx.py`, LTR support in `create_academic_docx.py`, and `scripts/extract_style_profile.py` for university guides and sample DOCX files.
  - **Local MCP and 10 platform archives:** The Node server exposes researcher dialogue, manuscript review, DOCX assembly and the data-source products. Discovery and assembly can carry the current advisory session to enforce its product, source scope and approved DOCX outline. Document operations require the documented Python dependencies. Native client coverage is recorded in the [platform compatibility guide](docs/PLATFORM_COMPATIBILITY.md).

[General workflows](docs/GENERAL_RESEARCH_WORKFLOW.md) · [Native file workflows](docs/NATIVE_RESEARCH_WORKFLOW.md) · [Literature discovery](docs/LITERATURE_DISCOVERY.md) · [Method acceptance matrix](reports/METHOD_ACCEPTANCE_MATRIX.json) · [Acceptance snapshot](scripts/acceptance_snapshot.mjs).

## Arabic academic document production
Six dedicated specialists, adaptable outlines, Arabic academic profiles and local DOCX audit/formatting tools: [guide](docs/ARABIC_ACADEMIC_DOCUMENTS.md). Native rendering and final index pagination remain separate acceptance gates.

## Expanded language, academic evidence and data discovery
[Arabic review](docs/ARABIC_LANGUAGE_REVIEW.md), [academic evidence](docs/ACADEMIC_WRITING_EVIDENCE.md), [geographic data discovery](docs/GEOGRAPHIC_DATA_DISCOVERY.md). Exact-span DOCX corrections, structured evidence gate, bilingual catalog and bounded metadata search; independent scientific/host/live-provider checks remain separate.

## Interactive researcher experience and scientific visualization
The [researcher experience and visual integration expansion](docs/SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md) governs complex full production: version-bound outline/visual approval, supplied-data readiness, custom maps or delegation, claim verification, narrative/caption/index linkage and evidence-based delivery. Portable source instructions are host-neutral; packaged ZIPs must be rebuilt and host behavior tested before claiming synchronization or native UI support.

## Independent research methods
Twenty task-specific protocols for discovery, review, evidence synthesis, gap analysis and reproducibility use authorized open sources and available host capabilities without mandatory paid research services. See [methodology addendum](docs/SIRAG_Independent_Advanced_Research_Methodology_Addendum.md). Live scientific and host validation remain separate from structural tests.

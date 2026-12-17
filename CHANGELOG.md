# Changelog

**Current release version:** `4.5.0`.

## 4.5.0 — Unified 44-Tool Full-Parity Runtime (Plugin · Global Skill · Project Skill) & Upgraded Interactive Usage Guide — 2026-12-17

- **Unified 44-Tool Full-Parity CLI (`scripts/sirag_cli.mjs`):**
  - Exposed all `44` canonical local tools from `scripts/sirag_mcp.mjs` (`callMcpTool`) through a single zero-duplication CLI (`--list`, `--describe <tool>`, `--doctor`, `<tool_name> --workspace <dir> [--json | --json-base64 | --input | stdin] [--raw]`) with strict workspace path containment and immediate `pythonBridgeWorker.shutdown()` teardown.
- **Unified Full-Parity Installer (`scripts/install_local_skill.py`):**
  - Bundled all `7` canonical reference guides (`references/01..07-*.md`) into every skill installation target (`workspace`, `antigravity`, `codex`, `claude-code`, `cursor`, `gemini-cli`, `github-copilot`, `opencode`, plus all `*-global` targets).
  - Added `--project-dir <dir>` to stage SIRAG into any external research project folder, automatic `sirag_runtime.json` generation (`LINKED_ENGINE` pointing to `SIRAG_HOME/scripts/sirag_cli.mjs` + `ocr_venv_python` detection), `--self-contained` full runtime embedding (`runtime/scripts/sirag_cli.mjs`), `--target antigravity-plugin` native plugin installation, and opt-in `--register-mcp` (`~/.gemini/config/mcp_config.json`).
- **3-Tier Runtime Auto-Bridge & Upgraded Bilingual Usage Guide (`index.html`, `guide.html`, `SKILL.md`, `INSTALL_*.md`, `README*.md`):**
  - Added the 3-tier runtime auto-bridge protocol (Tier 1: Native MCP → Tier 2: `sirag_runtime.json` / `scripts/sirag_cli.mjs` at 100% 44-tool parity → Tier 3: honest `NOT_RUN` on closed web hosts without shell) to `standalone/SKILL.md`, `SKILL.md`, `plugins/antigravity/SKILL.md`, and `references/07-capability-limits-and-tools.md`.
  - Upgraded `index.html` (`#panel-install`, `#usageDrawer`, and `#wbDialogueMode`) with a 7-mode workbench selector, 3-way 100%-parity installation matrix, plain-language Plugin/Skill/MCP/CLI guide, and 10 ready-to-copy chat invocation prompts (`سراج`, `سراج بحث`, `سراج خطة`, `سراج ميكس`, etc.).

## 4.4.0 — Hybrid 3-Tier Local OCR, Skill Control Plane, Research/Plan Modes & Co-Produced Visuals — 2026-12-17

- **Hybrid 3-Tier Local Offline OCR (`adapters/ocr/`):**
  - Added lazy, zero-network-default local OCR adapters and deterministic router (`adapters/ocr/{waraqa_adapter,paddleocr_vl_adapter,ocr_router,waraqa_to_source_jsonl}.py`) combining **Waraqa** (`Apache-2.0` CPU ONNX for printed Arabic/Turath & diacritics, live offline `REFERENCE_VERIFIED` in isolated `venv312`: `base_cer = 0.027`, `diacritic_cer = 0.0492`), optional local GPU **PaddleOCR-VL-1.8** (`0.9B` VLM + `PP-DocLayoutV4` for complex tables, LaTeX formulas, skewed scans & multilingual RTL/LTR), and user-space **Tesseract 5.4.0** fallback (`CER = 0.0`).
  - Integrated the router into `scripts/source_index_and_ocr.py`, `scripts/academic_fulltext.py`, `scripts/pdf_corpus.py`, `scripts/blue_citation_annotator.py`, `scripts/capability_probe.py`, `scripts/local_tool_manager.py`, `scripts/external_resource_registry.py`, and `sirag_read_source_folder` in `scripts/sirag_mcp.mjs`, plus `S3`-tagged Shamela-compatible JSONL draft conversion (`14/14` offline unit tests in `tests/test_hybrid_ocr_adapters.py`).
- **Skill Control Plane, Contextual 7-Mode Launcher & Full-Activation Completeness Gate:**
  - Added `core/role-router/skill-control-plane.mjs` (`INTERACTION_MODES_REGISTRY` across `Research`, `Plan`, `Mix`, `Quick`, `Guided`, `Expert`, `Delegated`), contextual bare-`سراج`/`SIRAG` mode launcher (`renderModeLauncher`), Arabic/English aliases (`سراج بحث`, `سراج باحث`, `وضع الباحث`, `سراج أنشئ`, `سراج خطة`, `سراج بلان`, `SIRAG Research`, `SIRAG Author`, `SIRAG Create`, `SIRAG Plan`), and `compileActivationLedger()` / `auditActivationCompleteness()` preventing silent partial activation (`PARTIAL_ACTIVATION_DETECTED`).
  - Added standalone 6-component **Plan Mode** (`core/role-router/research-blueprint.mjs`) with versioned outline revisions, feasibility matrix, data strategy, visuals ownership matrix, and approval-bound handoff (`handOffBlueprintToResearch`) straight into **`Research` Mode + `research-creation-full` Mix preset** (Always-ON language/`ALKP`/`ACR++`/hedging/numeric checks + **Dual `Role R + Role E` Self-Critique** + Opt-In diacritization `D0–D5` & translation), wired into `router.mjs`, `mix-planner.mjs`, `advisory-session.mjs`, `academic-product.mjs`, and `sirag_mcp.mjs` while preserving canonical `44` MCP tools (`5/5` tests in `tests/v11_skill_control_plane_and_research_modes.test.mjs`).
- **Co-Produced Visuals, Researcher Map Placeholders & Open-Licensed Media Discovery:**
  - Added shaded/dashed **`visual_placeholder`** blocks (with real Word `SEQ` captions, cross-references, and planned specs/citations) and 4-tier visual disclosure (`MEASURED`, `LICENSED_PHOTO`, `SCHEMATIC_DIAGRAM`, `AI_CONCEPTUAL_ILLUSTRATION`) in `scripts/create_academic_docx.py` and `scripts/rigor_to_docx.py`.
  - Added `scripts/licensed_media_discovery.py` (network-denied by default; open-license-only Wikimedia Commons & NASA Image Library search + `SHA-256` provenance; `4/4` tests in `tests/test_visual_placeholder_and_media.py`).
- **Synced Standalone/Framework Skills, Plugins & Verification (`508` Node · `455` Python):**
  - Updated `standalone/SKILL.md`, `SKILL.md`, `plugins/antigravity/SKILL.md`, `references/02-mix-mode-and-intake.md`, `references/07-capability-limits-and-tools.md`, `README.md`, `README.ar.md`, `index.html`, `guide.html`, `THIRD_PARTY_NOTICES.md`, all `61/61` specialist skills, all `10` tracked platform packages, and all `14` `v4.4.0` GitHub Release ZIPs with `SHA256SUMS.txt`.

## 4.3.0 — Performance, Mix Execution Mode, Delivery v2 & Self-Contained Platform Packages — 2026-12-17

- **Wave 1 — Local Performance & GeoLex Honesty:** Made `scripts/tr_dia_mcp_bridge.py` imports strictly lazy per action (fixing `ModuleNotFoundError: defusedxml` in minimal Python environments and cutting `~101 ms` bridge import overhead); added `index_meta` (`size` + `mtime_ns` + `sha256` + `schema_version`) fast-path validation, automatic atomic rebuild on missing/stale/corrupt SQLite indexes, and indexed `acronyms_lower` lookup in `scripts/geolex/{index_builder,lookup}.py`; cached normalized capability catalog in `core/geospatial/broker.mjs` (`2.24 ms -> 0.04 ms`, `56x` faster); cached resolved Python executable in `scripts/sirag_mcp.mjs` and lazy-loaded `skill-architecture.json`/`role-capabilities.json` (`mcp` import `51.45 ms -> 32.92 ms`); scoped `scripts/native_workflow.py` `code_checksums` to executed modules only; and clarified honest GeoLex Arabic coverage (`20,263` total concepts: `2,486` with Arabic equivalents, `17,777` unresolved English placeholders, all `review: pending`) across README/web/skill surfaces.
- **Wave 2 — Mix Execution Mode, Existing-Project Delivery v2 & Self-Contained Standalone Bundles:**
  - Added **Mix Execution Mode (`Quick | Guided | Expert | Delegated | Mix`)** via `core/role-router/mix-planner.mjs` (`MIX_PRESETS`, adaptive multi-select/single-select checklist, `compileMixPlan`, deterministic 6-stage pipeline order, `Scope Lock`, `Conflict Guard`, `Tiered Apply Policy` keeping scientific hedging/deletions propose-only, and consent-bound `Saved Mix Profile` invalidated on `source_sha256` change), wired into `advisory-session.mjs`, `router.mjs`, and `unified_docx_review.py` (`scientific_hedging` `#0F4C81` navy color + report section).
  - Upgraded delivery governance to explicit `schema_version: "2.0"` with backward-compatible `v1 <-> v2` adapter, `status_v14` + `E-T0..E-T5`, path redaction (`<USER_HOME>/...`), and unified `Delivery Finalizer` (`core/quality-gates/delivery.mjs` + `scripts/delivery_finalizer.py`) wiring `deliveryGate`, `evaluateAcademicDeliveryGate`, `reviewVisualPlan`, and GIS `delivery_checks`.
  - Added `existing_project=True` support in `scripts/research_project.py` and `scripts/geospatial_delivery.py` (reuses existing `Raw_Data` folders in place, emits `DELIVERY_MANIFEST.json` v2 + `README_AR.md`, protects user files and prior versions) and hardened `resolveContainedPath` in `scripts/sirag_mcp.mjs` for nested new subdirectories while blocking `UNC`, Windows reserved names, symlinks, and NTFS junctions.
  - Cleaned `standalone/SKILL.md` (and generated `SKILL.md`), synced all `61/61` subskill versions to `4.3.0`, bundled **`7` self-contained domain guides (`references/01..07-*.md`)** into every standalone/portable/platform ZIP with automated zero-broken-link enforcement in `scripts/check_skill_archives.py`, and verified via isolated 10-task A/B evaluation (`execution/P18/receipt_v430_ab_10_tasks.json`).
- **Wave 3 — Role Crosswalk & Data-Dependency DAG, Gazetteer SQLite Index & Serialized Python Bridge Worker:**
  - Added `core/role-router/role-unification-dag.mjs` (feature-flagged `data_dependency_dag` + `dualRunRoleComparison`) validated against a new independent `64`-case multilingual held-out routing benchmark with confusion matrix (`0` scope expansions, `0` read-only violations, plus `120/120` legacy & `39/39` GRI preserved) and `20`-intent `tool-call accuracy` gate.
  - Built derived SQLite index for Gazetteer (`15,873`) & Geoscience Entities (`4,741`) (`scripts/geolex/entity_index_builder.py`, integrated in `entity_resolver.py` and `check_derived_indexes.py`) plus hardened `SerializedPythonBridgeWorker` (`--worker` JSON-Lines mode in `tr_dia_mcp_bridge.py` + serialized queue/mutex, `correlation_id`, idle timeout, crash recovery, and `spawnSync` fallback in `sirag_mcp.mjs`) — cutting warm MCP latency to **`1.13 ms`** (`geolex`, `231x` faster), **`0.72 ms`** (`resolve_entity`, `764x` faster), **`1.82 ms`** (`alkp`, `135x` faster), and **`1.42 ms`** (`dia`, `227x` faster).

## 4.2.0 — Unified Release (P14 + LRA + P15 + P15B ALKP + P16 SGME V2.0 + P17 GQG) — 2026-12-16

- **Unified Mainline Reconciliation & GitHub Quality Governance (`Phase 17`, `GQG v1.1.0`):** Reconciled the local `LRA + Phase 15 + Phase 15B (ALKP)` track cleanly with `Phase 16 (SGME V2.0)` on `main` with zero data loss (`44` local stdio MCP tools, `61` specialist skills, `128` tracked methods, `16` board roles, `1,455` manifest files); onboarded `.gqg.json`, `.github/workflows/validate.yml` `concurrency` guard, `.githooks/pre-push`, and `scripts/quality-check.py`; cleared GQG secret & HTML/docs drift (`0` errors, `0` semantic drifts, `0` a11y warnings); synced all `10` agent platform manifests to `4.2.0`; and published the first permanent **GitHub Release `v4.2.0`** shipping separate downloadable `.zip` assets for every supported AI platform plus the full portable framework and optional `ALKP`/`LRA` companions with `SHA256SUMS.txt`.
- **Literature Review Assistant (`LRA 1.0.0`):** Integrated full standalone & framework-coupled literature review workflow (`integrations/literature-review-assistant/`, `193` tests, `78/79 PASS` + `P07.03` formally closed `NOT_APPLICABLE_NO_PAID_ACCOUNT`, SciFact 150-pair benchmark, live public provider probes, and Ubuntu Linux CI job `lra-linux-offline`).
- **Arabic Diacritization, Quranic Guard, Shamela Local Bridge & Open Sources (`Phase 15`):** Added lexically attested Arabic morphology rules (`QAC Split-A` `612` patterns, `0` overlap), Tanzil verification, selective academic diacritization (`D1–D5`), authorized read-only local Shamela export bridge (`scripts/shamela_bridge.py`), `30` multilingual foreign-library providers (`26/30` live PASS across `9` languages), Europe PMC JATS inspection, CSL processor (`apa`/`chicago`/`ieee`/`arabic_academic`), and Citation Card v4.
- **Extended Arabic Linguistic Knowledge Pack (`Phase 15B / sirag-alkp 2.0-M0`):** Built optional `knowledge/arabic/linguistic-pack/` (`50/50` banks `AL01..AL50`, `111` lessons, `558` atomic rule cards, `368` examples, `alkp_fts5.sqlite` with `0` drift, `132/132` held-out benchmark `Recall@10=1.0`, `Precision@10=0.9833`, live Playwright Edge UI verification, and optional `sirag-alkp-v4.2.0.zip` packager).
- **SIRAG Geospatial MCP Ecosystem (`Phase 16 SGME V2.0`, `P16.00..P16.38`):** Upgraded local stdio MCP server (`scripts/sirag_mcp.mjs`) to **`44` tools** (`sirag_geo_capabilities`, `sirag_geo_plan`, `sirag_geo_execute` + optional `io.modelcontextprotocol/tasks`), unified capability registry (`15` engines, `8` providers, `133` capabilities, `208` bindings), `SpatialTypeContract` & DAG validator, SQLite run store, geodetic precision & semantic equivalence suites, `42` geospatial recipes (`130` steps), `16` owner-project adapters, and `52/52` prior `PARTIAL_COMPOSITION` methods upgraded (`m1_partial_remaining: 0`, `E-T5` optional human validation explicitly `DEFERRED_ROADMAP`).

## 4.1.0 — Historical Unified Quality Max V2 Expansion (Phases 00–20)

- **SIRAG Geospatial MCP Ecosystem (`Phase 16 SGME V2.0`, `P16.00..P16.38`):** Upgraded local stdio MCP server (`scripts/sirag_mcp.mjs`) from `41` to **`44` tools** (`sirag_geo_capabilities`, `sirag_geo_plan`, `sirag_geo_execute` with `execute_recipe`/`execute_plan` + optional `io.modelcontextprotocol/tasks` lifecycle negotiation); added unified capability registry (`core/geospatial/capability-registry.json`: `15` engines, `8` providers, `133` capabilities, `208` engine bindings across `128` methods), policy-enforcing tool broker & supply-chain pin validator (`core/geospatial/{registry,broker,supply_chain}.mjs`), typed `SpatialTypeContract` & DAG validator (`core/contracts/geo-research-plan.schema.json`, `scripts/geo_research_plan.py`), SQLite content-addressed run store (`scripts/geospatial_run_store.py`), geodetic precision & datum transform detector (`scripts/geodesy_precision.py`), cross-engine semantic equivalence & scalable chunked compute (`scripts/semantic_equivalence.py`, `scripts/scalable_geo_compute.py`), OGC/STAC & PostGIS/SpatiaLite adapters (`scripts/ogc_stac_interop.py`, `adapters/geospatial/spatial_db_adapter.py`), optional `engineering-dev` & all `16` owner-project adapters (`adapters/owner_projects/owner_adapters.py`, `tests/test_p16_owner_adapters.py`), `42` typed geospatial recipes (`130` manual steps in `knowledge/geospatial/recipes.json`), M1 closure receipts (`execution/P16/metrics_ledger.json`: `27/28 K16 PASS`, `2,953` sources, `520` citation cards), and upgraded all **`52`** prior `PARTIAL_COMPOSITION` methods (`m1_partial_remaining: 0`, preserving `regional_validation: "SYNTHETIC_KNOWN_ANSWER_ONLY"` & `full_method_acceptance: "DEFERRED_ROADMAP_E_T5_OPTIONAL"`).

## P15 development checkpoint

- Added lexically attested Arabic morphology rules, scoped quotation protection across Word runs, and verification against registered Tanzil Simple text.
- Added candidate-source lookup, read-only searches of authorized Shamela exports, dissertation metadata discovery, rights-aware JATS inspection, and a read-only numbered citation graph for DOCX.
- The independent benchmark and release gates remain open. See [P15 evidence](execution/P15/P15_FINAL_REPORT_AR.md).


- **Core TaskContract, Compute Tiers & Lazy Discovery (`Phase 01`):** Extended `task-contract.schema.json` with `compute_tier` (`T0/T1/T2`), `compute_budget` (`auto_install: false`), `country_code`, `loaded_modules`, and `excluded_modules`; added `core/capability-discovery/extras.json` (`22` lazy extras), `selectModulesForIntent`, and read-only `scripts/capability_probe.py`.
- **Quality Max V2 & Method Matrices (`Phase 02 & 16`):** Built `Q01–Q20` registry and oracle verification harness (`>= 42,000` distinct non-leaking cases with `Q15 = 4,000` groundwater cases + `2,000`-task live JS `SIRAG-Bench` `Q08`), keeping historical `218,079` `B0+B1` runs strictly separate and `20,000` Human Gold + `E5` tiers `BLOCKED_HUMAN`. Upgraded `101` canonical methods + tracked `27` V2.0 methods (`128` total).
- **GeoLex V2, `R01–R60` Sources & `19`-Facet Indexes (`Phase 03` + Backlog Closure):** Expanded GeoLex to `20,263` concepts (`134` acronyms, `2,296` glossary terms), added TBX/SKOS/CSV/JSONL exporters, `v2_sources_r01_r60.json` (`60` curated sources + `17` GeoAI candidates), `19`-facet `knowledge/indexes/master_indexes.json`, plus dual-rater Cohen's `kappa`, `RoB 2/ROBINS-I/NOS/QUADAS-2` domain audits, CSL rendering (`apa/chicago/ieee/arabic_academic`), and QGIS `.qpt` layout export.
- **Arabic DOCX / OMML / Abjad & Universal Multilingual (`Phase 04–05`):** Added ZWNJ/Hamza Word 16.0 Abjad policy modes, OOXML OMML math serialization, `language_capability_matrix.json` covering 8 language groups (`fa/ur/he/ps` isolated from Arabic morphological rules), and non-pivot `T2` direct pair assessment.
- **All `30` Geographic Branches (`Phase 06–07`):** Authored `17` Modern Human Geography (`BR-01..16, BR-29`) and `12` Physical/Climate/Soils/Hazards/Geology/RS/Planning (`BR-17..23, BR-25..28, BR-30`) branch packs (`5,800` diagnostic checks across `29 × 200` + `8,000` water cases across `BR-24`), new equations (`E2SFCA`, Crime rate, Reilly, Efficiency Gap, Spatial Gini, Clark-Evans, Space-Time PPA, Soil balance, Hypsometry, RQD, Bouguer, MCDA), and single-spectral-index/blind-transfer guards.
- **Groundwater Research & Analytical Stack (`Phase 08–09`):** Established Groundwater Research as an independent major field (`10` subfields, `9` interconnected indexes, free from forced GIS/MODFLOW routing) alongside deterministic Theis `W(u)`, Cooper-Jacob (`ln` vs `log10` & `u <= 0.05`), Thiem, step-drawdown, recovery, `CBE%`, `SAR`, water budgets, and isolated `MODFLOW 6` manual deck probe (`4,000 / 4,000` `Q15` passed).
- **Surface Hydrology, Hydraulics, `9` Country Codes & Live `EPA SWMM 5.2.4` (`Phase 10–11`):** Enforced Routes `A–G`, `Rational`, `NRCS-CN`, `Muskingum`, `NSE/KGE` vs `R²` checks, `SA, AE-AbuDhabi, AE-Dubai, AE-other, EG, QA, OM, KW, BH` country profiles with no silent defaults, and live isolated `runswmm.exe` execution (`0.02%` flow routing continuity error; `4,000 / 4,000` combined `Q13+Q14` passed).
- **Native Desktop GIS & MGWR (`Phase 12`):** Executed live deferred Windows desktop GIS suite (`QGIS 4.2.3`, `ArcMap 10.8`, `ArcGIS Pro 3.13.7` probe, `Word COM` — `7 / 7 OK`), closed MGWR backlog with Fotheringham backfitting (`scripts/mgwr_engine.py`), and verified `2,000 / 2,000` `Q12` native GIS compatibility cases.
- **GeoAI/AlphaEarth, Cloud EO, Read-Only IoT, Security & Workbench (`Phase 13–18`):** Added baseline-first GFM registry, exact AlphaEarth `sign(q)*(q/127.5)^2` math, STAC/COG/Zarr/GeoParquet & Landsat C2 QA/scaling, 8-check read-only SensorThings telemetry QC (blocking hardware control writes), upgraded MCP server (`v4.1.0`, `39` -> `41` -> `44` tools), A2A card, `.safetensors`/`.onnx` weight guards, W3C PROV/RO-Crate/Croissant + CycloneDX SBOM, and Tab 5 V2 UI in `index.html`.

## 4.0.1 — Release preparation

- Declared the Python prerequisites for offline CI, isolated desktop-only checks, and stopped benchmark tests from rewriting the checkout.
- Enforced registry, country, year, and ambiguity checks in the place resolver. Withheld representative coordinates from source-flagged heritage entries pending review and recorded source snapshots and attribution.
- Corrected scientific-review and GIS intake routes, added a regression for changes in statistical significance, and made GeoLex indexes content-versioned outside the installation folder.
- Updated the bilingual workbench and README files with runnable examples, deep links, keyboard navigation, and current verification limits.

## 4.0.0 (Integrated Geography, Domain Packs DP-01..10 & 14 Geoscience Subtracks) — 2026-12-05

- **GeoLex Core, SQLite FTS5 & 7-Language Alignment (`P3/G2/H2 + P4/G3/H3`):** Built **`20,165`** unique schema-validated concepts across all **`23`** `primary_domain`s (including **`8,207`** geoscience concepts spanning **`14`** tracks `G-01..G-14` via Macrostrat `CC-BY-4.0`, OpenAlex `CC0`, Wikidata `CC0`, World Bank `CC-BY-4.0` EN+AR, and SIRAG editorial seeds), **`120`** disambiguated acronyms (`GCP/SVM/PC/RS/SRS/LAS/LAT/SAR/LOD/SMR/MAUP/GSSP`), FTS5 local index (`14.31 MB` JSONL, **`p50=25.27 ms` / `p95=26.44 ms`**), expanded `shared_glossary.json` to **`2,185`** 7-language alignments, expanded `ambiguity_cases.json` to **`430`** unique families (`402` safe runtime DIA seeds), and expanded `discovery-candidates.json` to **`78`** candidates across `22` themes while keeping `UNVERIFIED` live-check discipline and quarantining `GADM/WDPA/IUCN/UNWTO/AGROVOC/Tashkeela`.
- **Gazetteer & Separate Geoscience Entities (`P5/G4/H4`):** Expanded `gazetteer.json` to **`15,873`** verified entities (`4,140` Egypt, Arab/World GeoNames `CC-BY-4.0`, `1,200` Pleiades `CC-BY-3.0` HGIS places with `valid_from/valid_to`, keeping `65` verified vocalized names and abstaining on unfamiliar `قرقشندة`), built separate `geoscience_entities.jsonl` (**`4,741`** intervals & named formations), and shipped contextual `entity_resolver.py` (`G-A04` separation, `Tripoli LY/LB` & `عَمَّان/عُمَان` disambiguation, `H-A15` heritage coordinate masking).
- **45 Deterministic Equations, 34 Applied Workflows, QA Gates & 37 MCP Tools (`P6/G5/H5 + P6/G6/H6`):** Added **17 new equations** to `scripts/equations.mjs` & `domain-equations.json` (`42` domain + `3` basic = **`45`** total, `30/30` Node tests passing), built `34` workflows (`GEO-W01..18` + `HG-W01..16`), factual `ENGINE_CAPABILITIES.json` probe (`Word COM`, `ArcGIS Pro`, `Python`), deterministic `domain_qa.py` (`G-A01..30`, `H-A01..24`), methodological trap detection in `academic_rigor.mjs` (`H-A22`, `H-A03`, `G-A01`, `H-A18`, `H-A14`), lazy DP/Geoscience routing across **`61`** unchanged skills (`99.17%` role / `97.5%` mode across 120 prompts + Egyptian Arabic colloquialisms), and **`4`** new MCP tools (`sirag_geolex_lookup`, `sirag_resolve_entity`, `sirag_compute_equation`, `sirag_domain_qa` — **`37`** total MCP tools).
- **Silver, Holdout, Honest Gold Kits & Stratified Diagnostics (`P7/G7/H7 + P8`):** Built `Silver=1,996` / `Holdout=608` (`overlap=0` across all `23` domains, `14` tracks, `10` packs), exported `560` Gold specialist review CSV rows + `304` unvocalized review rows (`Gold` stays **`BLOCKED_HUMAN`**), passed `18/18` V4 diagnostic suites (`G-T01..10`, `H-T01..08`), kept `anti_stub_scan.py` at `0` findings (`338` files), and rebuilt all **`10 ZIP + 6 native`** packages & synced `.agents/skills/sirag`.

## Historical V4.1 & 0.9.0-rc Checkpoints

## Library-first geographic execution and scientific review reconciliation (local)

- Default GIS capability discovery now uses local libraries. Desktop initialization requires a selected backend.
- Validated choropleth class bounds and retained class counts for comparison with underlying values.
- Bound analysis claims to exact sentences and reviewed evidence, scoped targeted examiner critiques to a paragraph, and kept moved or insufficiently retested findings open.
- Recorded each reviewed acceptance condition in the [V4.1 requirement crosswalk](reports/V41_REQUIREMENT_CROSSWALK.ar.md).

## V4.1 implementation re-audit (local)

- Standardized the frozen Arabic sample hash across operating systems and added sentence-level F0.5 with category denominators.
- Enforced selected review layers and tightened citation, claim-support, and checklist evidence gates.
- Verified metric CRS definitions, protected existing GIS delivery records, and replaced inferred approval with file-backed checks and explicit gate statuses.
- Corrected Phase 25 pagination claims and Phase 30 defect matching.

## 0.9.0-rc (V4.1 Core & Stage 2 Plugins Complete) — 2026-12-04

- **Stage 1 Core Pushed (`b28e08e` on `main`) + Stage 2 Multi-Platform Plugins Rebuilt:** Updated all 10 platform descriptors (`portable`, `codex`, `chatgpt`, `claude-code`, `claude-ai`, `antigravity`, `cursor`, `gemini-cli`, `github-copilot`, `opencode`), marketplace manifests (`.agents/plugins/`, `.claude-plugin/`, `.cursor-plugin/`, `.github/plugin/`), `plugins/INSTALL_{AR,EN}.md`, `plugins/platforms.json`, `docs/PLATFORM_COMPATIBILITY.md`, and rebuilt all 10 tracked `plugins/packages/*.zip` archives plus all 6 native `--native` MCP plugins (`712+` manifest entries) verified via `check_skill_archives.py --native` across isolated 23-tool stdio MCP handshakes. Local host CLIs (`agy`, `codex`, `claude`, `gemini`, `copilot`, `opencode`, `agent`) were not installed on PATH on this machine (`NOT_FOUND_ON_PATH`), keeping live UI chat turns honestly marked `NOT_RUN` for `0.9.0-rc`.

- **Phases 03–10 (Knowledge Banks & Holdout Gate):** Built Arabic academic rhetoric functions (`76`), phrasebank (`309` original items), Arabic phrase frames (`84`), error-correction & valid counterexample pairs (`160` + `160`), frozen `300`-item geographic holdout (`sha256: 1117b239225adb4d29b04812363d72105858762daaaa248d80797c1a400727b2`), geospatial model/layout/palette/map/error banks, bilingual geo concept dictionary (`291` concepts + `294` CSV terms), `checkTermConsistency`, `queryAcademicAndGeoKnowledge`, and independent G1/G2 gate (`l1_precision: 1.0`, `l1_recall: 0.23`, `valid_false_alarm_rate: 0.0`, `protected_span_violations: 0`, `geospatial_selection_accuracy: 1.0`).
- **Phases 11–12 (Skills, Recipes, NL Routing & Session Charter):** Added explicit `DO NOT use` boundaries across all `60` `skills/*/SKILL.md` descriptors, created `14` deterministic task recipes (`workflows/recipes/`), `SessionCharter` + GRI schemas, and `classifyNaturalIntent` (`119/120` = `99.17%` role accuracy, `117/120` = `97.50%` mode accuracy, `39/39` = `100%` GRI intent accuracy, `20/20` charter scenarios).
- **Phases 13–17 (Multi-Layer `L1–L5`, Numerics, Citations, Advisor):** Added `WP-01..10` weak-paragraph detection, `citation_integrity.mjs` (`60`-ref `N6` + `N7–N8` gates), SciPy+GRIM `numeric_consistency.py` (`64/64` cases), `advisor_engine.mjs`, and 6 new MCP tools (`sirag_lookup_knowledge`, `sirag_term_consistency`, `sirag_session_charter`, `sirag_numeric_consistency`, `sirag_multi_layer_review`, `sirag_examiner_review` — `23` total declared MCP tools in `scripts/sirag_mcp.mjs`).
- **Phases 18–27 (GRI, Desktop GIS, Supervision S, Examiner E, Long Docs, E2E DOCX):** Added real desktop adapters running isolated checks on ArcMap `10.9.1` (`ArcInfo`, Py `2.7.18` -> `PASS`), QGIS `4.2.3-Belém do Pará` (`Qt6` -> `PASS`), and Python `GeoPandas`/`SciPy`/`PyMuPDF` (`PASS`), with `ArcGIS Pro` honestly blocked (`TIMED_OUT`), zero-orphan `geospatial_delivery.py` (shapefile sidecars + log-derived `EXECUTION_GUIDE.ar.md`), Supervision `S`, Examiner `E` (`RECONCILED_R_PLUS_E`), `202`-page `25`-defect stress test, and assembled Arabic DOCX+PDF E2E verification (`soffice: None`, `win32com: False` -> native Word conversion stays `NOT_RUN`).
- **Phases 28–33 (Workbench, Cross-Role Suite, 50p Benchmark, Core Docs):** Updated `index.html` (`wbDialogueMode` + `Delegated`), verified `41/42` (`97.62%`) on Phase 29 cross-role scenarios + viva defense refusal, verified Phase 30 `50`-page `60`-defect benchmark + Blind `R` vs `R+E`, synced `standalone/SKILL.md` -> `SKILL.md` (`0.9.0-rc`), and updated `README.md` (`<= 150` lines), `README.ar.md`, and Phase 33 guides.

## V4.1 core development in progress

- Scoped grammar-only advisory sessions to the applicable research roles and required version-bound local evidence for a research role to report PASS.
- Extended shared Arabic grammar candidates for a dual noun after the locative `بين` and for `يدرسون` after `لم`, with source locators and regression examples.
- Indexed the supplied plan and staged 206 Atlas discovery records for comparison with the existing integration catalog. Review status and native fixture evidence appear in the implementation tracker.

## 0.2.0-dev — 2026-11-30
Expanded 54 specialist procedures and 29-mode router; shared research contracts; local catalog, scientific functions, optional DOCX/GIS adapters; domain guides, templates and examples; seven generated portable ZIPs; initial CI and traceability. Acceptance remains partial.

## 0.1.0-dev
Initial identity, scope, portable guidance and candidate registry.

### 0.2.0-dev — native extension update

- Added and tested local document extraction, OOXML revision markup, GeoTIFF slope/D8/overlay, directed GeoPackage network and Arabic choropleth PNG tools.
- Seven native fixture checks passed; initial map font defect corrected and final preview inspected.
- Full scientific acceptance, licensed host testing, and final licensing remain open.

### 0.2.0-dev — remaining scenario foundations

- Added DD/DMS axis validation, symbol crosswalk/compatibility, approximate palette accessibility screening, consent-gated author profile, authenticity review and unknown-method planning.
- Added external integration preflight, conflict handling, publication screening, field privacy, safe output version suggestions and evidence-linked descriptive analysis.
- Added and locally tested five DOCX review modes and preservation of classic comments; created and tested the 17-folder descriptive research project with 11 checksummed artifacts.
- Inspected actual pinned FGDC style metadata without copying symbols/fonts. All 60 acceptance scenarios now have partial evidence; no end-to-end acceptance claimed.

### 0.2.0-dev — prior-batch audit and multilingual research

- Rechecked 50 tracked JS test bodies; corrected stale capability/usage guidance.
- Rebuilt English README with bilingual opening identity; added independent research/source/search/review/output languages and regenerated portable packages.
- Reviewed section-19 candidate README and root license indications; added local multilingual reference exports and screening/citation network helpers.
- Updated bundle allowlist and specialist links. Full acceptance remains partial.

### 0.2.0-dev — expanded scientific analysis

- 101 method entries across 20 analysis families, dynamic lexical discovery, structural preflight.
- Added 25 geographic domain equations, numeric terrain and spectral helpers, TOPSIS, sensitivity and validation.
- Tested real synthetic NetCDF, raster alignment, Welch, polygon overlay/join and mixed-format metadata readers; added local provider adapters and reviewed official documentation.

### Field, spatial services, climate and hydrology continuation

- Added thirteen optional numeric CLI operations and sixteen tracked fixture cases, rechecked in V8.
- Updated nineteen method index entries with bounded implementation paths and supplemental source references; 46 entries remain discovery-only.
- Reconciled draft MethodCard source schema and updated specialist workflows, manifest, README and evidence reports. No full scenario or host acceptance claimed.

## Spatial weights and fuzzy overlay continuation

- Five new bounded CLI operations for planar distance, observed nearest-neighbor distances, distance-band weights, analytical Gi* scores and fuzzy overlay.
- 7 exact V8 fixture bodies passed; native Node, complete GIS execution, significance testing and scientific acceptance remain NOT_RUN.
- Updated five method records; current statuses: {"NATIVE_CODE_PREEXISTING":2,"NATIVE_FIXTURE_TESTED":9,"DISCOVERY_REQUIRED":41,"NUMERIC_TESTED":32,"PARTIAL_COMPOSITION":17}. No full scenario promoted. Full package allowlist updated; actual ZIP regeneration remains open.
- See [guide](../docs/SPATIAL_WEIGHTS_EXTENSIONS.md) and `reports/spatial-weights-extension-evidence.json`.

## Full CI verification and school workflow continuation

Baseline native CI confirmed: 137 Node PASS, Python 7 PASS/16 SKIP, framework 288 entries built (run 46430067622). Added local school accessibility project, known-answer tie/bridge/unreachable and rerun fixture, native CI job with explicit failure on skipped tests, and isolated package verification/artifact upload. New batch CI pending until verified. See [audit](../reports/continuation-audit-2026-11-30.md), [school workflow](../docs/SCHOOL_ACCESSIBILITY_PROJECT.md) and baseline evidence JSON. Actual host, regional and scientific acceptance remain open.

## Confirmed full fixture CI and advanced geography

GitHub run 46431133094 on commit `70d9296b0fbc7ed6c35a07ef72342b1eec28427a`: 137 Node tests passed; all 24 native Python tests passed without skips, including the end-to-end local school fixture (T28/T29/T47 technical workflow). Full 295-entry framework built, standalone/framework verified after extraction outside checkout, development artifact 15384863056 uploaded. Source plan blob exactly matches owner attachment (dd853a39b013f4bb06cffe40e6b3d2029bd31d3d). Earlier YAML failure 46431056847 was corrected. These are actual CI results, not a claim of native commercial or agent host acceptance.

Added nine geographic adapters (ten method index entries) with eight new test bodies. New CI execution pending. Current counts: {"NATIVE_CODE_PREEXISTING":2,"NATIVE_FIXTURE_TESTED":9,"DISCOVERY_REQUIRED":31,"NUMERIC_TESTED":32,"PARTIAL_COMPOSITION":27}. No complete scientific scenario promoted. See [guide](../docs/GEOGRAPHIC_NATIVE.md) and `reports/confirmed-native-ci.json`.

## Native geography verification and document/contract continuation

Run 46431848749 (commit `fe7d624058b578e135166031ca39362111046578`) passed 137 Node and 32 native Python tests, zero native skips; artifact 15385315529. Prior LST benchmark failure corrected and independently recalculated. Updated method statuses: {"NATIVE_CODE_PREEXISTING":2,"NATIVE_FIXTURE_TESTED":14,"DISCOVERY_REQUIRED":31,"NUMERIC_TESTED":32,"PARTIAL_COMPOSITION":22}. Added read-only PDF corpus scanner, optional local-only image-page OCR policy, 100-PDF fixture, ten schema checks and draft index validation; new CI pending. School manifests now implement artifact/run contract fields. Routing updated in eight existing specialists plus document intelligence; packaged the CI direct dependency list. See [PDF corpus](../docs/PDF_CORPUS.md) and `reports/confirmed-geographic-ci.json`. Actual OCR recognition quality, scientific and host acceptance remain open.

## Document CI confirmation and applied geography continuation

Run 46433203107 confirmed 137 Node and 36 native Python tests, zero native skips. 100-PDF coverage fixture and 10 schema definitions / 101 draft cards passed after correcting seven legacy records. Artifact 15385306828. New bounded applied geography components: 10 JSON operations, 2 GeoTIFF operations, 18 method mappings (including existing tested components). New CI pending. Current statuses: {"NATIVE_CODE_PREEXISTING":2,"NATIVE_FIXTURE_TESTED":14,"PARTIAL_COMPOSITION":40,"NUMERIC_TESTED":32,"DISCOVERY_REQUIRED":13}. Scientific sources, real regional validation and native host acceptance remain open. See [applied geography](../docs/APPLIED_GEOGRAPHY.md) and `reports/confirmed-document-ci.json`.

## Applied geography verification and advanced spatial continuation

Run 46433932220 passed 147 Node and 38 native Python tests, zero native skips; artifact 15386426435. Added five bounded advanced spatial operations; 8 of 101 methods now remain discovery-only, scientific acceptance remains open. See `docs/ADVANCED_SPATIAL.md` and `reports/confirmed-applied-ci.json`. New batch CI pending.

## Verified continuation checkpoint — 2026-11-30

Run [46434590073](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/46434590073) for `8d7e8070f2c24dcf40d4ae42b83c3c8a50fe0150`: 147 Node and 43 native Python tests passed; no native skips or failures. Development ZIP artifact 15386902430, 315-entry framework, isolated extracted archive verification passed. These replace earlier pending-CI notices for the advanced spatial batch, not the remaining scientific or platform acceptance gates. Current method coverage: 2 preexisting native mappings, 14 native fixture-tested, 32 numerical fixture-tested, 45 partial compositions, 8 discovery-only. Remaining discovery-only: spatial regression, flood, desertification, coastal risk, classification, viewshed, random forest, XGBoost. A partial component is not a completed scientific method or acceptance scenario. Continue original master plan without treating this checkpoint as a release. Evidence: `reports/confirmed-advanced-spatial-ci.json`.

## Verified continuation checkpoint — 2026-11-30

Run [46438859658](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/46438859658) verified 162 Node and 53 native Python tests (215 distinct tests; 0 native skips). The full development bundle contained 375 entries. The offline job intentionally lacked native dependencies; the separate native job exercised all cases. Evidence: [confirmed-native-workflow-ci.json](reports/confirmed-native-workflow-ci.json).

Structure: 140 planned entries, 138 present; LICENSE awaits owner approval and dist is generated/gitignored. All 54 specialists retained. Method cards: 101 have algorithm/formula, units, parameters, synthetic examples and related fixture pointers; 16 native fixture-tested, 32 numeric-tested, 53 partial compositions; no method classified solely as discovery-required, but scientific discovery and independent full-text review remain open. 0 full scientific scenario acceptances. General numeric workflows and 18 native GIS file adapters are not limited to schools. This checkpoint does not certify ArcGIS, QGIS, Word, external integrations or platform installation. Later commits require separate CI.

## Phase 1 UX, triggering, branding & Pages portal — 2026-12-02

- Enriched `standalone/SKILL.md`, `SKILL.md`, and five key sub-skills with bilingual triggers, Quick Intent-to-Action Routing, and the Source & Portal Report Protocol.
- Added the approved banner (`SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.png`) to the top of `README.md` and `README.ar.md`, and updated `assets/brand/README.md`.
- Created the interactive GitHub Pages workbench (`index.html` + `.nojekyll`) using the official SIRAG palette and brand kit assets.
- Added `.gitattributes`, deterministic LF normalization in `scripts/build_skill_bundle.py` and `scripts/check_skill_archives.py`, `scripts/install_local_skill.py`, workspace `.agents/skills/sirag` staging, 6-addenda tracking in `scripts/acceptance_snapshot.mjs`, updated manifests, and rebuilt all 7 tracked archives in `plugins/packages/`.

## Phase 2 cognitive academic core & open-science discovery — 2026-12-02

- Added `knowledge/disciplinary-guides/academic-formats-and-scientific-rigor.md` and `scripts/academic_rigor.mjs` (`auditSourceReport`, `auditAcademicText`), enforcing domain layer decomposition, 3-tier access classification, genre scaffolding, and anti-fluff academic register across `standalone/SKILL.md`, `SKILL.md`, and specialist skills.
- Added `discoverOpenAlex`, `discoverDoaj`, and `discoverLiteratureMulti` in `scripts/literature_discovery.mjs` and executed live metadata benchmark (`reports/phase2-live-literature-benchmark.json`).
- Expanded `libraries/data-source-registry/discovery-candidates.json` to 47 records with `access_tier` and aviation geospatial sources, added `examples/aviation-source-report-sample.json` + `docs/AVIATION_SOURCE_REPORT_GUIDE.md`, and upgraded `index.html` with Academic Genre and Access Tier filters.

## Phase 3 integrated research institute, rhetoric/syntax & page budget — 2026-12-02

- Added `knowledge/disciplinary-guides/arabic-rhetoric-syntax-morphology.md` and extended `scripts/academic_rigor.mjs` (`detectRhetoricAndSyntaxAlerts`, `planPageBudget`, `buildSourceLearningMatrix`) and `scripts/operation_registry.mjs` (`pageBudgetPlan`, `sourceLearningPlan`), wired into `standalone/SKILL.md`, `SKILL.md`, `skills/scientific-writing/SKILL.md`, `skills/arabic-proofreading/SKILL.md`, and `skills/english-proofreading/SKILL.md`.
- Added `scripts/rigor_to_docx.py`, `tests/test_rigor_to_docx.py`, `examples/phase3-institute-paper-fixture.json`, and `wbMaxPages` max-page budget controls in `index.html`.
- Added zero-dependency stdio MCP server `scripts/sirag_mcp.mjs` (`tests/integration/sirag-mcp.test.mjs`) and platform plugin adapters across `plugins/` (`antigravity/plugin.json` + `mcp_config.json`, `claude-code/.claude-plugin/plugin.json` + `.mcp.json`, `claude-ai/claude_desktop_config.json`, `codex/plugin.json` + `.mcp.json`, `chatgpt/custom-gpt-instructions.md` + `openapi-actions.json`, `cursor/mcp.json`, `portable/gemini-extension.json`), upgraded `index.html` to a domain-agnostic fill-in-the-blank Prompt Blueprint Workbench with full uncropped banner display, and documented platform chat invocation (`/` / `$` / `@`).

## 0.4.0-dev — Phase 4 interactive dialogue, unified DOCX redline & 10-platform distribution — 2026-12-02

- **Two-way dialogue & unified brain:** Added `knowledge/disciplinary-guides/interactive-research-dialogue-engine.md` (`Quick / Guided / Expert`, Goal-First Understanding Card, bidirectional turns, delegation), upgraded `core/role-router/advisory-session.mjs`, `scripts/advisory_session.mjs`, `standalone/SKILL.md`, `SKILL.md`, and specialist workflow skills (`tests/documents/advisory-dialogue.test.mjs`).
- **Unified DOCX redline & shared rhetoric engine:** Created shared rules `knowledge/terminology/arabic-rhetoric-syntax-rules.json` + `scripts/unified_docx_review.py` supporting `audit`, `mark-red` (`#C00000` cross-run without altering body wording), `red-comments` (`word/comments.xml`), `track`, `corrected-copy`, `corrected-paragraphs`, external AI finding merging, and SHA-256 original file protection (`tests/test_unified_docx_review.py`).
- **Configurable font profiles & style extractor:** Preserved `fallback_ar` and added 8 bilingual profiles in `templates/academic-documents/profiles.json`, LTR support in `scripts/create_academic_docx.py`, `--profile` / `font_overrides` / `font_availability_notice` in `scripts/rigor_to_docx.py`, and `scripts/extract_style_profile.py` (`tests/test_extract_style_profile.py`).
- **Expanded MCP (10 tools), 10 platform bundles & interactive portal UI:** Extended `scripts/sirag_mcp.mjs` with `sirag_advisory_session`, `sirag_review_manuscript`, and `sirag_build_formatted_docx`; added `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, `.cursor-plugin/marketplace.json`, `.github/plugin/marketplace.json`, `plugins/{gemini-cli,github-copilot,opencode}/`, `plugins/INSTALL_{AR,EN}.md`, `docs/PLATFORM_COMPATIBILITY.md` 5-stage matrix, updated `scripts/install_local_skill.py`, rebuilt 10 ZIPs in `plugins/packages/`, upgraded `index.html` + `reports/PHASE_04_FINAL_ACCEPTANCE.md`, and added open-source MIT `LICENSE` (`LICENSE`) per owner authorization.

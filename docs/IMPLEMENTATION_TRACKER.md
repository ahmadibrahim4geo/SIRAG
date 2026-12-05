# Implementation tracker

## 4.0.1 core and workbench

Release preparation fixes install prerequisites, explicit place and period matching, unresolved toponyms, and statistical-significance reversals. The bundled gazetteer withholds coordinates for 136 records flagged for heritage review. The searchable inventory still contains the 608 stratified sample records. Scientific and human language acceptance remain open.

The workbench uses the existing brand assets. Modern Web Guidance 1.0.1 guides `tabs`, `navbar`, and `accessibility` informed the section links, explicit keyboard activation, focus visibility and page structure. The local UI/UX Pro Max lookup covered unobscured focus and keyboard navigation. The browser verified Arabic RTL and English LTR, keyboard tab activation, the browser back action, and the layout at a 390 px viewport. Local commands in the updated README and workbench were executed against the bundled inputs.

The distribution review added validation on pull requests into `main` and enabled Bash pipeline failure propagation for package builds. The standalone and framework verifier compares every entry with the checkout before running bundled tests. A fixture covers rejection of a changed knowledge file before execution. The workbench and bilingual distribution guides use the public portable download paths and document the 14-day retention period for signed-in GitHub Actions downloads.

## V4.0 Unified Geography & Geoscience Integration — 5 December 2026

- **Architecture & Contracts (`P0–P2`):** Created `core/contracts/*.schema.json` (`geolex-concept`, `domain-pack`, `geoscience-entity`, `gazetteer-entity`), `knowledge/geolex/policies/governance.json`, license quarantine (`GADM`, `WDPA`, `IUCN`, `UNWTO`, `AGROVOC`, `Tashkeela`), `knowledge/domains/domain-registry.json` + `DP-01..10.json`, and `knowledge/geoscience/tracks.json` (`14` tracks `G-01..14`). See [SIRAG_V4_EXECUTION_TRACKER.md](../reports/SIRAG_V4_EXECUTION_TRACKER.md).
- **Unified GeoLex, Gazetteer & Geoscience Entities (`P3–P5`):** Built `knowledge/geolex/concepts.jsonl` (`20,165` concepts, `14.31 MB`, `8,207` geoscience concepts, `120` acronyms, FTS5 index `index.sqlite` build `422.41 ms`, `p50=25.27 ms` / `p95=26.44 ms`), `shared_glossary.json` (`2,185` entries across `7` languages), `gazetteer.json` (`15,873` entries incl. `14,607` GeoNames CC-BY-4.0 & `1,200` Pleiades CC-BY-3.0 HGIS with heritage masking), and separate `geoscience_entities.jsonl` (`4,741` units, `G-A04`).
- **Equations, Workflows, Router & 37 MCP Tools (`P6`):** Expanded to `45` equations (`42` domain + `3` core), `34` V4 workflows (`18` geoscience + `16` domain packs), `78` discovery candidates (`22` themes), lazy `DP-01..10`/`G-01..14` routing across `61` skills / `30` modes, and `37` MCP tools in `scripts/sirag_mcp.mjs`.
- **Stratified Holdout & Diagnostics (`P7–P8`):** Built `1,996` silver + `608` holdout (`overlap=0`), `560` human review templates (`BLOCKED_HUMAN`), and passed `18/18` `G-T01..10 + H-T01..08` diagnostics.

## Editorial and research workflow checkpoint — 4 December 2026

The [editorial backlog execution record](../reports/SIRAG_EDITORIAL_AND_RESEARCH_BACKLOG.ar.md) records tested Arabic command routing, translation assurance, scoped Word edits, arXiv and STROBE support, and observed results for each of the 14 editorial requirements. The library contains 121 references and 32 passage reviews. Independent language acceptance and broader real-manuscript coverage remain open.

## Reference library and academic execution evidence — 4 December 2026

The [parts 1 and 2 execution report](../reports/V41_PARTS_1_2_EXECUTION.ar.md) records 119 indexed publications and 30 section-reviewed cards with contextual lookup, live reference identity checks, four reporting guides, a 319-page thesis coverage run, version-bound supervision, and two native Word indexing fixtures. Section §8.5's initial numeric targets passed. Independent linguistic evaluation and broader scientific and institutional acceptance remain open. The [earlier reference audit](../reports/V41_REFERENCE_LIBRARY_CONTINUATION.ar.md) documents the starting corpus and its discovery queries.

## Library-first GIS and requirement crosswalk — 4 December 2026

The [owner clarification](GEOSPATIAL_RESEARCH_INTELLIGENCE.md) applies to default execution and makes desktop backend verification conditional on the requested task. The [requirement crosswalk](../reports/V41_REQUIREMENT_CROSSWALK.ar.md) records GIS workflow evidence, scientific and language checks, review and examination coverage, and the gates that remain open. The current worktree includes a library-only map and table fixture, exact-sentence scientific evidence preflight, scoped examiner review, and conservative post-edit rechecks.

## V4.1 implementation re-audit — 4 December 2026

The [stage-by-stage re-audit](../reports/V41_IMPLEMENTATION_REAUDIT.ar.md) records the current worktree and remaining release gates. Overall acceptance is `PARTIAL`. The [CI run for the published baseline](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/47307271772) recorded two failed jobs and a successful synthetic document-rendering job. Local corrections distinguish whole-sentence screening, source and claim review, artifact readback, and independently evaluated outcomes.

## V4.1 Stage 1 and Stage 2 historical checkpoint — 4 December 2026

- **Stage 1 Core Pushed to `main` (`b28e08e`) & Stage 2 Plugins Verified:** Updated all 10 platform adapters, 4 marketplaces, `INSTALL_{AR,EN}.md`, `platforms.json`, `PLATFORM_COMPATIBILITY.md`, and `plugins/full-bundle-files.json`; rebuilt all 10 `plugins/packages/sirag-<platform>-dev.zip` archives and verified isolated `--native` extraction + 23-tool MCP runtime across all 6 native bundles. See [PHASE_31_PLATFORM_ACCEPTANCE.md](../reports/PHASE_31_PLATFORM_ACCEPTANCE.md) and [FINAL_V41_ACCEPTANCE_REPORT.md](../reports/FINAL_V41_ACCEPTANCE_REPORT.md).

- **Component evidence for Phases 00–30:** Knowledge banks, 14 recipes, 23 MCP tools, routing, numeric tests, and review fixtures are recorded in the phase reports. The re-audit supersedes the earlier acceptance claims for the citation, document length, geospatial delivery, and Phase 30 benchmarks.
- **GRI Runtime Verification:** Real execution passed on ArcMap `10.9.1` (`arcpy` Python 2.7), QGIS `4.2.3-Belém do Pará` (`Qt6`), and Python `3.14.7` (`geopandas`/`matplotlib`/`pymupdf`/`python-docx`) with shapefile sidecars and zero-orphan manifest (`scripts/geospatial_delivery.py`). `ArcGIS Pro` timed out (`BLOCKED`); native LibreOffice/Word COM conversion stayed `NOT_RUN` (`soffice: None`, `win32com: False`).
- **Core Sync & Documentation:** Regenerated `SKILL.md` (`v0.9.0-rc`) from `standalone/SKILL.md`, refreshed `README.md` (`<= 150` lines), `README.ar.md`, and `docs/{LIMITATIONS,GEOSPATIAL_RESEARCH_INTELLIGENCE,ARCGIS_DESKTOP_COMPATIBILITY,EXECUTION_GUIDE_GENERATION}.md`. See [BENCHMARK_REPORT.md](../reports/BENCHMARK_REPORT.md).
- **Stage 2 Platform Packages:** Multi-platform manifest updates and rebuilt native/portable ZIPs follow immediately after the Core push to `main`.

## V4.1 — development checkpoint, 4 December 2026

The current development specification is the owner-supplied V4.1 plan, identified by its SHA-256 in the [Phase 00 audit](../reports/PHASE_00_FINAL_ACCEPTANCE.md). Local baseline and GitHub `main` matched at `d01d534`. The [capability crosswalk](PLAN_V3_RECONCILIATION.md) and [reference review](../reports/PHASE_01_FINAL_ACCEPTANCE.md) record partial coverage. Existing acceptance obligations remain in force.

- Inventoried 60 skill files, 29 router modes and 206 discovery-only Atlas entries. Kept the existing catalog resolver and recorded exact discovery links and possible name overlaps. Atlas access, upstream review and license coverage remain partial.
- Corrected narrow grammar review routing and gated research-board PASS on a readable, hash-bound result scoped to the active input. Legacy free-text role observations remain inspectable as partial.
- Expanded two Arabic grammar cases in the shared rules and added source-located lookup, a claim-strength preflight, and eight original phrase frames with explicit evidence conditions. Added exact-span F0.5 and clean-case false-alarm reporting. [Evidence through Phase 06](../reports/PHASE_06_FINAL_ACCEPTANCE.md)
- Ran native synthetic metric buffer checks through ArcMap 10.9.1 and QGIS 4.2.3. Current evidence covers these specific processing tools, with further native integration and cartographic acceptance open.
- Passed 254 Node tests and all 144 checks of the strict local Python fixture runner without skips. Visually inspected the synthetic Arabic choropleth. ArcGIS Pro ArcPy initialization failed on the Windows host.
- Regenerated the root skill from the standalone source and verified an in-sync installation in the project's Skills folder.
- Core acceptance and publication remain pending. Independent language evidence, remaining sources and the later research, document and GIS workflows require their own gates. Platform package rebuilding and compatibility runs follow the accepted core push.

## Academic products and research board checkpoint

| Area | Observed evidence | Remaining coverage |
|---|---|---|
| Researcher dialogue | MCP production fixtures accepted a researcher-approved outline in an evidence-gated Arabic DOCX, blocked a conflicting genre, blocked out-of-scope discovery, and filtered approved edits. A session-bound grammar correction changed one selected paragraph and preserved the original file hash. Role observations are versioned. | Cross-host model evaluation on held-out natural-language tasks. |
| Reference folders and academic output | Local tests checked authorized file identity, Arabic paths, exact line locators, excerpt limits and source preservation. Word 16.0 rendered a three-page Arabic test chapter with the supplied name on the cover. Independent PDF readback checked two TOC rows, their printed labels and linked headings. An unspecified DOCX author remains blank. The advisory session passed an approved Arabic-path DOCX template to final assembly. Readback recovered the supplied font, body and heading sizes, spacing, page width and margin. The builder refused changed input and conflicting overrides. | Multiple-section and broader institutional formats, large corpora and thesis layout acceptance. |
| Data-source products | Both outputs were assembled after consulting provider documents for an elevation example. The sample indexed three products, two with documentation reviewed and one explicitly unverified after a provider outage. Cost and commercial rights appeared separately. | Dataset download, area-specific completeness and reproducibility for scientific use. |
| Arabic review | Regression tests covered jussive forms, dual inflection, number agreement, protected quotes and the distinction between causal certainty and grammar. A versioned DOCX edit changed only the selected paragraph. The other paragraph and the original SHA-256 were preserved. References are cited in the review guide. | Independent expert labels at scale, and optional morphology model evaluation. |
| Web workbench | Chrome 158 at 390 px and 1440 px exercised RTL/LTR, keyboard tab focus, product and scope controls, links and catalog search. No initial catalog JSON was fetched. Each data tab fetched its own catalog once. | Additional browser engines and measured field performance. |
| Distribution and regression | 229 Node cases passed in the document environment. Its Python suite passed 73 of 135 and skipped 62. In the preceding checkpoint, ArcGIS Pro Python passed 88 of 135 and dependency-free Python passed 21 of 135. The ten platform ZIPs use canonical skill bytes. | Platform-specific installation permissions, clients and dependencies where absent. |

Word 16.0 independently opened a one-page Arabic proposal produced from the template route. It reported a 566.95 pt page width and 96.4 pt right margin, matching the 20 cm and 3.4 cm fixture. The exported PDF contained the approved heading and body, used Traditional Arabic for the Arabic text, and passed a visual inspection of that page. The fixture establishes the supported formatting settings for one single-section sample.

Live DataCite title search for `reading comprehension` returned 262 indexed matches at the time of the test and three records on the requested first page. All three returned titles contained the phrase and two had the same title under distinct DOIs. Live NASA CMR returned three NASADEM collection records. A source report used reviewed NASADEM distributor documentation and retained one education record as catalog metadata with unknown access and rights. The final grouped index contained both records, and the report preserved both catalog IDs and approved query digests. The test used public metadata only. [DataCite query syntax](https://support.datacite.org/docs/queries) · [NASA LP DAAC licensing explanation](https://forum.earthdata.nasa.gov/viewtopic.php?t=5421)

The Arabic review fixture now contains 44 cases with 20 exact grammar replacements and two exact spelling replacements. The version-bound DOCX fixture applied two grammar edits and preserved an out-of-scope paragraph, a spelling candidate in the selected paragraph, an exact quotation, a numeric value and the original SHA-256. Word 16.0 read back both expected paragraphs exactly, and its one-page PDF was visually inspected. The JavaScript fallback returns explicit candidate spans and replacements. The 237-pair A7’ta calibration reached nine exact sentences, up from eight at `3d7459f`. [Arabic review evidence](ARABIC_LANGUAGE_REVIEW.md)

One advisory-to-DOCX test extracted an approved Arabic chapter and three local heading levels from a larger outline. Actual DOCX readback matched the selected titles and excluded an out-of-scope chapter with a duplicate subheading. It blocked reordered material, unknown selections and a selection invalidated by a changed heading ID. The result chapter remained a separately labeled outline link, and an invented result locator failed the evidence gate. A separate Arabic fixture opened in Word 16.0 with headings at levels 1, 2 and 3. Its one-page PDF was visually inspected, and independent text extraction confirmed all three selected headings and the absence of the four excluded headings.

The [research production guide](RESEARCH_PRODUCTION_ROUTES.md) documents the 17 MCP tools and the new paths. The standalone workflow uses actual tools available on its host. Platform archive verification and native host capability are distinct checks.

Six host-specific development packages now include the local MCP runtime. All six passed the isolated package smoke test with an explicit authorized research workspace. On Windows, the native Codex CLI installed SIRAG, recognized its packaged skill and ran the local elevation catalog tool through the host's MCP connection. [Compatibility matrix and limits](PLATFORM_COMPATIBILITY.md)

Gemini CLI `0.72.0` installed the native extension in an isolated Windows profile, discovered the byte-identical canonical skill and connected to its bundled local MCP server. Model-driven invocation remains unverified. [Compatibility matrix](PLATFORM_COMPATIBILITY.md)

Antigravity CLI `1.5.22` detected that the original 54,499-byte skill body exceeded its 24,000-byte load limit. The portable archive and native plugin now carry one compact entry and the full canonical workflow beside it. The native validator passed in strict mode. Isolated installation registered the skill and the declared MCP server, and the installed workflow matched the canonical SHA-256. [Compatibility matrix](PLATFORM_COMPATIBILITY.md)

Copilot CLI `1.0.119` installed from the shipped repository marketplace. A separate scripted loopback test started the registered MCP server in the CLI, loaded the packaged skill into the tool context and retrieved a `PLAN_ONLY` response through a native tool call. Regular model behavior remains outside this test. Claude Code `2.1.335` installed from its local marketplace and connected to the packaged MCP server. The Claude package now exposes one canonical slash name and a distinct review command. [Copilot installation](../plugins/github-copilot/README.md) · [Claude Code installation](../plugins/claude-code/README.md)

Cursor CLI `2026.12.02-8b70b6c` on Windows approved the project MCP configuration, reported the extracted server as ready, and listed all 17 tools. Cursor desktop `3.32.25` loaded the native archive in a network-disabled Windows Sandbox with no project MCP configuration. Its workbench registered the packaged MCP server, then failed to connect to the Cursor service, and chat showed the sign-in screen. The package's skill bytes matched the published canonical file. Skill invocation and desktop tool execution remain open. [Cursor setup and evidence](../plugins/cursor/README.md#windows-verification)

GitHub Actions passed the offline, native fixture and academic-render jobs at `21ce6d5`. OpenCode Desktop v2.4.3 on Windows registered `sirag` from the shipped archive, read its current body and connected to the local MCP server in an isolated project. Model-driven execution remains unverified. [GitHub Actions run](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/46935138048) · [Compatibility matrix](PLATFORM_COMPATIBILITY.md)

On a targeted 30-case [Arabic syntax regression fixture](../tests/fixtures/arabic-syntax-context-cases.json), the published `58907b6` baseline identified 2 of 15 grammatical spans and flagged two valid phrases. The updated review identified all 15 spans, matched all 15 expected replacements and flagged no valid phrase in the fixture. It also retained the separate scientific review finding without a proposed rewrite. This synthetic comparison covers named constructions and boundary cases. Evaluation on independently annotated academic manuscripts remains open.

The ZAEBUC student-essay test split yielded 40 exact orthographic suggestions, up from 9 at `b9b699f`. The A7’ta press calibration matched 8 of 237 corrected sentences, with no grammar alerts on their reference counterparts. The nine published geography PDF pages used for screening have no independent error annotations. A separate integration test bound a pasted excerpt to its dialogue version and rejected changed text or an expanded category. [Arabic evaluation and methods](ARABIC_LANGUAGE_REVIEW.md#مقارنة-خارجية-للقواعد)

## Continuation acceptance checkpoint

| Item | Executed evidence | Remaining acceptance |
|---|---|---|
| Arabic indexes and chapter numbers | Word 16.0 rendered the six-page sample with Roman preliminaries, ten checked index rows and three cross-references. A seven-page Abjad mutation moved seven destinations. All ten rows and three references were checked again, and the visible preliminary label was أ. | Institutional and multi-page list acceptance |
| Citation preservation | Word refresh preserved two seeded Zotero-compatible citation and bibliography field codes and cached results in both runs. | Live Zotero and CSL import/formatting. Zotero was unavailable in the inspected installations. |
| Scientific report | An open Natural Earth 2019 sample was processed to a GeoPackage, map and evidence-gated Word/PDF report. Independent geodesic area checks agreed within 0.1%. The three reported densities and the map's rendered placement were checked. | Broader domain applicability and publication review |
| Arabic review | Local exact-span/category benchmark on 32 calibration cases and 12 separate synthetic cases. Calibration spelling retrieval improved from 2/10 to 10/10. The separate set retrieved 3/6 spelling labels. | Independently annotated research manuscripts and broader lexical coverage |
| Public literature and metadata | Known PRISMA DOI recovered among live search candidates. Crossref matched its metadata. The known retracted example returned distinct correction and retraction DOIs and an explicit retraction signal. | Full-text review and synthesis for a specified research question |
| Model host | Synthetic Codex CLI connection succeeded. A local pre-classified routing benchmark matched 12/12 cases in both the baseline and current router. | Model comparison was blocked by automatic review because it would transmit the local skill snapshots to the service. The local check covers routing of declared modes only. |

The final local suites passed 220 Node tests. Python passed 67 of 129 cases in the document environment and 84 of 129 in the scientific environment, with the other cases skipped for their available dependencies and configuration. Evidence files are in `dist/sirag-continuation-proof` in the validating workspace.

## Research production checkpoint

Working tree based on `18d981e`. [Production routes and twelve acceptance cases](RESEARCH_PRODUCTION_ROUTES.md).

- **Verified in fixtures.** Evidence-gated Word assembly binds the approved outline and exact paragraphs, rejects stale evidence and preserves explicit figures and references. The raw text and DOCX review paths honor selected categories. The discovery merge preserves retraction signals independently of provider order and flags DOI-less identity candidates. Windows built the full framework without hard links.
- **Executed against live providers.** One public query returned two candidates each from Crossref, OpenAlex and DOAJ. Full-text evidence, pagination and research completeness remain outside that connectivity check.
- **Executed in Word 16.0.** The Arabic report fixture stabilized in two refresh iterations, with three printed pages. Independent PDF readback checked five contents/table rows and their linked targets, and visual inspection confirmed the corrected RTL body headings. The built-in list layout still places entry titles on the left and page numbers on the right. A separate Arabic spelling fixture passed native acceptance and rejection of tracked revisions and preserved numeric tokens and source hashes.
- **Component suites.** 219 Node tests passed. Out of 126 Python cases, the document environment passed 64 and skipped 62. The scientific Python environment bundled with ArcGIS Pro passed 79 and skipped 47. It exercised the school network known-answer fixture and Natural Earth consistency checks. It also exposed and confirmed the repair of a SciPy 1.14 ANOVA compatibility issue. The authorized Atlas snapshot produced 206 candidates, including 36 under literature and evidence. External skills remain reference-only.
- **Outstanding.** Full host benchmarking, multi-section thesis acceptance, Arabic gold corpus calibration, live Zotero/CSL import verification, and a validated GIS-to-publication case remain partial or unrun.

Earlier batches and totals below are historical.

| Stage | Status | Implemented | Remaining acceptance |
|---|---|---|---|
| P0-A | PARTIAL | Baseline, bilingual identity, architecture, source-line traceability | final branding/license and independent baseline review |
| P0-B | PARTIAL | Scope rules, 29 mode router, contracts, 54 detailed specialists, explicit external conflict and publication preflight | actual agent host behavioral validation |
| P0-C | PARTIAL | citation matching, DOI metadata adapter, evidence ledger, bounded text/DOCX edits, local PDF/DOCX/XLSX extraction, tested OOXML revisions and five review modes, classic comments, consent-gated descriptive author profile | live DOI checks, OCR, Word UI accept/reject, complex fields and actual researcher profile validation |
| P0-D | PARTIAL | local inventory, catalog adapter, readiness, direct/network/overlay, optional native GeoPackage/GeoTIFF adapter; tested directed GPKG road analysis, DD/DMS and axis-order preflight, unknown-method discovery plan | other native engine tests, live scientific method verification, full inventory format coverage, scientific sample validation |
| P0-E | PARTIAL | map class checks, palette examples, style reference, synthetic SVG and tested Arabic choropleth PNG, approximate CVD/grayscale checks, symbol crosswalk and pinned FGDC metadata | native GIS layout, actual style database and licenses, print/accessibility validation |
| P1-A | PARTIAL | contradiction, table, numeric, peer review severity, statistical functions | full scientific review, inferential assumption tests and actual manuscript originality review |
| P1-B | PARTIAL | literature, screening, gap, field and publication workflows, consent-gated aggregation and sensitive publication screening | end-to-end real study, native reference manager imports, live bibliometrics and actual ethics approvals |
| P1-C | PARTIAL | IDW, Moran I, Horn slope, indices, grid overlay, trend, classification metrics; tested GeoTIFF slope, D8 and weighted overlay | broader native advanced GIS, full hydrology/GeoAI/remote sensing models and independent samples |
| P1-D | PARTIAL | 178 plan reference URLs, six detailed metadata/excerpt checks and nine more owner metadata checks | all 13 section-19 repositories have README-level review and root-license evidence or explicit unknown; full per-skill/license/security audit, real asset integration, native tests; structured fail-closed preflight now tested |
| P2-A | PARTIAL | reproducibility contracts, document and research templates, sample outputs, tested 17-folder descriptive project and 11 checksummed artifacts | real regional study, full publication-grade deliverables and native tool generation |
| P2-B | PARTIAL | seven actual portable ZIPs, full framework builder, CI config | full Python builder run, native host testing, release license and security acceptance |

Historical pre-audit evidence: 52 V8 component checks plus ten native Python checks PASS (62 total); 60/60 scenarios PARTIAL, zero NOT_RUN at scenario-evidence level and zero full scenario PASS. Actual component tests are not end-to-end acceptance. Full repository CI, native Word/GIS clients, live reference retrieval, actual external asset licenses and platform installation remain open.

## Prior-batch recheck and multilingual update

The original 50 tracked JavaScript test bodies passed in a V8 recheck (not native Node); nine additional test cases for language contract and reference helpers passed, plus one new multilingual author-profile case and four language-route assertions. Existing suite counts and historical native fixture evidence are retained separately to avoid double-counting. README rewritten in English except the approved opening identity; seven portable archives rebuilt. Reference exports, bibliometric and screening ledgers added. No full scenario PASS or new native host certification claimed. See `reports/prior-batches-js-recheck.json`, `reports/multilingual-evidence.json`, `reports/multilingual-routing-evidence.json`, `reports/reference-extension-evidence.json` and external reviews. Three additional native Python package-builder fixture tests passed. Full actual framework build and CI result still unconfirmed.

## Further corrections

All 178 explicit source URLs are represented; 65 previously omitted URLs added. P0 GIS Development Skills crosswalk, adaptive planning and explicit core action approvals are now integrated. Seven portable ZIP archives updated; full allowlist includes 240 files. See `reports/prior-batches-reconciliation.md` for the audit and remaining gates. No production acceptance claimed.

## Expanded scientific analysis batch

- §10: mixed-format metadata inventory, NetCDF and aligned categorical/continuous GeoTIFF tested locally; format-only recognition stays explicit.
- §11: 101 named methods, 20 families, discovery index and structural MethodCard preflight; five native vector operations, numeric terrain, TOPSIS, sensitivity, 11 spectral indices, validation metrics. Status counts: {"NATIVE_CODE_PREEXISTING":2,"NATIVE_FIXTURE_TESTED":9,"DISCOVERY_REQUIRED":63,"NUMERIC_TESTED":18,"PARTIAL_COMPOSITION":9}.
- §13: 25 domain equations plus descriptive correlation and guarded Welch inference, numeric known-answer checks.
- §4/9: DataCite and POWER response parsers, scoped request planning, Landsat scaling; eight plan source records with official documentation evidence. Direct live Crossref JSON was inaccessible via the web tool, not certified.
- Seven new Python tests (NetCDF/raster/Welch, vector and inventory) passed against actual synthetic files; earlier seven local tests reran successfully. Forty-five new V8 fixture cases (9 analysis, 29 equations, 4 provider, 3 method search) passed; actual index lookup also checked. No complete end-to-end scenario or licensed/native host certification promoted.

## Field, spatial services, climate and hydrology continuation

- 13 additional CLI operations: sample size, proportionate stratum allocation, codebook preflight, Cronbach alpha, directed OD costs, weak components, quadrat counts, descriptive local Moran, service coverage, complete Gregorian climate aggregation, categorical transitions, landscape patches and strict-downhill D8 catchments/stream masks.
- All 16 new tracked JS fixture bodies rechecked in V8. No native Node runner or actual regional dataset execution claimed.
- Method index: 101 entries, status counts {"NATIVE_CODE_PREEXISTING":2,"NATIVE_FIXTURE_TESTED":9,"DISCOVERY_REQUIRED":46,"NUMERIC_TESTED":29,"PARTIAL_COMPOSITION":15}. Discovery-only count decreased from 63 to 46; partial and numeric entries are not equivalent to complete scientific methods.
- Nine supplemental method source records, three primary article metadata/abstract records and six official/operational references, kept separately from the 178 original-plan URLs. MethodCard draft schema reconciled with structured evidence and legacy fields. Full-text review remains required.
- Full package manifest now contains 284 entries; actual full archive regeneration and host acceptance remain open.

See `docs/FIELD_SPATIAL_CLIMATE.md`, `reports/field-spatial-climate-recheck.json`, `reports/method-index-coverage.json` and the individual test evidence. No full end-to-end acceptance scenario is promoted.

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

## Structure reconciliation
Audited all 140 paths from master plan §22: 34 missing at baseline; 32 filled with actual core logic, canonical registries, integration descriptors or categorized tests. LICENSE requires owner approval; dist is generated. See `reports/STRUCTURE_AUDIT.md`. No functionality claim based on presence. New CI pending.

## General workflow and remaining index entries
Added general workflow composition, four domain examples, spatial error model with fixed lambda, actual random forest/XGBoost, supplied flood/coastal exposure and damage scenarios, dryland indicator screening and bounded viewshed. All 101 have at least one component mapping; full scientific acceptance is still open. New CI pending.

## Method card depth
Run 46437153133: 161 Node and 49 native Python tests, no native skips. Enriched all 101 method cards with working formula/algorithm, method-specific units/parameters, illustrative example and related fixture locator. Added per-method acceptance matrix and native buffer/clip/reproject fixture. New CI pending. No primary scientific review or full regional acceptance inferred.

## Confirmed card CI and native file workflow
Run 46438197804 passed 162 JS and 50 native Python tests, zero native skips; buffer/clip/reprojection verified. Added 18-adapter general native file workflow and actual categorical raster change; new native CI pending. Primary scientific review/real regional data/host gates remain open.

## Verified continuation checkpoint — 2026-11-30

Run [46438859658](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/46438859658) verified 162 Node and 53 native Python tests (215 distinct tests; 0 native skips). The full development bundle contained 375 entries. The offline job intentionally lacked native dependencies; the separate native job exercised all cases. Evidence: [confirmed-native-workflow-ci.json](../reports/confirmed-native-workflow-ci.json).

Structure: 140 planned entries, 138 present; LICENSE awaits owner approval and dist is generated/gitignored. All 54 specialists retained. Method cards: 101 have algorithm/formula, units, parameters, synthetic examples and related fixture pointers; 16 native fixture-tested, 32 numeric-tested, 53 partial compositions; no method classified solely as discovery-required, but scientific discovery and independent full-text review remain open. 0 full scientific scenario acceptances. General numeric workflows and 18 native GIS file adapters are not limited to schools. This checkpoint does not certify ArcGIS, QGIS, Word, external integrations or platform installation. Later commits require separate CI.

## Inference depth continuation
Added actual global/local Moran and Gi* permutation inference, multiple-testing correction, gamma SPI and six design-gated inferential test families. Nine native test bodies added; CI pending. Primary literature review and regional validation remain separate.

## Native raster depth
Added 7 terrain products, 12 spectral index variants, cost distance with barriers and D8 direction/accumulation/watershed/stream GeoTIFF outputs with flat routing. Four native workflow adapters and five new fixture bodies. CI pending. No commercial or regional scientific equivalence claimed.

## Spatial validation and real geography
Added actual blocked CV for five algorithms with separation, complete fold accounting and baselines; three synthetic test bodies. Added Natural Earth public-domain pinned regional fixture with three real-data test bodies (geometry/density/point containment; distances; GPKG and PNG). One primary paper's specific spatial-CV recommendation reviewed from full text, not independent implementation acceptance. CI pending.

## Real-data topology correction
Run 46442141681: 166 Node passed, native 73 executed (one assertion failure and one error); all spatial CV fixtures passed. Natural Earth contains invalid polygon geometry; native reprojection rejected it. Added explicit, auditable repair on a copy and rejection tests; new CI pending. No raw source modified, no failure concealed.

Run 46442561561: repair and actual cartography passed, but one real point containment assertion failed. Added read-only spatial consistency checking (Tripoli outside coarse Libya polygon), independent synthetic known-answer check; new CI pending. No data moved.

## Arabic academic document production (owner continuation)
Added six specialist skills, adaptable document outlines, configurable Arabic typography/page profile, mandatory full-document coverage policy and actual local DOCX structural audit/format-only copy with RTL, heading levels, table direction, page layout, genuine TOC field and source/content integrity guard. New tests and bundle count 60 specialists; CI pending. Native Word rendering, pagination, font checks and extra index fields remain separate.

## Actual new Arabic academic document assembly
Added local DOCX assembler with approved section coverage, semantic heading hierarchy, bilingual direction, table and image blocks, SEQ captions, TOC/list/PAGE fields, incomplete-section blocking, and new-file protection. Tests pending CI. Actual field refresh and visual/host validation separate.

## Confirmed Arabic document CI
Run 46445020980: 167 JS and 81 native Python tests passed (248 distinct tests), no native skips; 413-entry bundle built. Added CI-only actual LibreOffice PDF rendering, font matching, page bounds and synthetic page artifacts; new CI pending. Native Word field update/visual review still not certified.

## Arabic linguistic depth — owner continuation §§6–7
Added 72 bounded orthography examples, contextual suggestions, protected-span report and explicitly approved exact-span DOCX formatting/correction, tests for scope, protected quotes, cross-run refusal and precise red/highlight marking. References reviewed at declared access levels; external models not installed. New CI pending.

## Academic writing and evidence depth §§6,7,23
Added institution guidance and citation sources, full scientific section workflow, structured claim/citation/objective evidence audit, templates and four tests; linked to root/standalone/agent and document specialists. Removed two context-ambiguous Arabic examples; 70 exact lexical candidate pairs remain. CI pending. No scientific or institutional acceptance implied.

## Geographic data discovery §§9–10
Reviewed owner's catalog and GIS skills; added 32 candidate records, bilingual retrieval, three bounded STAC metadata adapters with exact query authorization, source provenance template, external reference candidates, four tests. No asset fetch, full catalog mirror, automatic integration or current license claim. CI pending. Additional provider protocols, native GIS and all remaining requirement-level scientific acceptance remain open.

## Contextual Arabic corrections and local dictionary
Stable issue IDs; reviewer-approved custom single-run spans for grammar, style and terminology, protected ranges and numeric checks; local Hunspell Arabic dictionary screening (not grammar). CI-only actual dictionary smoke fixture added, no dictionary redistribution. Prior run 46450359882 passed 171 JS and 84 Python, plus LibreOffice 3-page render smoke; subsequent CI pending. Native Word visual review remains unverified.

## Broader catalog and suitability gate
Added bounded CMR collection and HDX CKAN package search, 35 candidate records, and essential-criteria evidence gate; four additional Node tests. The earlier 46450829007 passed 175 JS + 84 native Python and render smoke. New CI pending. Live provider assets and national geoportals require separate validation.

## Consolidated plan continuation — academic indexing
Baseline bae5f3e: 188 Node + 101 native tests, seven of eight LibreOffice footer policies matched; Abjad expected أ vs extracted ا, not normalized away. Added reviewed same-page anchor/title verification and equation/appendix caption/list blocks; tests pending. No native Word or final page-index acceptance claimed.

## Method depth continuation
Added drainage graph Strahler ordering and basin morphometry, nested fixed-Gaussian GWR spatial validation against training-only OLS; four test bodies. Added method mappings without promoting scientific acceptance. Corrected equation/appendix list labels. CI pending.

## Literature and geographic service continuation
Added PRISMA-inspired record/report/study flow reconciliation and local WMS/WFS/WCS/OGC Records/ArcGIS REST metadata inspection, with five new fixture test bodies. No complete PRISMA, live source or dataset approval implied. CI pending.

## Consolidated acceptance tracking
Added live read-only tracking inventory and consolidated master/addenda backlog; reconciled 30 pending method fixture pointers with confirmed baseline log. Fixed over-escaped new equation/appendix TOC test literal after run 46501006328; same-page target and new method fixtures already passed that run. New full CI pending. No requirement or scenario promoted solely by counting.

## Full owner catalog review
Parsed actual 2659-row upstream index (43 categories) in execution harness, observed literal Arabic search gap, added bilingual lexical lookup and two tests; original index not copied or live-checked. New CI pending.

## Cross-run Arabic review and advisory integration
New reviewed exact paragraph-span copy editor for equivalent-format runs, numeric/protected-span guards, advisory selection bridge and three fixtures. Confirmed previous run 46501602521: 192 Node +109 native Python passed. New CI pending. Complex fields/different styles and native Word remain open.

## Existing footer repair and temporal cartography
Added single-section missing PAGE footer repair with actual OOXML relationship/content type and source integrity; no existing footer replacement. Added actual common-support temporal choropleth series with shared breaks/colors/scale, checksummed outputs and tests. Three test bodies, CI pending. Host and print acceptance separate.

## Phase 1 UX, triggering, branding & Pages portal
- **Skill discoverability & simple-request routing:** Updated YAML `description` in `standalone/SKILL.md`, `SKILL.md`, and five key discovery/report sub-skills with bilingual Arabic/English intent triggers; added Quick Intent-to-Action Routing and the Source & Portal Report Protocol so simple requests (e.g., source/portal reports) immediately activate SIRAG's structured evidence output.
- **Brand banner & GitHub Pages workbench:** Placed `SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.png` at the top of `README.md` and `README.ar.md`; updated `assets/brand/README.md`; built bilingual offline-capable GitHub Pages tool portal (`index.html` + `.nojekyll`) with interactive prompt/mode router, data-source explorer, 101-method/60-skill browser, and package links.
- **Cross-platform packaging & local staging:** Added `.gitattributes` and LF canonical normalization in `scripts/build_skill_bundle.py` and `scripts/check_skill_archives.py`; added `scripts/install_local_skill.py` and staged `.agents/skills/sirag`; updated `scripts/acceptance_snapshot.mjs` to track all 6 addenda; synced `plugins/full-bundle-files.json`, `docs/repository-structure.json`, and rebuilt all 7 tracked ZIPs in `plugins/packages/`.
- **Remaining Phase 1/2 gates:** Final owner `LICENSE` selection, global installation into `~/.gemini/config/skills/sirag` (or user-selected host), enabling GitHub Pages in repository settings after push, full-text regional studies, and end-to-end real Word/GIS acceptance remain open.

## Phase 2 cognitive academic core & open-science adapters
- **Cognitive academic core & anti-fluff enforcement:** Added `knowledge/disciplinary-guides/academic-formats-and-scientific-rigor.md` defining domain layer decomposition, 3-tier source access taxonomy (`FREE_OPEN`, `FREEMIUM_CONDITIONAL`, `PAID_RESTRICTED`), genre structure matrix, formal register discipline, and 5-point pre-delivery self-audit; embedded directly into `standalone/SKILL.md`, `SKILL.md`, and specialist discovery/writing/report skills.
- **Executable rigor & open literature adapters:** Added `scripts/academic_rigor.mjs` (`auditSourceReport`, `auditAcademicText`) and extended `scripts/literature_discovery.mjs` with `discoverOpenAlex`, `discoverDoaj`, and `discoverLiteratureMulti` (DOI + Arabic/Latin title-year deduplication and resilient provider ledgers), wired into `scripts/operation_registry.mjs`.
- **Source registry & aviation exemplar:** Expanded `libraries/data-source-registry/discovery-candidates.json` to 47 records with `access_tier` and aviation geospatial portals (`ourairports`, `openflights`, `openaip`, `opensky-network`, `faa-nasr`, `eurocontrol-adrr`, `icao-api`, `natural-earth`) + open-science APIs (`openalex`, `doaj`, `crossref`, `zenodo`); added bilingual aviation/open-science synonyms in `scripts/geodata_discovery.mjs` and `scripts/catalog.mjs`; added `examples/aviation-source-report-sample.json` and `docs/AVIATION_SOURCE_REPORT_GUIDE.md`.
- **Live metadata benchmark:** Executed live multi-provider benchmark (`"ultraviolet radiation Egypt"`) across Crossref, OpenAlex, and DOAJ on 2026-12-02 (15 raw candidates -> 12 deduplicated records) recorded in `reports/phase2-live-literature-benchmark.json`; full-text human screening and real GIS/Word E2E remain open.

## Phase 3 integrated research institute, rhetoric/syntax & page budget
- **Arabic/multilingual syntax, morphology & scientific rhetoric:** Added `knowledge/disciplinary-guides/arabic-rhetoric-syntax-morphology.md` and extended `scripts/academic_rigor.mjs` with `detectRhetoricAndSyntaxAlerts()`, `planPageBudget()` (`pageBudgetPlan`), `buildSourceLearningMatrix()` (`sourceLearningPlan`), and `word_count` / `rhetoric_alerts` diagnostics across `auditSourceReport()` and `auditAcademicText()`, wired into `scripts/operation_registry.mjs`, `standalone/SKILL.md`, `SKILL.md`, `skills/scientific-writing/SKILL.md`, `skills/arabic-proofreading/SKILL.md`, and `skills/english-proofreading/SKILL.md`.
- **Direct rigor-to-DOCX bridge & grounded fixture:** Added `scripts/rigor_to_docx.py` and `tests/test_rigor_to_docx.py` bridging structured institute outputs to `scripts/create_academic_docx.py` (`fallback_ar` profile) with explicit creation/content approval and overwrite guards, plus `examples/phase3-institute-paper-fixture.json` (6-page capped Arabic paper grounded strictly in inspected `METADATA_ONLY` records) and `wbMaxPages` budget selector.
- **Cross-platform MCP server, OpenAI/Anthropic/Antigravity plugins & Prompt Blueprint UI:** Added `scripts/sirag_mcp.mjs` (`tests/integration/sirag-mcp.test.mjs`) and authentic plugin/MCP/OpenAPI adapters across `plugins/antigravity/`, `plugins/claude-code/`, `plugins/claude-ai/`, `plugins/codex/`, `plugins/chatgpt/`, `plugins/cursor/`, and `plugins/portable/`, updated `docs/PLATFORM_COMPATIBILITY.md`, and upgraded `index.html` into a domain-agnostic fill-in-the-blank Prompt Blueprint Workbench with platform invocation guidance (`/` / `$` / `@`).

## Phase 4 interactive intelligence, unified DOCX redline, font profiles & 10-platform ecosystem
- **Two-way interactive dialogue engine:** Added `knowledge/disciplinary-guides/interactive-research-dialogue-engine.md` defining `Quick / Guided / Expert` modes, Goal-First Understanding Card, bounded Q&A rounds (max 1–2 questions/turn), explicit delegation, and precedent constraints; upgraded `core/role-router/advisory-session.mjs` & `scripts/advisory_session.mjs` (`dialogue_mode`, `goal_card`, `font_profile`, `user_turns`, `migrateSession`), plus `standalone/SKILL.md`, `SKILL.md`, and core sub-skills (`tests/documents/advisory-dialogue.test.mjs`).
- **Unified DOCX redline & shared rhetoric engine:** Created single source of truth `knowledge/terminology/arabic-rhetoric-syntax-rules.json` wired to both `scripts/academic_rigor.mjs` and `scripts/unified_docx_review.py` (`audit`, `mark-red` cross-run `#C00000` without mutating text, `red-comments` creating `word/comments.xml`, `track` `w:ins`/`w:del`, `corrected-copy`, `corrected-paragraphs`, overlap resolution, `external_findings`, SHA-256 original preservation, and precision/recall helpers in `tests/test_unified_docx_review.py`).
- **Flexible typography & guide/DOCX style extractor:** Expanded `templates/academic-documents/profiles.json` (preserving `fallback_ar` + adding 8 bilingual academic profiles), updated `scripts/academic_docx.py`, `scripts/create_academic_docx.py` (LTR support), and `scripts/rigor_to_docx.py` (`--profile`, `font_overrides`, `font_availability_notice`), and added `scripts/extract_style_profile.py` + `tests/test_extract_style_profile.py`.
- **10-tool MCP server, 10 platform bundles & static Workbench UI upgrade:** Expanded `scripts/sirag_mcp.mjs` with `sirag_advisory_session`, `sirag_review_manuscript`, and `sirag_build_formatted_docx`; added root marketplaces (`.claude-plugin/`, `.agents/plugins/`, `.cursor-plugin/`, `.github/plugin/`), adapters for `gemini-cli`, `github-copilot`, and `opencode`, `plugins/INSTALL_AR.md` / `plugins/INSTALL_EN.md`, and 10 rebuilt platform ZIPs; upgraded `index.html` with Dialogue Mode, Font Profile, Output Mode, static-tool disclosure, BiDi `<bdi>` isolation, and 10-platform installation table; added open-source **MIT `LICENSE`** per owner authorization. See `reports/PHASE_04_FINAL_ACCEPTANCE.md` for `E01–E26` verification status (third-party external client runtimes remain `NOT_RUN`).

## Phase 5 Scientific Translation (`TR`), Arabic Diacritization (`DIA`) & SIRAG Benchmark Expansion
- **Shared Schemas & Intent Routing:** Added 7 JSON 2020-12 contracts (`core/contracts/{translation-brief,translation-issue,diacritization-brief,diacritization-issue,benchmark-case,benchmark-manifest,glossary-entry}.schema.json`) and registered `arabic-diacritization` (`Mode DIA`, 61st specialist skill) in `core/role-router/router.mjs` while keeping `شكل الخريطة` on cartography and compound `"ترجم واضبط"` ordered TR -> DIA.
- **Arabic Diacritization Engine (`DIA / سِرَاج ضَبْط`):** Built 9 Python modules (`scripts/diacritization/`) supporting `D0–D5` (`D1` smart selective default), all 9 independent operations (`ADD..CUSTOM_SCOPE`), Unicode grapheme/base-letter invariance (`U+064B..U+0652`), protected spans (`EPSG`, `DOI`, URLs, math, code, `﴿...﴾`, literal quotes), unknown-name abstention, all 11 issue types, all 14 evaluation metrics, 17 recipes (`workflows/recipes/diacritization/DIA01..DIA17.md`), and knowledge bank (`knowledge/arabic/diacritization/` with 19 ambiguity seeds & 561 starter lemmas).
- **Refined Scientific Translation Engine (`TR`):** Built 7 language packs (`en`, `fr`, `es`, `de`, `ru`, `zh`, `t3_experimental`, >=44 pitfalls each), 294-entry shared glossary (`shared_glossary.json`), 20 recipes (`TR01–TR20`, noting `TR01–TR10` reconstructed transparently due to missing `SIRAG_TRANSLATION_ENGINE_PLAN_v1.md`), `scripts/translation/` (`S0–S8` with `S1b`/`S6b` DIA hooks, entity-value swap checks, `defusedxml` TMX/XLIFF with confidential isolation, `SIRAG-MQM-derived-1-5-10` & `MQM-0-1-5-25`, CJK tokenization), and expanded `scripts/sirag_mcp.mjs` to **27 tools**.
- **Document & Word COM Verification:** Verified DOCX (`hyperlinks`, `equations`, `tables`), PDF extraction + scanned OCR warnings, TXT/MD/HTML/CSV/XLSX formulas, XXE/zip-slip/zero-egress security, and live Microsoft Word 16 COM conversion (`WINWORD.EXE` -> PDF + `pymupdf` check; `LibreOffice` & `Tesseract OCR` remain `NOT_RUN`).
- **Benchmark Infrastructure & Honest Gates (`B0–B5`):** Built streaming JSONL/Parquet sharded generators (`scripts/benchmark/`), `sirag_bench.py`, and executed B0 & B1 synthetic suites (`9,000 + 9,000` and `100,000 + 100,000`) locally into gitignored `dist/benchmarks/`; `gold_release` (`20k+20k` human target) and `human_eval` remain `BLOCKED` pending qualified human reviewers.

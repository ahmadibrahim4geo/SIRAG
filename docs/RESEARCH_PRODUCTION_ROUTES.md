# Research and manuscript production routes

This guide applies to the full framework. The standalone skill can guide the same decisions with the tools available in its host.

## Runtime and inputs

- Use Node.js for CLI and MCP tools. On Windows, set the MCP process variable `SIRAG_PYTHON` to the absolute path of an installed Python executable with the document dependencies. Without an override the server tries Python executables from the host. Run a read-only audit on a synthetic file to verify the selected interpreter.
- Treat private inputs as local. Use explicitly approved public queries for network discovery. The DOI tool submits the DOI to Crossref under the supplied network contract.
- Keep one task contract, evidence ledger, and approved outline for the project. Bind review decisions to the source file or paragraph version.

## Researcher dialogue and research board

1. In `sirag_advisory_session`, start with `payload.product` or use `academic_product` to set a `kind` and `work` separately. Set `extent: part` with specific `locations` for a partial request. `guidance` may identify a supplied template, official guide or common structure. A supplied versioned `outline` holds `sections` with `id`, `title`, `level`, plus `source_sha256`. `source_policy: provided-only` requires `network_policy: DENY` in the TaskContract.
2. Review `summary.next_questions` and `research_board`. Ask only the declared unresolved question and use `mark_intake_asked` with its `keys`, followed by `answer` or `delegate`. Use `propose_outline` with candidate `sections` and `reason`. `decide_outline` accepts the current proposal `revision` and an explicit `decision`: `accepted`, `rejected` or `deferred`. The `effective_outline` is the approved headings to carry into assembly.
3. After a scoped role runs, call `record_role` with `id`, `status` and `evidence`. Use a reason string for an incomplete result. To record `PASS`, identify an authorized JSON result using `kind: "local-json-result"`, `path`, the file's `sha256`, a JSON Pointer in `locator` and the board's current `input_sha256`. The pointed-to object must contain `role_id`, `status: "PASS"`, `input_sha256` and a nonempty `run_id`. A legacy text locator is preserved as a `PARTIAL` observation. A changed or unavailable evidence file also yields `PARTIAL` on readback. The check verifies artifact identity, scope and recorded outcome. Evaluate scientific validity separately.
4. For a named reference folder, use `sirag_read_source_folder` with `read_authorized: true`, or `python scripts/research_source_folder.py "<authorized-folder>" --include-text` for an authorized path outside the MCP workspace. By default it returns an inventory without excerpts. Supported reviewed extracts can be cited with exact locators, `local_source_id` and actual bibliographic identity. PDF page locators are physical page numbers. RIS and BibTeX entries are metadata. Missing parsing dependencies and truncation are reported in coverage.
5. When calling a discovery, source-folder, review or assembly tool from an advisory workflow, pass the latest returned `session_state` as a top-level argument. Use the state from the latest researcher decision, document version and scope. The server checks the supplied snapshot. Keep it local to the authorized workflow. Independently invoked tools continue to accept requests without a session.

### Production from part of an approved outline

For a chapter from a larger work, keep the full approved outline in the advisory session. Set `extent: part` and use `locations: ["section-tree:chapter-2"]` to select that chapter and its approved descendants. `section:chapter-2` selects the heading alone. IDs refer to the actual approved outline, in which two headings may have the same wording. Read `summary.academic_product.production_scope.outline` for the output order and heading levels. A nested chapter starts at level 1 in its own document, while its heading text and identity stay the same. Older free-text locations need to be mapped to the current authorized local IDs before assembly.

Pass the same session to the builder. Use the scoped outline in the delivery evidence ledger and include sections in its approved order. If an objective's method, result or synthesis is in another approved chapter, reference that chapter's ID in the objective. The evidence report records those links as `OUTSIDE_DELIVERY_SCOPE`. They identify the related heading without importing its text or treating its claims as verified. Check the complete evidence chain separately before delivery of the whole project.

### Supplied Word formatting sample

For a local `.docx` pattern, use `product.guidance` with `status: supplied`, `kind: docx-template`, `locator` set to the authorized file path, and `sha256` from the approved version. The build requires session permission to read it and refuses a substituted path or hash. For independent CLI assembly pass `format_template` with `path` and `sha256` in the spec. The builder compares the digest against the exact bytes it inspects before writing a new file.

The builder applies explicit Normal-style fonts, body size, supported line and paragraph spacing, built-in heading sizes, and page dimensions and margins from a single-section sample. `font_availability_notice.format_template` records applied settings, exact OOXML locators and fallback fields. Keep heading text and order in `approved_outline`. Treat multipage numbering schemes, section layouts, headers, fields, logos and reference style as separate requirements for the document, and verify them in the rendered file where applicable. A sample provides observed formatting. Verify mandatory specifications against the written institutional guide.

## Data-source table or expanded portal report

Use `sirag_discover_data_sources` or `node scripts/sirag.mjs discoverDataSourceProduct query.json` with `topics`. Optional `provider_queries` carry the provider request and a contract authorizing that exact public query. Local matches, provider failures and incomplete access have distinct statuses. Check the originating product page and metadata or licensing terms before recommending any result.

Use DataCite for cross-disciplinary dataset DOI metadata, NASA CMR for Earth observation collections, and HDX for humanitarian catalog packages. For a DataCite phrase that must appear in the title, pass `query_scope: "title"`. Supply one entry per useful public query or language variant and identify its `topic` when there are multiple topics. `plan_only: true` returns exact request digests without executing provider requests. For example:

```json
{"topics":["Reading comprehension","Terrain"],"plan_only":true,"provider_queries":[
  {"topic":"Reading comprehension","request":{"provider":"datacite","keyword":"reading comprehension","query_scope":"title","limit":10}},
  {"topic":"Terrain","request":{"provider":"cmr","keyword":"NASADEM","limit":10}}
]}
```

Run only the authorized requests using the unchanged provider parameters and each corresponding digest as `approved_geodata_query_sha256` in its query contract. `catalog_rows` can seed an exploratory table as `CATALOG_RECORD`, with access and commercial use unknown. The row retains the catalog ID and query digest in `catalog_refs` after assembly. To recommend a dataset, review its original provider and update the relevant fields from that evidence. For a mixed report, keep unresolved rows labeled individually. The result counts describe the submitted catalog queries. [DataCite API query syntax](https://support.datacite.org/docs/queries) · [NASA CMR API](https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html) · [HDX API](https://centre.humdata.org/ufaqs/about-the-humanitarian-data-exchange-api/)

Use `sirag_data_source_product` or `node scripts/sirag.mjs dataSourceProduct sources.json` with `mode: table` or `mode: report`, `topic` and `sources`. Each entry records `name`, direct `url`, `role`, `product`, `subdomain`, `tier`, `commercial_use` and `verification_status`. `FREE_NO_FEE` expresses access without charge even if use rights are limited. For the expanded report add `subdomains_covered` or `single_layer_justified`, `methodology_text`, `limitations_text` and product details such as `producer`, `coverage`, `formats`, `license` and `caveats`. The returned Markdown ends with the grouped, linked website index for a report. Assembly applies a structural review and reports any unresolved fields. Its output carries no default SIRAG attribution.

For session-bound calls, discovery requires `analyze`, and public queries require both session network permission and the individual query contract. A provided-only session uses reviewed records from its supplied sources. Assembly requires create mode and `draft`, and its table or report must match the current product.

## Existing manuscript

1. Inventory the actual DOCX and the requested range. Call `sirag_review_manuscript` with `mode: audit` and the requested categories. For a selected Word passage, provide its zero-based `paragraph_indices` and `expected_sha256` from the authorized revision. Use text input for a quick rules-based audit and a source path for Word coverage. Review the reported skipped content, protected passages, and fallback coverage.
2. If the researcher authorized a new file, apply the specified output mode with a fresh target. Use `write_approved` for writing and `edits_approved` for modes that change wording. Compare the source SHA-256 and inspect protected facts, citations, and fields.
3. For numbering repair, use the existing academic repair and field refresh adapters. Pass `--rtl-indexes` when the approved index profile puts titles on the right and printed labels on the left. Pass `--preserve-zotero` to leave supported citation and bibliography fields untouched and compare their code and cached text after native refresh. Other active or unsupported fields remain subject to preflight. Verify the final PDF's printed labels, targets and visible layout.

For a session-bound Word review, use `paragraph:N` locations for whole paragraphs, where `N` is the zero-based index in the inspector. The session supplies the allowed language categories, selected paragraphs and source SHA-256. The `create_copy` action is needed for file outputs. For individual suggestions, use `record_issue`, then `decision` and `approved_edits` in `sirag_advisory_session`. Pass only the selected approved issues and exact spans to the local [advisory edit adapter](INTERACTIVE_ADVISORY.md). A session with recorded proposals does not use automatic wording changes for those categories.

For text pasted in a session, use `locations: ["excerpt"]` and record the SHA-256 of the exact UTF-8 text as `document.sha256`. Call `sirag_review_manuscript` with that same text and `session_state` in audit mode. A change to the text requires a new version. Return findings for the selected categories and leave wording decisions to the researcher.

For the Reviewer's three outputs, use `red-comments` for the diagnostic copy. Its fixed first page gives the full palette and a practical example in both Arabic and English, including documents with zero findings. Every diagnostic span uses actual font color matching its comment title. Use `applied-formatted-comments` on the original and approved findings for applied wording with change explanations. Select `track-and-comments` with `format_academically: true` for a version whose text revisions the researcher can accept or reject in Word. The original hash and the diagnostic copy's approved finding IDs bind File 2. To produce File 3, use `clean-revised-copy` with `finalize_applied: true` on the approved File 2 and supply that file's `expected_sha256`. This operation preserves the saved wording and layout, removes attached review comments across the document package, and requires any tracked changes to be resolved first.

## Evidence-led report

1. Establish the research question, intended document, objectives, approved outline, data and limits. Run allowed discovery with `sirag_discover_literature` or `sirag_discover_geodata`. Keep returned search ledgers, record provider failures, and resolve possible duplicates during screening. DOI-less similarities are candidates for review.
2. For each included report inspect accessible original evidence, use `sirag_verify_reference` for DOI metadata, and record any publication updates and exact claim locators. For systematic reviews, `sirag_review_flow` reconciles the supplied search records, reports and studies. Use `sirag_audit_academic_evidence` to check the paragraph, citation and objective relationships, and `sirag_export_references` for the draft bibliography exchange formats.
3. These review, evidence and export operations may run in a local JSON workflow. Specify `systematicReviewFlow`, `academicEvidence` and `referenceExport` under the existing local-only contract. A blocked evidence step stops later steps and retains its findings.
4. Call `sirag_build_formatted_docx` or `scripts/rigor_to_docx.py` with `delivery_mode: final` and the reviewed `evidence` object using the [evidence contract](ACADEMIC_WRITING_EVIDENCE.md). The supplied document type, outline, exact ordered prose and source IDs must match this object. Draft is the default for legacy inputs. For visuals, use ordered section `blocks` with `figure`, `map`, `chart`, `photo` or `plate`; supply an approved image hash, caption, source, stable ID, width and a body `cross_reference`. Specify lists separately when required.
5. For each `own-result` claim supply a local JSON `result_artifacts` entry with `run_id`, `path` and `sha256`. Use a JSON Pointer as the claim's `result_locator`. The assembler checks the file hash, run ID and existence of the declared observed value. Check the scientific interpretation and any rounding against the actual value separately.
6. Match each cited source to one actual reference entry using `source_id` and the exact approved `evidence.sources[].reference_text`. Provide stable IDs and a body cross-reference for tables and figures. For bibliographies made of reference blocks, include the reviewed section in the approved outline and evidence inventory with `paragraphs: []`.
7. Set `target_editor` to `word`, `libreoffice` or `cross-editor`. Use the selected editor to refresh fields, repaginate and inspect the pages, following the [rendering checks](ARABIC_ACADEMIC_DOCUMENTS.md#final-numbering-synchronization). Verify the discussion and source behind each visual and match the printed index labels to their rendered targets.

For session-bound DOCX assembly, record `draft` and `create_output` in the authorized create-mode contract. Pass the exact current product kind as `spec.genre`. The tool inserts the researcher-supplied or most recently accepted outline and flags conflicts with any outline in the spec. A proposed revision leaves the prior approval effective until accepted. Destination and content approvals still apply. A scope or input change invalidates the prior product binding.

## Reference catalogs and external specialists

```powershell
node scripts/sirag.mjs atlasCatalog "D:/My Software/Skills/SIRAG_Research_Academic_Skills/catalog.json" 01_Literature_and_Evidence
```

This reads a local Atlas JSON snapshot and filters by exact topic. Its candidate state grants no external execution. Review the original pinned path and license using the integration registry. The GIS data catalog adapter searches a separately authorized local CSV; validate the original publisher and dataset terms before use. Keep external specialist execution subject to its recorded scope, rights and tests.

## Acceptance cases

Use this set for before/after comparisons of task routing, questions, time to first useful result, evidence precision and requested output coverage. Keep model and fixture versions fixed. Component outcomes below describe this implementation batch and leave the end-to-end host evaluation open.

| Case | Observed coverage | Next acceptance criterion |
|---|---|---|
| Source portal report | Existing bilingual catalog and source-report tests | Live producer, rights, coverage, and access check for each recommended data source |
| Evidence-led report | Rendered two-page methods report from Natural Earth sample, with three checked values and a map with its caption | Broader scientific synthesis and publication review |
| Proposal | Rejected a declared own result in an evidence-gated proposal | Approved question, feasible design and provenance through actual researcher interaction |
| Literature review | Identified a known PRISMA DOI in live results from a three-provider search | Verify eligibility, conclusions and extracted data from a defined corpus |
| Scientific review | Claim, citation and objective validation tests | Researcher-authorized review locating issues and checking actual methods and figures |
| Raw Arabic spelling scope | 32-case calibration and separate 12-case synthetic evaluation by exact span/category | Larger research-domain corpus with independent expert labels |
| Existing Arabic Word | Word passed tracked-change checks and preserved two seeded Zotero-compatible fields during the thesis refresh | Exercise the Zotero client and verify reformatting/round-trip compatibility |
| DOI and updates | Crossref matched the known guideline DOI. A separate known retracted DOI returned a publication notice signal | Confirm the full notice from the publisher when needed |
| Numbering and indexes | Word 16.0 verified ten index rows and three linked cross-references under Roman preliminaries and after an Abjad mutation that moved seven targets | Institutional templates, multi-page contents and further numbering profiles |
| Spatial analysis | Verified Natural Earth sample from repaired geometries, independent area calculations and artifact-bound values to a Word/PDF report | Validate suitability for a specified study area and publication |
| Provider failure | Simulated service response and partial coverage | Repeatable host observation of transient failures with a retained search ledger |
| Missing data or evidence | Stale/missing evidence and stopped downstream execution tests | Researcher-facing recovery that distinguishes planned evidence from observed results |

External providers, licensed models, datasets, specialized GIS and generalizations to complete theses each have their own acceptance evidence.

Run the local Arabic span benchmark with `python scripts/unified_docx_review.py tests/fixtures/arabic-academic-review-holdout.json --benchmark`. Report precision and recall with their denominators. The bundled synthetic labels support repeatable regression checks and limited lexical calibration.

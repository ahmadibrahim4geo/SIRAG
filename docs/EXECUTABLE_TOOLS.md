# Executable research helpers

Node 20+, no external npm packages. Run `node scripts/sirag.mjs summary examples/rainfall.json` or `node scripts/sirag.mjs nearest examples/nearest-schools.json`. CLI reads explicitly supplied JSON; stdout is the result. Never treat synthetic coordinates as real schools. `crossref` requires an explicit network-authorized contract and sends only DOI, not a manuscript. Metadata lookup is not claim verification. Official endpoint documentation: https://www.crossref.org/documentation/retrieve-metadata/rest-api/ . Node CLI/live network not tested in this environment. Tests: `node --test tests/*.test.mjs`. Pure functions cover DOI metadata identity, citation matching, screening ledger, bounded explicit text edits, numeric token protection, spherical direct distances, NDVI, raster alignment, map classes, readiness, review severity and AHP approximations. Scientific engine validation remains pending.

## Expanded tools

`core/role-router/router.mjs` maps 30 user modes (including `diacritization`). `scripts/geoqa.mjs` checks GeoJSON coordinates and builds a synthetic point preview. `scripts/scientific.mjs` contains IDW, Moran I, slope, indices, grid overlay, trend and classification accuracy helpers. Python optional: [GIS](NATIVE_GIS.md), [DOCX](DOCUMENT_REVIEW.md), `python scripts/local_inventory.py <authorized-directory>`, `python scripts/inspect_engines.py`. All native/Python CLI tests remain unconfirmed in this execution. Sample and array checks do not replace real scientific validation.

## Native extensions validated on local files

Seven additional native fixture tests ran successfully. See [Native extensions](NATIVE_EXTENSIONS.md) for local document extraction, OOXML revisions, terrain, directed network and Arabic choropleth commands. Matching Git blob hashes are recorded in the evidence report.

## Quality, governance and research delivery

The CLI accepts `coordinates`, `style`, `symbols`, `palette`, `profile`, `authenticity`, `method`, `external`, `conflict`, `publication`, `privacy`, `output`, and `researchRun` via authorized JSON. See [Quality](QUALITY_EXTENSIONS.md) and [Governance](GOVERNANCE_EXTENSIONS.md) for limits. Native Python: [review modes](REVIEW_MODES.md) and [research project](RESEARCH_PROJECT.md). CLI dispatch wiring is new; native Node invocation has not been rerun in this batch.

## Multilingual and reference utilities

CLI JSON operations: `languages`, `queries`, `translationCheck`, `referenceExport`, `citationNetwork`, `reviewLedger`. See [language policy](MULTILINGUAL_RESEARCH.md) and [reference workflows](REFERENCE_WORKFLOWS.md). V8 tests exercised functions; native CLI runner and live sources remain unconfirmed.

Adaptive depth/impact planning and bounded recovery: [ADAPTIVE_PLANNING.md](ADAPTIVE_PLANNING.md). The core guard now requires explicit action approvals for protected operations; Crossref tests used a mock response and timeout shim. See [source registry](SOURCE_REGISTRY.md).

## Expanded scientific analysis

CLI operations: `describe`, `pearson`, `inferentialDesign`, `terrainCell`, `topsis`, `sensitivity`, `spectral`, `spatialValidation`, `validationErrors`, `equation`, `datacite`, `powerDaily`, `powerRequest`, `landsatScale`, `methodSearch`, `methodCard`, `effort`, `approvalGate`, `recovery`. Native commands in [Scientific native](SCIENTIFIC_NATIVE.md); [Method index](METHOD_INDEX.md), [Equation library](EQUATION_LIBRARY.md), [Provider adapters](PROVIDER_ADAPTERS.md). CLI wiring is not a native Node acceptance result.

## Reviewed academic rule lookup

Run `node scripts/sirag.mjs knowledgeLookup examples/v41-academic-knowledge-query.json` or use the TR/DIA/Benchmark CLIs:
- `python -m scripts.diacritization.cli --op ADD --mode D1 --text "يعد البعد المكاني مؤشرا."`
- `python -m scripts.translation.cli --source "..." --target "..." --direction en-ar --dia-mode D1`
- `python scripts/sirag_bench.py inventory --manifest benchmarks/manifests/b0_manifest.json`
- MCP server (`scripts/sirag_mcp.mjs`) exposes `27` tools adding `sirag_diacritize_arabic`, `sirag_translate_audit`, `sirag_translation_memory`, and `sirag_benchmark_status`.

```sh
node scripts/sirag.mjs knowledgeLookup examples/v41-academic-knowledge-query.json
```

Supply a query ID, BCP 47 language, function and explicit `permitted_source_ids`. Current functions cover `case-marking`, `agreement` and `verb-mood` in a small Arabic rule set. Results include recommendations, reviewed source locators, original examples and counterexamples. An empty source scope or unsupported language/function yields `NO_MATCH`. The operation uses bundled rules offline. Institutional and researcher profiles, scientific claim evaluation and editing require their own workflows.

To retrieve an Arabic phrase frame, supply `section`, `rhetorical_function`, `claim_form`, `evidence_state` and the reference ID permitted by the query. For example, `discussion`, `propose-explanation`, `possible-explanation`, `partial` and `WR02` retrieve original frames for a possible interpretation. Fill a placeholder only from inspected evidence. The tagged frames and source locators are in the [phrase bank](../knowledge/disciplinary-guides/arabic-academic-phrase-frames.json).

### Claim strength

```sh
node scripts/sirag.mjs claimStrength examples/v41-claim-strength.json
```

The caller supplies the exact claim, its epistemic form and its evidence state. The preflight identifies missing scope or support, incomplete literature coverage and screening counts, unreviewed causal identification, missing effect magnitude and uncertainty, missing scenario conditions or limits of detection. Its results guide a separate scientific review. No rewrites are applied. [Cautious scientific wording](https://www.phrasebank.manchester.ac.uk/using-cautious-language/) · [ASA principles on interpreting p-values](https://www.amstat.org/docs/default-source/amstat-documents/p-valuestatement.pdf)

## Field, services, climate and hydrology

13 additional operations are exposed by the JSON CLI. See [field, spatial and climate tools](FIELD_SPATIAL_CLIMATE.md). The tracked source/test bodies passed 16 fixture checks in V8; native Node invocation, regional validation and host acceptance remain open.

## Native CI and local workflows
Run 46431848749 confirmed 137 Node and 32 native Python tests. See [school project](SCHOOL_ACCESSIBILITY_PROJECT.md), [advanced geography](GEOGRAPHIC_NATIVE.md), [spatial weights](SPATIAL_WEIGHTS_EXTENSIONS.md) and [PDF corpus](PDF_CORPUS.md). The new corpus and contract tests are pending CI; proprietary host acceptance remains open.

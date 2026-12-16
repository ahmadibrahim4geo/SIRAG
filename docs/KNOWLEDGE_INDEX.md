# SIRAG Master Knowledge & Feature Index

A structured navigation hub across SIRAG's research workflows, Scientific Translation (`TR`), Arabic Diacritization (`DIA`), Benchmarks, Schemas, Recipes, and Verification Reports.

## Core Entrypoints
- [Main Skill Definition (Workspace)](../SKILL.md) · [Standalone Canonical Skill](../standalone/SKILL.md)
- [Arabic Diacritization Specialist (`Mode DIA`, 61st skill)](../skills/arabic-diacritization/SKILL.md)
- [Academic Translation Specialist](../skills/academic-translation/SKILL.md) · [Arabic Proofreading](../skills/arabic-proofreading/SKILL.md) · [Document Production](../skills/document-production/SKILL.md)
- [README (English)](../README.md) · [الدليل العربي (Arabic README)](../README.ar.md) · [Web Portal (`index.html`)](../index.html)
- [Local dependency profiles](DEPENDENCIES.md) · [Data licensing and snapshot provenance](../DATA_LICENSES.md) · [Verification limits](LIMITATIONS.md)

## Architecture, Limits & Governance
- [Scientific Translation Engine (`TR`)](TRANSLATION_ENGINE.md) · [Translation Limits](TRANSLATION_LIMITS.md)
- [Arabic Diacritization Engine (`DIA`)](ARABIC_DIACRITIZATION.md) · [Diacritization Limits](DIACRITIZATION_LIMITS.md)
- [Benchmarks & Quality Gates](BENCHMARKS_AND_QUALITY.md) · [Release & Platform Support](RELEASE_AND_PLATFORM_SUPPORT.md)
- [Executable Tools](EXECUTABLE_TOOLS.md) · [Platform Compatibility](PLATFORM_COMPATIBILITY.md) · [Honest Limitations](LIMITATIONS.md)

## Schemas & Routing Contracts
- [Translation Brief Schema](../core/contracts/translation-brief.schema.json) · [Translation Issue Schema](../core/contracts/translation-issue.schema.json)
- [Diacritization Brief Schema](../core/contracts/diacritization-brief.schema.json) · [Diacritization Issue Schema](../core/contracts/diacritization-issue.schema.json)
- [Benchmark Case Schema](../core/contracts/benchmark-case.schema.json) · [Benchmark Manifest Schema](../core/contracts/benchmark-manifest.schema.json) · [Glossary Entry Schema](../core/contracts/glossary-entry.schema.json)
- [Natural Intent & Mode Router](../core/role-router/router.mjs) · [Intake Router Behavior](../core/behavior/intake-router.md)

## V4.1 Unified Geography, Geoscience & Quality Max V2 Core (`DP-01..10`, `G-01..14`, `GeoLex`)
- **User Guides (`D19`):** [User Guide (EN)](USER_GUIDE_V4.md) · [دليل المستخدم (AR)](USER_GUIDE_V4.ar.md) · [Execution Tracker (V4)](../reports/SIRAG_V4_EXECUTION_TRACKER.md) · [V2 Execution Tracker](../reports/SIRAG_V2_EXECUTION_TRACKER.json)
- **GeoLex Core (`20,263` unique concepts, `2,484` Arabic equivalents, `134` acronyms, FTS5):** `knowledge/geolex/` (`concepts.jsonl`, `acronyms.json`, `relations.json`, `summary.json`, `baseline_crosswalk.json`, `disambiguation_pairs_v10.json`, `policies/governance.json`) · [Architecture](../reports/GEOLEX_ARCHITECTURE.md) · [Coverage](../reports/GEOLEX_COVERAGE_REPORT.md) · [WP-18 Attestation](../execution/P13/receipt_WP-18.json)
- **Academic Content Rationalization (`ACR`, 12 Banks, 600 Seed Records, 25 Rules, FTS5):** `knowledge/academic-content-reduction/` (`banks/KB01..KB12/seed.jsonl`, `rules/rules.jsonl`, `sources/registry.jsonl`, `manifest.json`, `indexes/acr_fts5.sqlite`) · `core/acr/acr-engine-v12.mjs` · `scripts/acr_document_engine.py` · [Silver-300 Matrix](../execution/P13/aud07_acr_decision_matrix.json)
- **Arabic Linguistic Knowledge Pack (`sirag-alkp` V2.0-M0 — Optional `OFF/AUTO..EXPERT`):** `knowledge/arabic/linguistic-pack/` (`50` banks `AL01..AL50`, `111` 10-section lessons, `558` atomic rules, `26` permissible variants/disputes, `5` academy decisions, `368` examples across all `30` branches, `218` source records, `indexes/alkp_fts5.sqlite`) · `scripts/alkp/` · [ALKP Documentation](ALKP_ARABIC_LINGUISTIC_PACK_AR.md) · [Holdout Benchmark Manifest](../knowledge/arabic/linguistic-pack/benchmarks/benchmark_manifest.json)
- **10 Lazy Domain Packs (`DP-01..DP-10`) & 16 Domain Workflows:** `knowledge/domains/` (`domain-registry.json`, `DP-01.json..DP-10.json`, `workflows_hg_w01_16.json`)
- **14 Geoscience Tracks (`G-01..G-14`), 18 Geoscience Workflows & 4,741 Separate Entities:** `knowledge/geoscience/` (`tracks.json`, `geoscience_entities.jsonl`, `workflows_geo_w01_18.json`)
- **Equations Library (`71` total = `45` V4 + `26` V2):** `knowledge/equations/domain-equations.json`, `basic.json`, `scripts/equations.mjs`
- **Gazetteer & Entity Resolver (`15,873` places + HGIS):** `knowledge/arabic/diacritization/geographical_names/gazetteer.json` · `scripts/geolex/entity_resolver.py` · [Gazetteer Report](../reports/GAZETTEER_COVERAGE_REPORT.md)
- **Multilingual Glossary (`2,296` entries across `8` language groups) & Expanded Discovery:** `knowledge/translation/shared_glossary.json`, `knowledge/translation/language_capability_matrix.json`, `libraries/data-source-registry/` (`discovery-candidates.json`, `v2_sources_r01_r60.json`, `sources_manifest.json`, `attribution.json`) · [License Audit](../reports/SOURCE_LICENSE_AUDIT.md)
- **Silver and sampled holdout:** The 608 holdout records occur in the searchable GeoLex inventory. The split has no shared IDs with Silver. Use a separate adjudicated corpus to measure retrieval or translation quality. [Split manifest](../benchmarks/manifests/v4_silver_holdout_manifest.json) · [Human review status](../reports/HUMAN_REVIEW_STATUS.md)

## Knowledge Banks & Recipes
- **DIA Knowledge:** `knowledge/arabic/diacritization/` (`morphology/`, `grammar/`, `phonology/`, `lexical_rules/`, `ambiguity/ambiguity_cases.json` [`430` families] & `seeds_and_pairs.json`, `scientific_terms/terms_500.json`, `geographical_names/gazetteer.json` [`15,873` entries])
- **Translation Knowledge:** `knowledge/translation/` (`packs/{en,fr,es,de,ru,zh,t3_experimental}/pack.json`, `shared_glossary.json`, `sources/resource_evaluations.json`)
- **Translation Recipes (`TR01–TR20`):** [Translation Recipes Index](../workflows/recipes/translation/README.md)
- **Diacritization Recipes (`DIA01–DIA17`):** [DIA Recipes Index](../workflows/recipes/diacritization/README.md)
- **Existing V4.1 Recipes (`R1–R4`, `P1–P3`, `S1`, `E1–E4`, `G1–G2`):** [Workflows Directory](../workflows/recipes/)

## Executable Scripts & Benchmarks
- **DIA Engine:** `scripts/diacritization/` (`__init__.py`, `unicode_contract.py`, `protected_spans.py`, `morph_syntax_analyzer.py`, `selective_engine.py`, `operations.py`, `reviewer.py`, `evaluator.py`, `doc_adapter.py`, `cli.py`)
- **Translation Engine:** `scripts/translation/` (`__init__.py`, `glossary.py`, `translation_memory.py`, `claim_and_numbers.py`, `evaluator.py`, `pipeline.py`, `doc_pipeline.py`, `cli.py`)
- **Benchmark Harness (`sirag_bench`):** [Benchmarks README](../benchmarks/README.md) · [Split Policy](../benchmarks/split_policy.md) · [Data Cards](../benchmarks/data_cards/) · [Manifests](../benchmarks/manifests/) · `scripts/benchmark/` · `scripts/sirag_bench.py`

## Verification Reports & Acceptance Matrix
- [Unified Acceptance Matrix](../reports/TRANSLATION_DIACRITIZATION_ACCEPTANCE_MATRIX.md) · [Baseline 101 Method Matrix](../reports/METHOD_ACCEPTANCE_MATRIX.json) · [V2 27 Method Matrix](../reports/V2_METHOD_ACCEPTANCE_MATRIX.json)
- [Quality Max V2 Receipt (`42,000` Cases)](../reports/quality_max_receipt.json) · [V2 Execution Tracker](../reports/SIRAG_V2_EXECUTION_TRACKER.json) · [Master 19-Facet Indexes](../knowledge/indexes/master_indexes.json)
- [30 Geographic Branches (17 Human + 12 Physical/Geo + BR-24 Water)](../knowledge/branches/human_geography_branches.json) · [Physical & Geoscience Branches](../knowledge/branches/physical_geoscience_branches.json)
- [Groundwater Independent Research Field (10 Subfields, 9 Indexes)](../knowledge/groundwater/research_field.json) · [Surface Hydrology Specs](../knowledge/hydrology/specs.json) · [9 Drainage Country Codes](../knowledge/hydraulics/country_profiles.json)
- [GeoAI / AlphaEarth / Cloud EO Specs](../knowledge/geoai/foundation_models_registry.json) · [Read-Only IoT SensorThings Contracts](../knowledge/iot/sensorthings_contracts.json) · [A2A Agent Card](../integrations/a2a/agent-card.json)
- [Latest Benchmark Reports](../reports/benchmarks/)

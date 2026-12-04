# SIRAG Master Knowledge & Feature Index

A structured navigation hub across SIRAG's research workflows, Scientific Translation (`TR`), Arabic Diacritization (`DIA`), Benchmarks, Schemas, Recipes, and Verification Reports.

## Core Entrypoints
- [Main Skill Definition (Workspace)](../SKILL.md) · [Standalone Canonical Skill](../standalone/SKILL.md)
- [Arabic Diacritization Specialist (`Mode DIA`, 61st skill)](../skills/arabic-diacritization/SKILL.md)
- [Academic Translation Specialist](../skills/academic-translation/SKILL.md) · [Arabic Proofreading](../skills/arabic-proofreading/SKILL.md) · [Document Production](../skills/document-production/SKILL.md)
- [README (English)](../README.md) · [الدليل العربي (Arabic README)](../README.ar.md) · [Web Portal (`index.html`)](../index.html)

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

## Knowledge Banks & Recipes
- **DIA Knowledge:** `knowledge/arabic/diacritization/` (`morphology/`, `grammar/`, `phonology/`, `lexical_rules/`, `ambiguity/seeds_and_pairs.json`, `scientific_terms/terms_500.json`, `geographical_names/gazetteer.json`, `common_errors/error_patterns.json`, `sources/resource_evaluations.json`)
- **Translation Knowledge:** `knowledge/translation/` (`packs/{en,fr,es,de,ru,zh,t3_experimental}/pack.json`, `shared_glossary.json`, `sources/resource_evaluations.json`)
- **Translation Recipes (`TR01–TR20`):** [Translation Recipes Index](../workflows/recipes/translation/README.md)
- **Diacritization Recipes (`DIA01–DIA17`):** [DIA Recipes Index](../workflows/recipes/diacritization/README.md)
- **Existing V4.1 Recipes (`R1–R4`, `P1–P3`, `S1`, `E1–E4`, `G1–G2`):** [Workflows Directory](../workflows/recipes/)

## Executable Scripts & Benchmarks
- **DIA Engine:** `scripts/diacritization/` (`__init__.py`, `unicode_contract.py`, `protected_spans.py`, `morph_syntax_analyzer.py`, `selective_engine.py`, `operations.py`, `reviewer.py`, `evaluator.py`, `doc_adapter.py`, `cli.py`)
- **Translation Engine:** `scripts/translation/` (`__init__.py`, `glossary.py`, `translation_memory.py`, `claim_and_numbers.py`, `evaluator.py`, `pipeline.py`, `doc_pipeline.py`, `cli.py`)
- **Benchmark Harness (`sirag_bench`):** [Benchmarks README](../benchmarks/README.md) · [Split Policy](../benchmarks/split_policy.md) · [Data Cards](../benchmarks/data_cards/) · [Manifests](../benchmarks/manifests/) · `scripts/benchmark/` · `scripts/sirag_bench.py`

## Verification Reports & Acceptance Matrix
- [Unified Acceptance Matrix](../reports/TRANSLATION_DIACRITIZATION_ACCEPTANCE_MATRIX.md)
- [Section 7 Resource & License Evaluation](../reports/translation/SECTION7_RESOURCE_EVALUATION.md)
- [Phase 0 Inventory & Baseline](../reports/translation/PH00_INVENTORY_AND_BASELINE.md)
- [Microsoft Word COM & Document Verification](../reports/diacritization/WORD_COM_VERIFICATION.md)
- [Latest Benchmark Reports](../reports/benchmarks/)

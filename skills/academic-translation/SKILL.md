---
name: academic-translation
description: "Translate meaning, units, equations and citations faithfully; maintain bilingual term glossary; flag ambiguity. DO NOT use for monolingual proofreading when no translation between languages was requested."
metadata:
  version: "0.2.0-dev"
---
# academic-translation

## Activation and input
Source text, target language and glossary. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Preserve units, citations, equations, distinctions and uncertainty
2. map repeated technical terms
3. mark ambiguous terminology
4. compare source/target claim and numeric inventory.

## Output contract
Translation and glossary if requested. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not add explanations within translated text unless requested.

## Resources
Detailed governing requirements: [master plan §6](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Multilingual operation
Respect independent research, source, search, review and output languages. See [multilingual policy](../../docs/MULTILINGUAL_RESEARCH.md). Do not force translation, discard non-English evidence or assume language-specific tool support. Preserve original references and verify terminology with relevant native-language sources.

## Scientific Translation Pipeline & DIA Hooks
Follow [translation engine architecture](../../docs/TRANSLATION_ENGINE.md) and [translation limits](../../docs/TRANSLATION_LIMITS.md) (`S0→S1→S1b→S2→S3→S3b→S4(RV)→S5(RW)→S6(PR)→S6b(DIA)→S7(FV)→S8`). Apply independent assurance levels (`L0–L3`, labeling L3 as "Ready for final human review" only — never human certification) per direction across `T1 (AR↔EN)`, `T2 (AR↔FR/ES/DE/RU/ZH)`, and `T3` (capped at `L0–L1` experimental); avoid hidden English pivots. Enforce contextual entity–value–unit parity, claim-strength fidelity, project-isolated TMX/XLIFF memory (`scripts/translation/translation_memory.py`), morphological inflection tolerance on locked glossaries (`scripts/translation/glossary.py`), and optional `S1b`/`S6b` Arabic diacritization via `arabic-diacritization` / `scripts/translation/pipeline.py`. Recipes: `workflows/recipes/translation/TR01..TR20.md`.

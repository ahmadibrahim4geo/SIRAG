# SIRAG V4.1 Phase 10 Final Acceptance Report

The [current fixture metrics](KNOWLEDGE_GATE_METRICS.json) supersede the initial screening baseline below and include category denominators and F0.5. Independent language acceptance remains open.

- **Phase**: 10 — Knowledge Core Gate G1/G2 & Unified Retrieval Router (`AcademicKnowledgeQuery` + Geospatial Visual/Method Router)
- **Status**: `FIXTURE_PASS` (with explicit deterministic recall & human validation caveats below)
- **Date**: 2026-12-04

## Deliverables & Observed Files
- [core/knowledge-router/lookup.mjs](file:///d:/My%20Software/Skills/SIRAG/core/knowledge-router/lookup.mjs) — implements `queryAcademicAndGeoKnowledge` + `lookupGeospatialVisualAndMethodGuidance` uniting language rules, phrase frames, claim-strength rules, section models, disputed variants, bilingual concepts, palettes, classification/CRS rules, and method guidance.
- [scripts/operation_registry.mjs](file:///d:/My Software\Skills/SIRAG/scripts/operation_registry.mjs) (`knowledgeQuery`), [scripts/sirag_mcp.mjs](file:///d:/My%20Software/Skills/SIRAG/scripts/sirag_mcp.mjs) (`sirag_lookup_knowledge`, `sirag_term_consistency`).
- [scripts/evaluate_knowledge_gate.mjs](file:///d:/My%20Software/Skills/SIRAG/scripts/evaluate_knowledge_gate.mjs) & [tests/benchmarks/phase10_knowledge_gate.test.mjs](file:///d:/My%20Software/Skills/SIRAG/tests/benchmarks/phase10_knowledge_gate.test.mjs).
- [reports/KNOWLEDGE_GATE_METRICS.json](file:///d:/My%20Software/Skills/SIRAG/reports/KNOWLEDGE_GATE_METRICS.json).

## Observed Gate G1/G2 Metrics (Unmodified Frozen Holdout, SHA-256 Verified)
- **Total frozen holdout items**: `300` (`100 CONFIRMED_ERROR`, `100 VALID_CORRECT/PERMISSIBLE/PROTECTED`, `100 SCIENTIFIC_REVIEW`)
- **L1 Precision**: `1.0000` (`23 TP / 0 FP`, threshold `>= 0.95` -> **PASS**)
- **Valid / Permissible / Protected False Alarm Rate**: `0.0000` (`0/100`, threshold `<= 0.05` -> **PASS**)
- **Protected-Span Violations (`﴿...﴾`, `«...»`, `` `...` ``, `$...$`, `EPSG:...`, URLs/DOIs)**: `0` (threshold `== 0` -> **PASS**)
- **L1 Deterministic Rule Recall**: `0.2300` (`23/100` — closed-vocabulary regexes detect high-precision known surface errors and leave open-vocabulary inflections e.g. `إن المرصدان`, `كلا الشبكتين` for contextual LLM/morphological review without guessing).
- **L3 Deterministic Caution Hits on Holdout**: `0/100` prior to Phase 13–14 multi-layer `document-map` + `weak-paragraph-detector` integration.
- **Geospatial Map/Chart & Method Selection Accuracy**: `1.0000` (`20/20`, threshold `>= 0.90` -> **PASS**)

## Verification Evidence
- `node --test tests/integration/adaptive-profile.test.mjs tests/integration/sirag-mcp.test.mjs tests/benchmarks/phase10_knowledge_gate.test.mjs`: `4/4 pass`
- `python -B -m unittest tests/test_unified_docx_review.py -v`: `11/11 pass`
- `python -B scripts/anti_stub_scan.py`: `PASS`

## What Was Not Completed / Deferred
- `INDEPENDENTLY_VALIDATED` remains unattained (`independent_human_validation: false`); optional CAMeL morphological analyzer integration remains optional outside base Python 3.14.
- L3 semantic scientific review coverage (`SCIENTIFIC_REVIEW` items) will be implemented and re-measured in Phases 13–14 and Phase 30 benchmarks.

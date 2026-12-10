# Recipe: Academic Content Rationalization, Safe Reduction & Defense (`academic-content-reduction`)

- **Workflow ID**: `academic-content-reduction` (composable workflow reusing `scientific-review`, `peer-review`, `thesis-dissertation-structure`, and Role E — NOT skill #62)
- **Default Mode**: `DIAGNOSE_ONLY` (`write_authorization: false`, `network_policy: DENY_BY_DEFAULT`)
- **Supported Modes**: `DIAGNOSE_ONLY`, `CONSERVATIVE`, `BALANCED`, `INTENSIVE_SAFE`, `TARGET_LIMIT`, `EXAMINER_REVIEW`, `DEFEND_CONTENT`, `RESPOND_TO_REVIEWER`, `ABSTRACT_OR_SUMMARY`, `STRUCTURE_ONLY`, `VISUALS_ONLY`, `PARAGRAPH_ONLY`

## Execution Sequence
1. Parse natural-language intent (Arabic MSA, Egyptian Arabic, English) via `routeAcrNaturalLanguageIntent` in `core/acr/acr-engine-v12.mjs`.
2. Validate `ACRTaskContract` (`validateAcrTaskContract`) and compute `input_sha256`.
3. Inspect document non-destructively (`scripts/acr_document_engine.py --analyze-docx <file>`), verifying security (`T28`), prompt-injection data framing (`T24`), and text-layer coverage (`T22`).
4. Build reverse outline, atomic claims, evidence graph, and run counterfactual deletion simulation (`simulateCounterfactualDeletion`), querying local FTS5 (`knowledge/academic-content-reduction/indexes/acr_fts5.sqlite`) for rules (`ACR-R01..R25`) and counterexamples.
5. Deliver explainable Arabic/English report with `KEEP / CONDENSE / REPHRASE / MERGE / RELOCATE / APPENDIX / DELETE / DEFER` + `KEEP_AND_JUSTIFY` reviewer defense (`T29`, `T40`).
6. ONLY after explicit researcher approval bound to exact `input_sha256`, apply approved edits via Copy-on-Write (`apply_approved_docx`) with post-edit verification and atomic rollback (`T36`).

# Quality Extensions & Academic Writing Authenticity (AWT v2.0)

`scripts/quality_extensions.mjs` contains deterministic preflight utilities: coordinate DD/DMS parsing (Arabic/Latin digits, explicit decimal-comma opt-in, signed hemisphere checks), declared column/axis/CRS screening, style format and asset-code matching, grayscale and approximate color-vision simulations, local consent-gated descriptive author profiles (`profileWriting`, `academicStyleProfile`, `adaptArabicAcademicStyle`), legacy exact repeated-sentence review (`authenticityReview`), and unknown-method discovery plans (`methodDiscovery`).

## Academic Writing Authenticity Engine (`scripts/academic_writing_authenticity.mjs`)
Re-exported from `scripts/quality_extensions.mjs` without altering legacy `authenticityReview(text)`:
- **`preparePreDraftAuthenticityContext()` (`AWT-PRE`):** Binds `TaskContract`, approved outline, discipline guardrails, and section model (`sections-and-paragraphs.json`) before drafting.
- **`reviewAcademicWritingAuthenticity(input, options)` (`H01–H06`):** Runs all `30` contextual rules (`AWT-01..30` from `knowledge/arabic-academic/rules/awt-rules.jsonl` and `awt-discipline-contexts.json`) with exact UTF-16 offsets, extended protected-span locks (Quran, URLs, DOIs, EPSG, coords, ranges, Latin & Arabic-Indic numbers/units, table/figure labels, satellites/sensors), overlap root-cause deduplication (`related_rule_ids`), `DISMISSED` counterexample audit, consented `H05` minimal proposals (`proposeContextualEdit`), and strict Scope Lock. Always returns `ai_probability: null`, `human_score: null`, `authorship: "NOT_DETERMINED"`, and `evasion_supported: false`.
- **`verifyAuthenticityEdit(original, proposed, options)` (`H07`):** Blocks any edit that drops/alters protected spans, Latin/Arabic-Indic numbers, citations, or negation, introduces ungrounded numbers, or triggers `detectClaimStrengthDrift` (`scripts/academic_evidence.mjs`).
- **`toUnifiedDocxFindings(awtReport, options)` (`H08`):** Exports paragraph-local UTF-16 findings compatible with `scripts/unified_docx_review.py --findings` and `scripts/word_native_review.py`, keeping scientific/evidence/integrity/terminology/redundancy findings strictly Comments-only.

Run `node --test tests/quality_extensions.test.mjs tests/awt_engine.test.mjs`. Independent human evaluation (`E-T5`) remains `DEFERRED_ROADMAP`.

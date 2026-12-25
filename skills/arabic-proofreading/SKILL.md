---
name: arabic-proofreading
description: "Distinguish spelling, grammar, punctuation and style; correct only authorized categories; preserve intentional Arabic diacritics and names. DO NOT use for English manuscripts (use english-proofreading) or unauthorized scientific rewriting beyond spelling/grammar/punctuation."
metadata:
  version: "4.7.0"
---
# arabic-proofreading

## Activation and input
Original text, requested category and output mode. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Identify exact offsets
2. distinguish spelling, grammar and style
3. preserve names and diacritics
4. apply explicit nonoverlapping edits only
5. compare facts, numbers and citations
6. preserve original.

## Output contract
Report or authorized copy, with before/after and rationale. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Example بإرتفاع → بارتفاع; do not fix scientific error in spelling-only mode.

## Resources
Detailed governing requirements: [master plan §7](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Arabic deep review and exact-span tool
Follow [Arabic language review](../../docs/ARABIC_LANGUAGE_REVIEW.md) and the curated orthography rule library. Run `arabic_proofread.py` in report-only mode first, screen all context, names, citations and quotations; explicitly approve individual issue IDs before making an exact-span copy. Contextual grammar, morphology, terminology and style require semantic review; do not claim model integration without actual execution. No manuscript sent externally. Do not convert acceptable variants into errors.

Optional local dictionary screening via `arabic_dictionary.py`; unknown words are not confirmed errors. Reviewer-approved contextual edits can use exact-span `approved_custom_edits`; protect meaning, facts, citations and names. No automatic model install.

## Syntax, Morphology & Scientific Rhetoric Screening
Consult [Arabic syntax, morphology and scientific rhetoric](../../knowledge/disciplinary-guides/arabic-rhetoric-syntax-morphology.md) and [interactive dialogue engine](../../knowledge/disciplinary-guides/interactive-research-dialogue-engine.md). Distinguish confirmed errors (`CONFIRMED_ERROR`) from likely errors (`LIKELY_ERROR`), optional style improvements (`STYLE_SUGGESTION`), and protected segments (`PROTECTED / SKIPPED`)—never flag contextually valid expressions such as `أثّر على` or `يلعب دورًا` as categorical grammar faults without examining context. Use `scripts/unified_docx_review.py` on an independent copy (`SHA-256` checked) following the **Two-Stage Word Review Workflow**: (1) **Stage 1 diagnostic copy** (`--mode red-comments --color-by-category --author-by-category`) when the researcher wants to inspect errors in exact category colors + clean Arabic RTL proposal comments (`الأصل ← المقترح` + `السبب`, dedicated cover-sheet page break) with **100% untouched original text** and non-black citations flagged (`CITATION-COLOR-NONSTANDARD`) without mutating text; then **always offer Stage 2** with an explicit choice between **`clean-revised-copy`** (clean final copy, zero colors/comments, citations normalized to `#000000`) OR **`track-and-comments` (`--author-by-category`)** (genuine OOXML Track Changes `w:del`/`w:ins` actionable via Word **Accept / Reject** + clean RTL comments + citations normalized to `#000000`). Run `node scripts/sirag.mjs auditAcademicText <doc.json>` for structured drafts. Do not alter facts or style silently when scope is `spelling-only`.

## Diacritic Review Integration (Mode DIA)
When diacritics are explicitly inspected or requested inside proofreading, delegate to `arabic-diacritization` (`Mode DIA` / `scripts/diacritization/operations.py`): default to `REVIEW` first, obtain explicit scope before `CORRECT`/`COMPLETE`/`REMOVE`, and never treat valid variants (e.g., Shadda + vowel or `VAR-HAMZA-MASOOL`) or protected spans as errors.

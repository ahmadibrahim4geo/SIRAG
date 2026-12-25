---
name: document-production
description: "Honor requested templates, RTL/LTR, formats and review mode; preserve original and validate actual outputs. DO NOT use when no formatted document or report artifact was requested (avoid bloat on map-only or simple questions)."
metadata:
  version: "4.7.0"
---
# document-production

## Activation and input
Requested format, templates and review mode. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Preserve original hash
2. create new output only as authorized
3. maintain RTL/LTR, styles, fields, figures, citations and pagination
4. check true tracked changes vs visual fallback
5. inspect final export.

## Output contract
Editable or requested output and issue log. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
If native rendering or document preservation cannot be verified, disclose limits.

## Resources
Detailed governing requirements: [master plan §23](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Tested local implementation path
For Microsoft Word `.docx` editorial review, use `scripts/unified_docx_review.py` (backed by `scripts/word_native_review.py`) with strict **Two-Stage Separation**: (1) **Stage 1 diagnostic copy** (`--mode red-comments --color-by-category --author-by-category`) preserves 100% untouched original wording with exact high-contrast category colors, clean Arabic RTL proposal comments (`الأصل ← المقترح` + `السبب`, Modern Comments preserved), a dedicated cover-sheet page break (`w:br w:type="page"`), and non-black citation flagging (`CITATION-COLOR-NONSTANDARD`); (2) **Stage 2 after researcher approval** offers either **`clean-revised-copy`** (clean final copy, zero colors/comments, all cross-run/Arabic-Indic/institutional colored citations normalized to `#000000`) OR **`track-and-comments`** (exact span-level OOXML Track Changes `w:del`/`w:ins` across runs and table cells, actionable via Word **Accept / Reject** buttons, verified on Windows Word COM via `scripts/verify_word_native_review_com.py`, plus round-trip `decision-audit`). Legacy `scripts/word_revisions.py` and `scripts/review_modes.py` remain bounded single-run helpers.
See [Native extensions](../../docs/NATIVE_EXTENSIONS.md) for invocation and limitations.

## Additional validated component path
Use `review_modes.py` for classic comment, highlight, red, red-underline or clean scoped changes. Use `word_revisions.py` for tracked markup. Local fixtures passed; Word application acceptance remains untested.
See [Quality](../../docs/QUALITY_EXTENSIONS.md), [Governance](../../docs/GOVERNANCE_EXTENSIONS.md), [Review modes](../../docs/REVIEW_MODES.md) and [Research project](../../docs/RESEARCH_PROJECT.md) as applicable. Fixtures are bounded; do not claim host acceptance.

## Full academic document route
For a full research paper, thesis, report, proposal or chapter, or authorized structural/formatting review, use [Arabic academic document workflow](../../docs/ARABIC_ACADEMIC_DOCUMENTS.md) and the six document specialists. Honor the supplied outline and institution rules. Do not deliver a few sample paragraphs when a complete document was requested; disclose missing evidence and native rendering limits. Preserve narrow proofreading/report-only scope.

## Repair existing academic documents
For authorized numbering/index repair, route to [existing document repair plan](../../docs/SIRAG_EXISTING_DOCUMENT_NUMBERING_REPAIR_PLAN.md), not new-document assembly. Use read-only inventory, source-hash-bound reviewed operations, preserved copy, native refresh and final independent evidence. Retain citations, equations, original assets and all nonauthorized content. Report-only remains read-only.

## Selective advisory output
Use the interactive advisory workflow and current source hash to apply only selected approved issues. For corrected paragraphs only, use scripts/advisory_paragraphs.py (DOCX/HTML/JSON) or equivalent supported host; color changed words alone, no unchanged paragraphs, and distinguish from actual Track Changes. Use native repair and validation after authorized layout changes.

## Translation & Arabic Diacritization File Protection
For translated or diacritized academic DOCX/CSV/XLSX/MD/HTML deliverables, route through `scripts/diacritization/doc_adapter.py` and `scripts/translation/doc_pipeline.py` on a new atomic output copy; preserve runs, hyperlinks, fields, equations, formulas, coordinates, and `SHA-256` original provenance, and emit explicit OCR warnings on scanned PDFs.

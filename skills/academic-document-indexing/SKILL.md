---
name: academic-document-indexing
description: "Create and review actual heading hierarchy, table of contents, lists of tables/figures/maps and internal references. DO NOT use for proofreading prose or formatting plain paragraphs without headings/TOC/index tasks."
metadata:
  version: "4.7.0"
---
# academic-document-indexing

## Activation
Only within locked TaskContract. Full-document creation or authorized formatting/structural review; spelling-only and report-only do not authorize additional changes.

## Procedure
Use semantic Word heading styles or outline levels and genuine TOC fields; no manually guessed page numbers. Index only authorized existing headings; no duplicate TOC. Captions and sequential numbering must preserve existing identifiers and live cross references; do not convert Zotero/Mendeley fields to plain text. Supported caption/list kinds include `tables`, `figures`, `maps`, `photos`, `charts`, `plates`, `equations`, `appendices`, and `satellites` (`مرئية`). When `caption_scheme` is `modern_unified`, maps and charts share `SEQ Figure` (`شكل`) and `TOC \c "Figure"`; when `thesis_separated`, satellite images use an independent `SEQ Satellite` (`مرئية`) sequence. To exclude `SIRAG Abstract Heading EN` from `TOC \o "1-9" \h \z \u` (`abstract_en_in_toc: false`), base it on `Normal` with `outlineLvl=9` rather than inheriting `outlineLvl=0` from `Heading1`. Offer researchers a choice of `index_layout`: `"classic_toc"` (default Word `TOC` / `TOC \c` dot leaders) or `"table"` (clean bordered RTL/LTR Word table with `tblHeader`, `cantSplit`, and live `REF`/`PAGEREF` fields referencing stable `SIRAG_` bookmarks — no invented page numbers), either globally or per list via a mapping (e.g. `{"contents": "classic_toc", "tables": "table", "figures": "table"}`). Where lists of tables/figures/maps or section-specific numbering are requested, use actual host-supported fields/sections and validate on rendered pages. If field updates unavailable, report pending refresh and never claim page numbers are final.

## Output contract
Real fields or explicitly pending field refresh; list/cross-reference audit when requested.

## Execution and limits
See [Arabic academic document workflow](../../docs/ARABIC_ACADEMIC_DOCUMENTS.md), [profiles](../../templates/academic-documents/profiles.json), [outline templates](../../templates/academic-documents/outlines.json) and [local DOCX adapter](../../scripts/academic_docx.py). Automated structural inspection is not native visual validation or scientific peer review.

## Final synchronization
Follow [numbering expansion plan](../../docs/SIRAG_ACADEMIC_NUMBERING_AND_INDEXING_EXPANSION_PLAN.md). Require stable target IDs, independently observed printed labels and physical pages. Use [validator](../../scripts/academic_index_validator.py) and [guarded Word refresh](../../scripts/academic_field_refresh.py). Do not claim final acceptance from successful refresh alone. Missing observations or changed hashes invalidate acceptance.

### Actual PDF evidence (linked index rows)
Use `python scripts/academic_pdf_index_evidence.py locators.json final.docx final.pdf --ledger-out evidence.json` to extract printed labels and internal link destinations from actual PDF text regions using reviewed row/target locators. The script checks anchor text and compares physical destinations with independently located target pages, then validates the resulting ledger. It does not discover every row automatically; ambiguous RTL text, missing links and unsupported reference types require reviewed manual evidence. Do not treat this as native Word or visual acceptance.

## Existing-document repair route
Read [existing document repair plan](../../docs/SIRAG_EXISTING_DOCUMENT_NUMBERING_REPAIR_PLAN.md). Diagnose with `scripts/academic_document_repair.py source.docx`; prepare reviewed exact paragraph/section operations from actual context, repair a new copy and preserve all unrelated scientific content. Convert only identified manual indexes/captions/headings/references; do not duplicate live fields. Then refresh and independently verify all rendered index results. Report unresolved complex/protected elements.

## Numbering policy choice
Offer continuous decimal from 0/1, visible/hidden-counted/excluded cover, or Arabic abjad/alphabetic, Latin or Roman preliminary pages and restarted decimal main matter. Institution overrides preference; no mandatory fixed scheme. Use real page fields and actual native rendered evidence; Arabic-letter and zero-start OOXML tests do not prove Word display.

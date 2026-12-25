---
name: arabic-academic-formatting
description: "Format Arabic scientific Word documents with configurable RTL, hierarchy, typography, paragraph spacing and page layout; preserve mixed-language content. DO NOT use for English-only layouts or unauthorized content rewriting when only formatting is requested."
metadata:
  version: "4.7.0"
---
# arabic-academic-formatting

## Activation
Only within locked TaskContract. Full-document creation or authorized formatting/structural review; spelling-only and report-only do not authorize additional changes.

## Procedure
Institution/journal template wins over default templates; if an explicit researcher instruction conflicts with a supplied template, flag the conflict once before applying the approved choice. Set semantic Word styles in `word/styles.xml` (`Normal`, `SIRAG Body EN`, `Heading 1–9`, `SIRAG Heading EN 1–3`, `SIRAG Abstract Heading AR/EN`, `SIRAG Caption *`, `SIRAG Visual Source`, `SIRAG Front Heading`, `SIRAG Reference AR/EN`) with theme font overrides stripped. For OOXML BiDi in `compatibilityMode=15`: RTL paragraphs (`w:bidi="1"`) MUST use `w:jc="start"` for right alignment (never `w:jc="right"`, which Word 16 flips left); LTR paragraphs (`w:bidi="0"`) use `w:jc="left"`. Set Arabic complex-script and Latin fonts/sizes independently, keep mixed Arabic+Latin runs anchored with `w:rtl="1"` inside RTL paragraphs while splitting URLs/DOIs into pure LTR (`w:rtl="0"`) runs. Insert visuals inline-only with `keep_with_next` linking image, caption, and source; enforce `tblHeader` on table headers and `cantSplit` on regular body rows. Support `caption_scheme` (`legacy` | `modern_unified` | `thesis_separated`), `caption_placement` (`modern_default` | `apa7_top_caption` | `traditional_source_above`), and bilingual `الملخص` (RTL/right) vs `Abstract` (LTR/left). Tables may have RTL layout (`bidiVisual`) without reversing stored cells or changing data. Enforce international academic typography for in-text citations (APA 7th / Chicago / IEEE / Arab university standards): in-text citations MUST always use standard black body color (`#000000`), never red or decorative colors—normalize red/colored citation runs to `#000000`. Never apply formatting to unapproved paragraphs, protected fields, revisions or live citations. Inspect actual rendered pages, margins, line wraps, blank pages, heading breaks, footnotes, captions and tables. Font presence/rights and Word/PDF fidelity must be verified.

## Output contract
Editable DOCX copy, applied style profile and exception log when relevant.

## Execution and limits
See [Arabic academic document workflow](../../docs/ARABIC_ACADEMIC_DOCUMENTS.md), [profiles](../../templates/academic-documents/profiles.json), [outline templates](../../templates/academic-documents/outlines.json) and [local DOCX adapter](../../scripts/academic_docx.py). Automated structural inspection is not native visual validation or scientific peer review.

---
name: arabic-academic-formatting
description: "Format Arabic scientific Word documents with configurable RTL, hierarchy, typography, paragraph spacing and page layout; preserve mixed-language content. DO NOT use for English-only layouts or unauthorized content rewriting when only formatting is requested."
metadata:
  version: "0.3.0-dev"
---
# arabic-academic-formatting

## Activation
Only within locked TaskContract. Full-document creation or authorized formatting/structural review; spelling-only and report-only do not authorize additional changes.

## Procedure
Institution/journal template wins, then explicit user settings, then disclosed fallback profile. Set paragraph RTL and appropriate alignment, Arabic complex-script fonts and sizes, Latin font independently, actual heading hierarchy, spacing and widow/orphan controls. Preserve Latin references, acronyms, DOI, URLs, equations, numbers, punctuation and direction; do not reverse text or change numeral glyphs without request. Tables may have RTL layout but do not reverse stored cells or change data. Never apply formatting to unapproved paragraphs, protected fields, revisions or live citations. Inspect actual rendered pages, margins, line wraps, blank pages, heading breaks, footnotes, captions and tables. Font presence/rights and Word/PDF fidelity must be verified.

## Output contract
Editable DOCX copy, applied style profile and exception log when relevant.

## Execution and limits
See [Arabic academic document workflow](../../docs/ARABIC_ACADEMIC_DOCUMENTS.md), [profiles](../../templates/academic-documents/profiles.json), [outline templates](../../templates/academic-documents/outlines.json) and [local DOCX adapter](../../scripts/academic_docx.py). Automated structural inspection is not native visual validation or scientific peer review.

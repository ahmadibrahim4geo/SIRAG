---
name: academic-document-quality-assurance
description: "Review academic document completeness, Arabic layout and preservation before delivery."
metadata:
  version: "0.3.0-dev"
---
# academic-document-quality-assurance

## Activation
Only within locked TaskContract. Full-document creation or authorized formatting/structural review; spelling-only and report-only do not authorize additional changes.

## Procedure
Compare actual outline to approved outline, flag missing, duplicate, out-of-order and empty sections; review actual body content and verified evidence separately from headings. Check body/heading style, bilingual direction, tables/figures/maps, sources, units, citations, pagination, TOC and lists; preserve original hashes and protected OOXML parts. Open output in supported renderer and inspect each page at relevant scale, especially RTL and overflow. If unavailable, label structural checks separately from native Word/PDF rendering. Report actual deficiencies; never mark missing sections complete.

## Output contract
Requested clean copy and/or actionable audit with locations, severity, verification status and unresolved items.

## Execution and limits
See [Arabic academic document workflow](../../docs/ARABIC_ACADEMIC_DOCUMENTS.md), [profiles](../../templates/academic-documents/profiles.json), [outline templates](../../templates/academic-documents/outlines.json) and [local DOCX adapter](../../scripts/academic_docx.py). Automated structural inspection is not native visual validation or scientific peer review.

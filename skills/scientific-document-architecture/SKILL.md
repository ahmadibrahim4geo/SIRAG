---
name: scientific-document-architecture
description: "Design and audit a scientific outline for a complete research document, matching an approved table of contents and scope. DO NOT use for localized sentence proofreading or isolated map tasks."
metadata:
  version: "0.3.0-dev"
---
# scientific-document-architecture

## Activation
Only within locked TaskContract. Full-document creation or authorized formatting/structural review; spelling-only and report-only do not authorize additional changes.

## Procedure
Identify document type, target institution, audience, required length and supplied outline. Treat an approved outline as binding; map every requested section to content, sources, and status (complete, partial, missing, not applicable). Use templates as flexible guidance, never silently reorder or invent sections. Distinguish structural heading from substance: an empty heading is not a completed chapter. For uploaded documents inventory actual headings, sections, figures, tables and reference list; propose an ordered repair plan. For formatting-only, style existing content and report missing sections; no new scientific prose. For full creation, populate every requested section with verified material and explicitly report unavailable evidence. Review continuity and links between objectives, methods, results, discussion and conclusion.

## Output contract
Approved outline, coverage matrix, actual document if requested and authorized.

## Execution and limits
See [Arabic academic document workflow](../../docs/ARABIC_ACADEMIC_DOCUMENTS.md), [profiles](../../templates/academic-documents/profiles.json), [outline templates](../../templates/academic-documents/outlines.json) and [local DOCX adapter](../../scripts/academic_docx.py). Automated structural inspection is not native visual validation or scientific peer review.

## Evidence-grounded academic production
Read [academic writing and evidence](../../docs/ACADEMIC_WRITING_EVIDENCE.md). Before full-document assembly, audit the actual outline, section text, claim-source locators, citation inventory and objective-method-result links using `academicEvidence` or equivalent reviewed ledger. Do not mark a structurally complete file as scientific acceptance; maintain multilingual support and narrow edit scopes.

## Approval and visual linkage
Present outline and materially relevant changes for approval, free-text revision, discussion or delegation; honor clear instructions without redundant questions. Bind decisions to proposal and input versions. Associate each approved visual title/ID with objective, section, method, narrative, caption and requested list entry; no orphan visuals or invented findings. See [expansion](../../docs/SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md).

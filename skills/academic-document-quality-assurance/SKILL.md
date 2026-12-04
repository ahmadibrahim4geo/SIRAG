---
name: academic-document-quality-assurance
description: "Review academic document completeness, Arabic layout and preservation before delivery. DO NOT use to generate new scientific content or inspect raw GIS layers."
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

## Evidence-grounded academic production
Read [academic writing and evidence](../../docs/ACADEMIC_WRITING_EVIDENCE.md). Before full-document assembly, audit the actual outline, section text, claim-source locators, citation inventory and objective-method-result links using `academicEvidence` or equivalent reviewed ledger. Do not mark a structurally complete file as scientific acceptance; maintain multilingual support and narrow edit scopes.

## Numbering acceptance
Follow [numbering expansion plan](../../docs/SIRAG_ACADEMIC_NUMBERING_AND_INDEXING_EXPANSION_PLAN.md). After final layout independently compare every requested index row and reference against actual rendered targets and printed labels. Run `scripts/academic_index_validator.py` where available. A refresh or render smoke test is not proof. Report missing, stale, duplicated, wrong, ambiguous and unverified items separately; invalidate on later changes.

## Existing document repair QA
Compare the original and repaired copy; verify the exact approved changes, unchanged scientific text and protected package parts, no duplicate native indexes or dangling references. Apply the final numbering gate from the existing document repair plan. Report structural repair separately from actual page verification.

## Final visual and decision QA
Compare approved proposal versions and actual delivered maps/figures/tables. Check title, caption, sequential number, source, units, data values, body reference and interpretation, requested list entry and final printed page. Missing approved visual requires explicit status/reason/remedy, never PASS. Verify actual layout and font readability, source/claim counts and output profile, disclose structural-only vs rendered evidence. See [expansion](../../docs/SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md).

For structural visual ledger validation, invoke `reviewVisualPlan` from `core/role-router/visual-delivery-gate.mjs` where available. Do not equate structural PASS with scientific verification or actual file inspection.

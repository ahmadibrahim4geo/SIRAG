---
name: scientific-report-production
description: "Produce complete scientific/technical reports, source evaluation reports, research proposals and standalone chapters with coherent evidence and professional layout. إعداد التقارير العلمية وتقارير المصادر والمقترحات البحثية المتكاملة. DO NOT use when the user asked strictly for a standalone single map or code snippet without a multi-section report."
metadata:
  version: "4.7.0"
---
# scientific-report-production

## Activation
Only within locked TaskContract. Full-document creation or authorized formatting/structural review; spelling-only and report-only do not authorize additional changes.

## Procedure
Distinguish research paper, technical report, proposal, chapter and executive report. Derive outline from user goals, supplied contents, and official template; do not pad to requested pages with repetition. Make goals, data, methods, results, discussion, limitations, conclusion and references appropriate to type; proposals must not present anticipated results as observed. If user wants a complete file, deliver actual file rather than a few sample paragraphs. Cover all approved sections; use tables/maps only with verified content. Ensure title, metadata and meaningful headings, caption sources and final consistency.

## Output contract
Actual formatted document and explicit completeness/limitations; no invented information.

## Execution and limits
See [Arabic academic document workflow](../../docs/ARABIC_ACADEMIC_DOCUMENTS.md), [profiles](../../templates/academic-documents/profiles.json), [outline templates](../../templates/academic-documents/outlines.json) and [local DOCX adapter](../../scripts/academic_docx.py). Automated structural inspection is not native visual validation or scientific peer review.

For a new authorized document, assemble supplied evidence-grounded section content via `scripts/create_academic_docx.py` or equivalent native editor. Do not use the synthetic example as research. Inspect all actual pages and refresh fields before final delivery; report limitations if unavailable.

## Integrated scientific production gate
Use approved outline and objective–data–method–output–validation matrix. Assess visuals proactively; inspect authorized supplied data, accept exact user map requests or delegation, and produce feasible approved elements. Every delivered visual needs matching title/caption, actual narrative and cross-reference; report blockers for omitted requested elements. Source verification, document profiles, final rendered pagination and actual delivery counts follow [expansion](../../docs/SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md).

## Research Mode (`وضع الباحث`) Co-Production, Placeholders & Self-Critique Gate
When producing a new paper, report, or chapter via `Research` (`سراج بحث` / `SIRAG Research`), enforce the full activation chain via `core/role-router/skill-control-plane.mjs`:
1. Require an approved `Plan` outline (`research-blueprint.mjs`) before drafting.
2. Honor visual ownership: for researcher-drawn maps/figures (`researcher_owned`), emit styled `visual_placeholder` boxes in `scripts/create_academic_docx.py` with real captions, planned sources, and body cross-references; for SIRAG visuals, enforce the 4 strict visual tiers (`MEASURED`, `LICENSED_PHOTO` via `scripts/licensed_media_discovery.py`, `SCHEMATIC_DIAGRAM`, `AI_CONCEPTUAL_ILLUSTRATION` explicitly labeled non-measured).
3. Run the Always-ON `Mix` production core (spelling, grammar, `ALKP`, `ACR++`, scientific hedging, numeric consistency) plus Opt-In diacritization (`D0–D5`) and translation, followed by a mandatory **Dual Self-Critique pass (`Role R` + `Role E` via `sirag_examiner_review`)** and `auditActivationCompleteness()` before declaring delivery complete.

## Academic Rigor & Genre Enforcement
Apply [academic formats and scientific rigor guide](../../knowledge/disciplinary-guides/academic-formats-and-scientific-rigor.md) and [interactive dialogue engine](../../knowledge/disciplinary-guides/interactive-research-dialogue-engine.md) for all academic genres (`source-report`, `research-paper`, `thesis-chapter`, `research-proposal`, `literature-review`, `scientific-review`). Use `Quick / Guided / Expert` consultation to confirm researcher choices, font profile (`templates/academic-documents/profiles.json` or `scripts/extract_style_profile.py`), page budget (`pageBudgetPlan`), and visuals before assembling via `scripts/rigor_to_docx.py --profile <id>`. Enforce formal Standard Arabic or Academic English without chatty openers or AI clichés, validate structure via `node scripts/sirag.mjs auditAcademicText <doc.json>`, and report `DoneProof` criteria (`VERIFIED / PARTIAL / BLOCKED / NOT_RUN`).

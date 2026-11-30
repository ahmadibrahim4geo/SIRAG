# Scientific document architecture and Arabic academic production

## قواعد ملزمة
عند طلب بحث كامل أو تقرير أو رسالة: لا يكفي إخراج نص أو عناوين. حدد نوع الوثيقة والهيكل المعتمد من المستخدم وتعليمات المؤسسة، ثم اربط كل بند بمحتواه وأدلته وحالته. أعد وثيقة كاملة بالصيغة المطلوبة، أو صرّح بالأجزاء المفقودة وأسبابها. لا تخترع نتائج أو مراجع لملء الفهرس. لا تفرض قالبًا جامعيًا واحدًا. المقدمة والأهداف والأسئلة والبيانات والمنهج والنتائج والمناقشة والخاتمة يجب أن تتسق بحسب نوع العمل.

## Workflow
1. Intake: actual file(s), approved outline, institution or journal template, language, desired length/output and scope. User template wins. Existing formatting-only request is not permission to rewrite/reorder/add substantive content.
2. Audit: inspect real headings and body, preliminary/main/back matter, missing/duplicate/out-of-order headings, empty sections, maps/figures/tables, captions and references. A heading is not proof of completed text. Compare against the supplied outline; mark each requested item COMPLETE/PARTIAL/MISSING/NOT_APPLICABLE with evidence.
3. Scientific architecture: use [adaptable templates](../templates/academic-documents/outlines.json); preserve approved chapter/mabhath hierarchy. For each section specify purpose, evidence and required output. Proposals describe expected work, not invented findings. Full creation requires actual content and file, not a sample.
4. Arabic formatting: [fallback profile](../templates/academic-documents/profiles.json) only if no user/official rules. Set paragraph bidi RTL, justified prose, distinct heading levels, Arabic complex-script and Latin fonts, sizes, spacing, margins and widow control. Keep Latin references and mixed numbers/units/DOIs/formulas unchanged; do not reverse string order. Use centered or right-aligned captions as requested; preserve table cell data and column semantics. No font redistributed.
5. Indexing: use semantic heading styles/outline levels and genuine Word TOC fields. Lists of figures/tables/maps, page-number sections, caption SEQ and REF fields require native support and actual rendered verification; preserve any existing live fields. No manually fabricated page numbers. Do not label an unrefreshed field a completed index.
6. Delivery: actual editable Word and requested PDF if rendering available; verify source hash, content, fields, figures, tables, margins, fonts, page breaks, headings, lists, all pages and references. Disclose native rendering or institutional compliance not verified. Report-only never edits; proofreading-only never reformats.

## Local implementation
`python scripts/academic_docx.py original.docx` — read-only audit.
`python scripts/academic_docx.py original.docx --config reviewed-plan.json --target formatted.docx` — explicitly approved copy.

Config: scope="format-only", formatting_approved=true, source_sha256 from audit, profile object (copy and customize fallback_ar), paragraphs list with zero-based main-body index, exact original text, role (body/heading/title/caption/reference), direction (rtl/ltr), level 1–9 for headings. Optional expected_outline list of {title,level}; rtl_table_indices zero-based direct-body tables; apply_page_layout boolean; insert_toc_before zero-based existing body paragraph (only if no existing TOC). Do not guess heading roles. Excludes protected field/revision/hyperlink/drawing/equation paragraphs from automatic changes. Report skipped paragraphs for native manual handling. Changes only main document XML, preserves all other ZIP parts; no text rewrites, no fake page numbers. TOC needs actual Word update. No new list-of-figures, numbering scheme or captions implemented by this adapter; use actual host or report pending. Page sizes/RTL formatting are structural; native Word/PDF visual QA not yet certified.

## Quality gate
Check outline coverage, title and headings, scientific coherence, paragraph styles, bidi/Latin preservation, page layout, captions, lists, tables, references, and original content. Separate technical OOXML evidence from actual rendering and scientific evidence. Do not claim a document is fully formatted until its final pages are inspected.

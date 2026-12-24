---
name: source-verification
description: "Match title, authors, year, venue, identifiers and publisher; verify websites, academic sources, DOI metadata, correction/retraction, access and source type. التحقق من المصادر والمراجع والمواقع والـDOI ومستوى الوصول. DO NOT use NOT_FOUND/NOT_INDEXED status from Crossref alone as proof that an Arabic/regional source is fabricated."
metadata:
  version: "4.7.0"
---
# source-verification

## Activation and input
Citation or DOI and expected identity. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Search publisher and Crossref/DataCite as permitted
2. match title, year, authors, journal and identifiers
3. inspect correction/retraction
4. distinguish access levels and verify actual supporting passages.

## Output contract
SourceRecord and unresolved discrepancies. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Use scripts/sirag.mjs reference or crossref with authorized network; DOI match is not peer review.

## Resources
Detailed governing requirements: [master plan §4](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Reference management implementation
Use `referenceExport` for supplied and reviewed reference records; exclude known retractions and mismatched identities. Draft RIS/BibTeX/CSL output is not source verification or citation-style rendering.
See [Reference workflows](../../docs/REFERENCE_WORKFLOWS.md).

## Expanded implementation path
Use `datacite` to normalize explicit local DOI metadata; publisher identity, rights, publication state and claim support are separate checks.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md).

## Source audit at delivery
Record identity, publisher/source type, access, correction/retraction, date accessed, locator, exact supported claims, period/units/scope, conflicts and support status separately. Summarize actual unique sources and claim counts by verified/partial/unverified definitions with unresolved reasons; no DOI-only verification. See [expansion](../../docs/SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md).

## Optional Local Hybrid OCR for Scanned Sources
When an authorized local PDF lacks a native digital text layer, route opt-in offline OCR through `adapters/ocr/ocr_router.py` (never upload private manuscripts to web demos such as `arabi.tools/ocr` and never download model weights silently):
- **Printed Arabic & Turath (CPU):** prefer **Waraqa** (`v1` ONNX via Python or `waraqa-rs`) to preserve diacritics (*tashkeel*), `ي/ى`, `ة/ه`, Quranic glyphs, and footnote/body separation; keep converted heritage drafts strictly tagged Tier **`S3`** (`verified_sample: false`) until human spot-checking.
- **Complex Tables, LaTeX Formulas & Multilingual Scans (Local GPU):** prefer **PaddleOCR-VL-1.8** (`0.9B` VLM + `PP-DocLayoutV4` in isolated `venv312`) when locally cached and VRAM-ready; keep extracted tables/formulas tagged `layout_review: "NOT_RUN"`.
- **Fallback & Unreadable Pages:** fall back to local **Tesseract** for Latin/multilingual pages, and retain `#DDEBFF` light-blue manual-verification annotation (`scripts/blue_citation_annotator.py`) for manuscripts, watermarks, or low-confidence pages. All OCR output remains draft (`OCR_DRAFT_REVIEW_REQUIRED`) until visually verified against the source.

## Targeted web fallback and BibTeX guard
- **Scoped fallback only:** when authorized network access is enabled, run web-search fallback **only** on references that remain `MAJOR_INCONSISTENCY` or `SKIPPED`/non-DOI (books, datasets, software, blogs, unindexed regional works) after primary API lookups. Never assume absence from Crossref alone proves fabrication for Arabic or regional sources.
- **Verbatim fetched metadata:** copy title, authors, year, venue, pages, and identifiers verbatim from the fetched landing page or first page of the PDF—never from search snippets or model memory. Accept a candidate only after matching title keywords and first-author surname (or issuing organization), and record a URL only after actual fetch verification.
- **Strict BibTeX guard:** emit `retrieved_bibtex` ready to paste **only** when non-empty and fetched from a verified source. For `MISMATCH`, `NOT_FOUND`, `HALLUCINATED`, or unretrieved records where `retrieved_bibtex` is empty, explicitly state that no verified BibTeX entry was retrieved and never fabricate one.
- **Per-field discrepancy reporting:** pair `final_verdict` with explicit `field_comparisons` (highlighting mismatched fields where `match === false`) separately from full-text claim support.

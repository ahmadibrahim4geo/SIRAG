# Scoped document review

`python scripts/docx_review.py manuscript.docx` inventories eligible single-text runs in the main document part, report only. With optional lxml installed, a researcher-approved JSON edit array (index, original, replacement, category) and a new target path can apply whole-run clean/red/red-underline replacements. It refuses same-file overwrite, fields, mixed runs, tracked revisions, macros and signed packages, changes only word/document.xml and checks package part bytes. Red/underline affects the entire eligible run; it is not true Track Changes. A run is a structural locator, not a page number. Report-only results can contain private text and must stay local. Native Word/RTL rendering, actual comments, Word accept/reject verification, headers, footnotes editing, PDF conversion, and full document preservation acceptance remain NOT_RUN/BLOCKED. Synthetic OOXML unit test provided, not yet run in repository Python runtime. No automatic dependency install.

## Local native extension

`research_io.py` extracts limited read-only PDF/DOCX/XLSX/text content. `word_revisions.py` generates true OOXML `w:ins`/`w:del` markup for explicitly approved, eligible single-run replacements. Tested with a generated Arabic DOCX and table, structural verification, preserved formatting and unchanged original hash. Native Word UI and more complex documents remain untested. See [Native extensions](NATIVE_EXTENSIONS.md).

## Five tested review modes

See [REVIEW_MODES.md](REVIEW_MODES.md) for the new local `review_modes.py` adapter. It creates classic OOXML comments, highlighting, red replacement, red underlining or clean replacement while preserving untouched package parts. Actual generated DOCX fixtures reopened successfully. Native Word UI and complex markup remain untested.

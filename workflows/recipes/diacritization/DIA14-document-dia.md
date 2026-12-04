# DIA14: Format-Safe Document Diacritization

- **Operation / Mode:** `doc_adapter`
- **Core Behavior:** Process DOCX/TXT/MD/HTML/CSV/XLSX copies preserving XML runs, links, math, and formulas.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Refuses to overwrite original files; scanned PDFs emit OCR warning.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

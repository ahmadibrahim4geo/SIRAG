# DIA12: Written Connected & Pause Delivery Guide

- **Operation / Mode:** `PRONUNCIATION_GUIDE`
- **Core Behavior:** Generate parallel presentation/viva reading notes with pause forms.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Scientific document body text remains strictly unchanged.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

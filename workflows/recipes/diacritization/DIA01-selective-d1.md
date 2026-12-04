# DIA1: Smart Selective Diacritization (D1)

- **Operation / Mode:** `ADD / D1`
- **Core Behavior:** Vocalize only minimal disambiguating marks on context-resolved homographs.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Abstains and emits AMBIGUOUS_READING if context is undecidable.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

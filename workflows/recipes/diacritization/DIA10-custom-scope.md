# DIA10: Scoped Paragraph/Sentence Diacritization

- **Operation / Mode:** `CUSTOM_SCOPE`
- **Core Behavior:** Restrict changes strictly to user-approved sentence_indices or token_spans.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Zero modifications outside declared offsets.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

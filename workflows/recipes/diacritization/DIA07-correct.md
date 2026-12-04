# DIA7: Targeted Diacritic Correction

- **Operation / Mode:** `CORRECT`
- **Core Behavior:** Replace verified conflicting/wrong marks while keeping base spelling untouched.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Spelling errors are logged separately as SOURCE_ERROR, never silently edited.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

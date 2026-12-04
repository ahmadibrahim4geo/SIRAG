# DIA15: Translation S1b & S6b Integration

- **Operation / Mode:** `TR + DIA`
- **Core Behavior:** Run S1b source disambiguation pre-translation and S6b Arabic DIA post-proofreading.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Triggers S7 numeric/protected re-verification after Arabic vocalization.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

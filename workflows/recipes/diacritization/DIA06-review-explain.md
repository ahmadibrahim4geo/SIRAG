# DIA6: Diacritization Review & Linguistic Explanation

- **Operation / Mode:** `REVIEW + EXPLAIN`
- **Core Behavior:** Inspect all 11 §14.2 issue types without flagging VALID_VARIANT as an error.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Read-only unless user approves FOLLOW-UP CORRECT.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

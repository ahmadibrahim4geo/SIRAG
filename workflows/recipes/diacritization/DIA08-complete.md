# DIA8: Non-Destructive Completion

- **Operation / Mode:** `COMPLETE`
- **Core Behavior:** Add missing marks where needed while preserving 100% of existing marks.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Fails invariant check if any pre-vocalized token is overwritten.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

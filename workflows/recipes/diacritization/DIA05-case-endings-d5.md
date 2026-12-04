# DIA5: Case-Ending Vocalization (D5)

- **Operation / Mode:** `ADD / D5`
- **Core Behavior:** Place syntactic final case/mood endings while preserving all internal marks.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Leaves weak/sub-letteral endings clean rather than inventing spurious vowels.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

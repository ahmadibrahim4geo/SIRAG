# DIA17: Read-Only Ambiguity Diagnosis

- **Operation / Mode:** `COMPARE / REVIEW`
- **Core Behavior:** Detect passive/active/noun homographs before drafting, translating, or lecturing.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Never guesses silently when contextual cues conflict or tie.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

# DIA16: Local Preference Profile Governance

- **Operation / Mode:** `Brief Policy`
- **Core Behavior:** Apply local opt-in user preferences (first-mention vs dense, tanwin style).
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** No remote profile sync or external corpus upload.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

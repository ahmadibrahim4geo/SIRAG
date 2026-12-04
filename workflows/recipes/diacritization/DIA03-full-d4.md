# DIA3: Full Connected Vocalization (D4)

- **Operation / Mode:** `ADD / D4`
- **Core Behavior:** Apply morphological + syntactic case endings for connected formal Arabic.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Sets partial_completion=true if any ambiguous or unverified token remains.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

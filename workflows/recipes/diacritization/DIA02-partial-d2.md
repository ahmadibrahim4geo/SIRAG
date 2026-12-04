# DIA2: Extended Partial Diacritization (D2)

- **Operation / Mode:** `ADD / D2`
- **Core Behavior:** Add D1 disambiguation plus verified scientific terms and verified toponyms.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Abstains on unverified proper names with NAME_UNVERIFIED.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

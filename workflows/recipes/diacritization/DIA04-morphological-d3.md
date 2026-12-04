# DIA4: Morphological Internal Vocalization (D3)

- **Operation / Mode:** `ADD / D3`
- **Core Behavior:** Vocalize stems and prefixes while omitting variable i'rab endings and keeping مبني endings.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Never truncates base letters or removes structural endings blindly.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

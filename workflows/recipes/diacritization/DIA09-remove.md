# DIA9: Explicit Diacritic Removal

- **Operation / Mode:** `REMOVE (D0)`
- **Core Behavior:** Strip U+064B..U+0652 according to policy (all, keep_shadda, keep_tanwin, custom).
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Preserves hamzaabove/below, madda, superscript alif, and protected spans.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

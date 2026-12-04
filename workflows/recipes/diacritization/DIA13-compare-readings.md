# DIA13: Candidate Readings Comparison

- **Operation / Mode:** `COMPARE`
- **Core Behavior:** List competing grammatical/lexical readings and context triggers side-by-side.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Zero edits to text; leaves decision to author/translator.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

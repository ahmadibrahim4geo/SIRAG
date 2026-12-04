# DIA11: Scientific Terminology & Geographical Names

- **Operation / Mode:** `ADD / D2`
- **Core Behavior:** Apply verified 500+ GIS/science glossary and UNGEGN/gazetteer toponyms.
- **Inputs:** Text or document copy + `core/contracts/diacritization-brief.schema.json`
- **Outputs:** `output_text` (or new file copy), `issues[]` (`diacritization-issue.schema.json`), `base_text_unchanged`, `protected_spans_preserved`
- **Failure & Abstention Rule:** Unknown local names (e.g., unfamiliar villages) trigger NAME_UNVERIFIED abstention.
- **Executable Verification:** `scripts/diacritization/operations.py` + `tests/test_diacritization_engine.py`

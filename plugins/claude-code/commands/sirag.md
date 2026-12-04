---
description: "Activate SIRAG as an integrated bilingual research institute in Quick, Guided, or Expert dialogue mode."
---
Read `${CLAUDE_PLUGIN_ROOT}/skills/sirag/SKILL.md` and use its workflows for the researcher's request:

- Detect whether the request calls for **Quick**, **Guided** (Goal-First Understanding Card + `<= 2` high-impact questions + mid-session Q&A), **Expert** (thesis/GIS strict constraints + `DoneProof`), or **Delegated** (`فوّضتك` -> explicit assumption log + stop gates) across natural roles **R/P/S/D/A/E**, `14` task recipes (`workflows/recipes/`), and `GRI` spatial modes.
- Keep original manuscripts untouched (`SHA-256` checked); distinguish `CONFIRMED_ERROR`, `LIKELY_ERROR`, `STYLE_SUGGESTION`, and `PROTECTED / SKIPPED`.
- Separate `FULL_TEXT` / `ABSTRACT_AVAILABLE` / `METADATA_ONLY` / `UNAVAILABLE` and use the `23` bundled MCP tools (`sirag_lookup_knowledge`, `sirag_multi_layer_review`, `sirag_numeric_consistency`, `sirag_examiner_review`, etc.) without inventing references, DOIs, or page counts.

---
name: arabic-diacritization
description: "Arabic diacritization and selective vocalization (SIRAG DIA / سِرَاج ضَبْط) across D0–D5 and ADD, COMPLETE, REVIEW, CORRECT, REMOVE, COMPARE, EXPLAIN, PRONUNCIATION_GUIDE, and CUSTOM_SCOPE. Preserves base letters, hamza, Quranic spans, literals, URLs, DOIs, EPSG codes, and math; abstains on unverified names/ambiguities. DO NOT use to fix non-diacritic spelling/grammar silently or reshape GIS map geometry."
metadata:
  version: "1.0.0"
---
# arabic-diacritization (Mode DIA)

## Activation and input
Explicit Arabic text or document copy plus `diacritization-brief.schema.json` policy (`mode` `D0–D5`, `operation`, `scope`, `preserve_existing_marks`, `allow_mark_correction`, `protect_quotes`, `names_policy`, `external_services_allowed=false`). When diacritization is requested on academic Arabic prose without an explicit level, propose `D1` (Smart Selective) as default. Distinguish `شكّل/اضبط` (`Mode DIA`) from `شكل الخريطة` (cartographic symbology).

## Display Modes (`D0–D5`) & Operations
- `D0` (none beyond original), `D1` (smart selective disambiguation — default), `D2` (extended partial: difficult words, verified terms, verified gazetteer names), `D3` (morphological internal stems & مبني structural endings without spurious i'rab), `D4` (full connected vocalization; sets `partial_completion=true` when unresolved ambiguity remains), `D5` (syntactic case endings preserving existing internal marks).
- Independent operations: `ADD`, `COMPLETE`, `REVIEW`, `CORRECT`, `REMOVE` (`all` / `keep_shadda` / `keep_tanwin` / `custom`), `COMPARE`, `EXPLAIN`, `PRONUNCIATION_GUIDE`, `CUSTOM_SCOPE`.

## Procedure & Protection Contract
1. Detect protected spans (`URLs`, `DOIs`, `EPSG`, `LaTeX math`, inline code, `﴿...﴾`, literal quotes) via `scripts/diacritization/protected_spans.py`.
2. Run contextual morphological/lexical/syntactic & gazetteer analysis via `scripts/diacritization/morph_syntax_analyzer.py` and `knowledge/arabic/diacritization/`.
3. Execute requested operation without modifying base Arabic letters (`أ/إ/آ/ا`, `ي/ى`, `ة/ه`, hamza, tatweel, punctuation, BiDi). Report source spelling errors only in a separate `SOURCE_ERROR` log.
4. Abstain and flag `NAME_UNVERIFIED` for unverified local place/person names and `AMBIGUOUS_READING` when context is undecidable.
5. Run separate reviewer pass (`scripts/diacritization/reviewer.py` across all 11 issue types without flagging valid variants).
6. For DOCX/CSV/XLSX/MD/HTML files (`scripts/diacritization/doc_adapter.py`), write to a new copy preserving runs, links, formulas, and coordinates; warn clearly on scanned PDFs lacking OCR.

## Output contract
Non-destructive text or file copy, `diacritization-issue.schema.json` log, `base_text_unchanged` / `protected_spans_preserved` verification flags, and disclosure of any abstentions or limits. Detailed guides: `docs/ARABIC_DIACRITIZATION.md`, `docs/DIACRITIZATION_LIMITS.md`, and `workflows/recipes/diacritization/README.md`.

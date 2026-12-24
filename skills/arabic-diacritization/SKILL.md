---
name: arabic-diacritization
description: "Arabic diacritization and selective vocalization (SIRAG DIA / سِرَاج ضَبْط) across D0–D5 and ADD, COMPLETE, REVIEW, CORRECT, REMOVE, COMPARE, EXPLAIN, PRONUNCIATION_GUIDE, and CUSTOM_SCOPE. Preserves base letters, hamza, Quranic spans, literals, URLs, DOIs, EPSG codes, and math; abstains on unverified names/ambiguities. DO NOT use to fix non-diacritic spelling/grammar silently or reshape GIS map geometry."
metadata:
  version: "4.7.0"
---
# arabic-diacritization (Mode DIA)

## Activation and input
Explicit Arabic text or document copy plus `diacritization-brief.schema.json` policy (`mode` `D0–D5`, `operation`, `scope`, `preserve_existing_marks`, `allow_mark_correction`, `protect_quotes`, `names_policy`, `external_services_allowed=false`). When diacritization is requested on academic Arabic prose without an explicit level, propose `D1` (Smart Selective) as default. Distinguish `شكّل/اضبط` (`Mode DIA`) from `شكل الخريطة` (cartographic symbology).

## Display Modes (`D0–D5` & Researcher Presets) & Operations
- Researcher presets mapped safely over `D0–D5` (preserving backwards compatibility): `D0`/`NONE` (no added marks), `D1`/`CRITICAL` (critical homographs, passives like `ذُكِرَ/قِيسَ`, and semantic shaddas only), `D2`/`MEDIUM` (balanced readable partial vocalization without crowding ordinary case endings), `D3` (morphological stems & fixed words), `D4`/`EVERY_WORD` (full internal + case vocalization across every word using local rules, optional ONNX `hybrid_neural_guarded`, or guarded agent `proposed_text`), `D5`/`CASE_ENDINGS` (grammatical endings), and `SHADDA_ONLY` (gemination `ّ` marks only).
- Always offer these presets cleanly before vocalizing when the researcher did not pick one, and enforce `explain_diacritic_diff` + `#0B4D2C` visual marking when reviewing DOCX/HTML copies.
- Independent operations: `ADD`, `COMPLETE`, `REVIEW`, `CORRECT`, `REMOVE` (`all` / `keep_shadda` / `keep_tanwin` / `custom`), `COMPARE`, `EXPLAIN`, `PRONUNCIATION_GUIDE`, `CUSTOM_SCOPE`.

## Three Register Profiles (`register_profile` / `variety`)
Pick the explicit register profile to focus LLM vocalization choices without cross-register contamination:
- **`msa_academic` (default for papers/theses):** Modern Standard Academic Arabic. Prioritize ambiguity elimination, consistent technical term vocalization across the whole document, strict abstention on unverified proper names (`NAME_UNVERIFIED`), and full protection of numbers, units, equations, `DOI`, `URL`, and `EPSG` codes.
- **`classical_heritage` (`variety: classical_quoted`):** Classical, legal, historical, and religious prose. Prioritize exact morphological templates and connected syntactic `i'rab` (using optional local-cache abstract QAC morphology counts when available without copying restricted corpora), strict verbatim protection of Quranic verses `﴿...﴾` and hadith/heritage citations, and zero modernization of valid classical forms.
- **`balanced_mixed` (`variety: mixed`):** Historical geography, humanities, and heritage-plus-scientific prose. Keep classical syntactic precision inside quoted/historical spans and crisp academic consistency across modern terminology.

## Full Quranic Protection & Mandatory Auto-Vocalization (All `6,236` Verses)
- **Mandatory across EVERY mode (`D0–D5`, `ADD`, `COMPLETE`, `CORRECT`, `CUSTOM_SCOPE`, DOCX/MD/HTML/CSV/XLSX) and EVERY register profile:** Whenever an unambiguous full Quranic verse is detected in any text (bracketed `﴿...﴾`, cued by `قال تعالى`/`قوله تعالى`/`الآية`/`سورة ...:`, OR unbracketed `>= 3` words via `find_unmarked_quran_spans`), **automatically replace it with the exact verbatim vocalized `Tanzil Simple` text wrapped in a single pair of Quranic brackets `﴿...﴾`**, then lock it against any further modification (`canonicalize_quran_quotations`).
- Never double-wrap existing `﴿...﴾`, never guess ambiguous differing verses or bare-letter mismatches (lock and flag them instead), and never strip harakat from any Quranic verse during `REMOVE`.
- Verbatim Quranic bytes remain **strictly outside** this `MIT` repository and its packaged ZIP archives (per `DATA_LICENSES.md`, `CC BY 3.0` verbatim-only terms); if the external cache is absent, keep explicit/cued spans protected and report `TANZIL_CACHE_UNAVAILABLE` rather than guessing.

## Two-Pass Agent Steering Protocol (Any LLM: Gemini, DeepSeek, Grok, OpenAI, Claude)
Before emitting diacritized Arabic, always execute two mental/explicit passes:
1. **Pass 1 — Parse & Lock:** Identify clause boundaries and syntactic governors (verb/subject/object/na'ib fa'il, `مبتدأ/خبر`, `كان/إنَّ` vs negative `إنْ`, prepositions, `إضافة`, `نعت`, `بدل`, `تمييز`, active vs passive voice, subjunctive/jussive mood). Lock Quranic spans `﴿...﴾`, verbatim quotes `«...»`, URLs/DOIs/codes/math/numbers, and unverified proper names untouched.
2. **Pass 2 — Mark-Only Placement & Self-Audit:** Add marks solely inside `U+064B..U+0652` without altering a single base letter (`أ/إ/آ/ا`, `ي/ى`, `ة/ه`, hamza, madda, dagger alif, tatweel). Verify:
   - Shadda (`ّ`) precedes its single vowel (`َ/ُ/ِ/ً/ٌ/ٍ`); never double shadda or orphan marks.
   - Never combine definite article `الـ` with tanwin (distinguish Form VIII indefinite masdars like `الْتِزَامًا`/`الْتِقَاءً`, where `ل` carries `ْ` before a non-doubled sun letter).
   - Distinguish passive vs active (`ذُكِرَ/ذَكَرَ`, `يُعَدُّ/يَعُدُّ/يَعِدُ`), Form II/IV/V/VI masdars (`تَفْعِيل`/`إِفْعَال`/`تَفَعُّل`/`تَفَاعُل`), active vs passive participles (`مُقَدِّم`/`مُقَدَّم`, `مُعَدِّل`/`مُعَدَّل`).
   - Respect diptotes (`مَنَاطِقَ`/`ظَوَاهِرَ` with `َ` when indefinite/unattached, `ِ` when definite/annexed), dual/sound-masculine oblique forms, number-noun agreement (`11–99` singular accusative vs `3–10`/`100`/`1000` genitive), and estimated endings on `مقصور`/`منقوص` words.
   - Keep repeated technical terms identically vocalized across paragraphs; honor the requested density (`D0–D5`).
   - Do not embed raw GPL/NC third-party corpora (`Tashkeela`, `QAC`, `SadeedDiac-25`, `OpenITI`, GPL `AWN`) inside MIT skill bundles; keep them strictly in external local caches for rule extraction or benchmarking.

## Unvocalized Research Drafts (`البحث غير المضبوط`) & Procedure
1. Detect protected spans (`URLs`, `DOIs`, `EPSG`, `LaTeX math`, inline code, `﴿...﴾`, literal quotes) via `scripts/diacritization/protected_spans.py`.
2. Run contextual morphological/lexical/syntactic & gazetteer analysis via `scripts/diacritization/morph_syntax_analyzer.py` and `knowledge/arabic/diacritization/`.
3. Execute requested operation without modifying base Arabic letters (`أ/إ/آ/ا`, `ي/ى`, `ة/ه`, hamza, tatweel, punctuation, BiDi). Report source spelling errors only in a separate `SOURCE_ERROR` log. When an unvocalized draft requests full vocalization (`EVERY_WORD`/`D4`) beyond local ONNX/morphological rules, supply guarded `proposed_text` (or `--proposed-json` per paragraph for DOCX) so base letters remain verified verbatim while all non-abstained tokens receive full diacritics.
4. Abstain and flag `NAME_UNVERIFIED` for unverified local place/person names and `AMBIGUOUS_READING` when context is undecidable.
5. Run separate reviewer pass (`scripts/diacritization/reviewer.py` across all 11 issue types without flagging valid variants).
6. For DOCX/CSV/XLSX/MD/HTML files (`scripts/diacritization/doc_adapter.py`), write to a new copy using full-paragraph context while preserving runs, links, formulas, and coordinates; with `--highlight` color only changed words `#0B4D2C`, and use optional `--comments` / `--legend` for letter-level mark breakdowns (`explain_diacritic_diff`). For scanned Arabic PDFs, prefer optional offline **Waraqa** (`adapters/ocr/waraqa_adapter.py`) to preserve printed diacritics instead of re-diacritizing noisy Tesseract output; keep converted OCR heritage drafts tagged Tier `S3` (`adapters/ocr/waraqa_to_source_jsonl.py`) until human sample verification before using them as vocalization authority.

## Output contract
Non-destructive text or file copy, `diacritization-issue.schema.json` log, `base_text_unchanged` / `protected_spans_preserved` verification flags, and disclosure of any abstentions or limits. Detailed guides: `docs/ARABIC_DIACRITIZATION.md`, `docs/DIACRITIZATION_LIMITS.md`, and `workflows/recipes/diacritization/README.md`.

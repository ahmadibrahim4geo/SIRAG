# SIRAG Arabic Diacritization Limits

1. **Human Gold Diacritization (`BLOCKED`):** Zero independent human-reviewed Gold Arabic diacritization cases (`20,000` B4 target across 12 geographic/academic strata) exist in this repository. Current rule + context coverage is verified exclusively against diagnostic contrastive suites, synthetic invariants, and property tests.
2. **Closed-Lexicon Morphological Scope:** Outside the 19 core ambiguity seeds (`seeds_and_pairs.json`), verified geographical gazetteer, and `561` starter terms (`terms_500.json`), rule-based `D3/D4/D5` heuristics apply conservative grammatical patterns and abstain on unverified proper names (`NAME_UNVERIFIED`) rather than hallucinating vocalization.
3. **Colloquial Arabic, Poetry, Heritage MSS:** Out of scope for Standard Academic Arabic (`msa_academic`) metrics; flagged separately and protected when quoted literally.
4. **Spelling vs Diacritic Boundary:** DIA NEVER alters source spelling (`أ/إ/آ/ا`, `ى/ي`, `ة/ه`); suspected orthography/OCR errors are logged separately as `SOURCE_ERROR`.
5. **Optional External Models:** `mishkal` (GPL-3.0), `pyarabic` (GPL-3.0), `camel_tools`, `catt`, and `Tashkeel-v4` (research-only NC) are NOT bundled as mandatory dependencies (`knowledge/arabic/diacritization/sources/resource_evaluations.json`).
6. **Scanned PDF OCR:** Tesseract OCR is not installed on the verification host (`NOT_RUN`); image-only PDFs receive explicit warnings rather than silent OCR vocalization.

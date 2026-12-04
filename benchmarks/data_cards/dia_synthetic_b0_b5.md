# Data Card: SIRAG Synthetic DIA Benchmark (`B0–B5`)

- **Task:** Arabic Diacritization (`dia`)
- **Tier:** `synthetic` (deterministic combinatorial & mutation testing; **NOT human Gold**)
- **Generator:** `scripts/benchmark/generators.py` (`v1.0.0`, fixed deterministic RNG seed `20261204`)
- **Families (10, weighted per Addendum §8.6):**
  1. `preserve_base_and_protected` (20%) — base-letter, punctuation, spacing, and protected-span invariants (`strip_allowed(original) == strip_allowed(output)`)
  2. `diacritic_mutations` (16%) — planted deletions, swaps, over-marking, shadda/tanween corruption detection
  3. `morphology_templates` (12%) — verb forms I–X active/passive, masdars, participles, broken plurals
  4. `case_endings` (10%) — nominative/accusative/genitive/jussive, indeclinables, dual/plural markers
  5. `context_contrastive_pairs` (10%) — paired minimal contexts where meaning flips reading (`عِلْم/عَلَم/عَلِمَ`, `يُعَدّ/يَعُدّ`, `حُسِبَ/حَسَبَ`, `بُعْد/بَعْد`, etc.)
  6. `mode_selection_and_removal` (10%) — D0–D5 policy fidelity, COMPLETE existing-mark preservation, REMOVE options
  7. `unicode_order_and_bidi` (8%) — grapheme clusters, shadda+vowel order, NFC analysis vs source preservation, RTL/LTR mixed BiDi
  8. `names_terms_gis_numbers` (6%) — verified geography terms, EPSG/CRS protection, unknown name abstention (`NAME_UNVERIFIED`)
  9. `long_context_chunking_resume` (5%) — batch boundary integrity, grapheme non-splitting, resumable checkpoint continuity
  10. `adversarial_injection_malformed` (3%) — prompt injection inside source text, malformed Unicode/combining marks, fail-safe abstention
- **Permitted Use & Redistribution:** Original MIT-licensed test cases generated deterministically from SIRAG rules. Cannot be cited as human linguistic accuracy (`DER/WER Gold`).

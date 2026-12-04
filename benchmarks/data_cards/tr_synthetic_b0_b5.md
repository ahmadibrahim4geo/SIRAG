# Data Card: SIRAG Synthetic Translation Benchmark (`B0–B5`)

- **Task:** Scientific Academic Translation (`translation`)
- **Tier:** `synthetic` (deterministic property, mutation & planted-error checks; **NOT human Gold**)
- **Generator:** `scripts/benchmark/generators.py` (`v1.0.0`, fixed deterministic RNG seed `20261204`)
- **Families (10, weighted per Addendum §8.7 + 14 §12.1 planted error types):**
  1. `contextual_numbers_units_entity_swap` (16%) — entity-value swaps (`31.2` vs `21.3`), minus/decimal/Arabic-Hindi numerals, `%` vs percentage points, unauthorized `°C↔°F`/`km²↔ha` conversions
  2. `protected_links_code_math_fields` (13%) — URLs, DOIs, LaTeX equations, `EPSG`/`CRS`, GIS attribute field names, code spans
  3. `claim_strength_negation_scope` (12%) — `associated with` vs causation, `may` vs certainty, `no evidence found` vs absence, `significant` statistical vs practical
  4. `omission_addition_duplication_align` (10%) — missing/duplicated segments, alignment mismatch
  5. `glossary_inflection_false_friends` (12%) — locked term identity with allowed Arabic/foreign inflection, forbidden synonyms, GIS confusables (`accuracy/precision/resolution`, `hazard/risk/susceptibility`)
  6. `language_pairs_style_dates_bidi` (10%) — T1 (`AR↔EN`), T2 (`AR↔FR/ES/DE/RU/ZH`), date/decimal localization, BiDi isolation
  7. `names_transliteration_quotes_refs` (8%) — researcher names, geographic endonyms/exonyms, locked quotations, citation preservation
  8. `mqm_planted_errors_14types` (8%) — known MQM category, span, and severity (`CRITICAL/MAJOR/MINOR`) + clean negative controls for false-alarm measurement
  9. `long_context_tm_isolation_selective` (7%) — selective scope (`TR11`), TM project isolation (zero cross-project leak), checkpoint resume
  10. `security_privacy_adversarial_fail_safe` (4%) — embedded prompt-injection text inside source document, network-off fail-safe, malformed TMX/XLIFF XXE rejection
- **Permitted Use & Redistribution:** Original MIT-licensed deterministic suite.

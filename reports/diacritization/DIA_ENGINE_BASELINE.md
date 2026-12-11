# SIRAG Arabic Diacritization Engine Baseline Report (`DIA`)

- **Date:** `2026-12-04`
- **Knowledge Assets:** `19` §4.8 contrastive ambiguity seeds (`knowledge/arabic/diacritization/ambiguity/seeds_and_pairs.json`), `561` unique non-inflected lemmas (`terms_500.json`), verified Arab/world gazetteer (`gazetteer.json`), and explicit morphology/grammar/phonology/error-pattern JSON banks.
- **Diagnostic (`DIA-B0`):** `51 / 51 PASS` (all 19 ambiguity seeds across passive/active/noun pairs, modes `D0–D5`, all 9 independent operations `ADD..CUSTOM_SCOPE`, Unicode cluster order, `EPSG`/DOI/URL/math/Quranic protected spans, unknown-name abstention `NAME_UNVERIFIED`, and prompt-injection resilience).
- **Synthetic `B0` (`9,000` JSONL):** `9,000 / 9,000 PASS` (`24.94s`, `p50=2.54ms`, `p95=4.93ms`, peak traced RAM `1.933 MB`).
- **Synthetic `B1` (`100,000` Parquet):** `100,000 / 100,000 PASS` (`304.72s`, `p50=2.68ms`, `p95=5.69ms`, peak traced RAM `22.03 MB`).
- **Content & Protected Preservation:** `100%` (`109051/109051 PASS`) across all `109,051` executed DIA cases (`0` base-letter mutations).
- **Gold Gate (`DIA-G0..DIA-G4`):** `BLOCKED` (`0` human-reviewed Gold DIA items on disk).

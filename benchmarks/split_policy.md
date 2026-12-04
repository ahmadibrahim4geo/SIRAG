# SIRAG Benchmark Split & Anti-Contamination Policy

1. **Pre-Generation Family Split:** Split assignment (`train`, `dev`, `regression`, `holdout`) MUST be determined at the `source_id` / `case_family_id` / document / contrastive-pair / reverse-translation-pair level **before** deriving mutations or generating synthetic variants.
2. **Zero Cross-Split Family Leakage:**
   - Contrastive minimal pairs (e.g., `حُسِبَ المتوسط` vs `حَسَبَ الباحث`) ALWAYS share the same `case_family_id` and land in the exact same `split`.
   - Reverse-direction translation pairs (`ar->en` and `en->ar` from the same source document) NEVER cross from `train/dev` into `holdout`.
3. **Deduplication & Hashing:**
   - Every case carries `content_hash` (SHA-256 of canonical UTF-8 payload).
   - Near-duplicate screening compares normalized base text + character 5-gram Jaccard/SimHash signatures across splits.
4. **Gold Isolation (`gold_release`):**
   - Rule engineering, prompt tuning, and heuristic calibration happen ONLY on `train`, `dev`, and `regression`.
   - Any failure discovered and fixed from a held-out sample is promoted into `regression`, and a fresh `holdout` version is frozen (`dataset_version` bumped) before generalization claims.
   - A sample CANNOT simultaneously appear in `gold` and `silver` within the same release manifest (`§8.5`).
5. **Pretraining Contamination Disclosure:** Public corpora (e.g., FLORES-200, Tashkeela, WikiNews) carry known pretraining exposure risk for LLMs and are reported in a separate external baseline block, never conflated with private unexposed Gold holdouts.

# SIRAG Benchmarks & Quality Gates (`B0–B5`)

> **Truthfulness Policy:** SIRAG separates **Target** counts (`B4 = 2,240,000`, `B5 = 10,240,000+`), **Generated** shard artifacts (gitignored `dist/benchmarks/`), **Executed** automated runs, and **Human-Reviewed Gold** (`0` verified records -> **`BLOCKED`**).

## Target vs. Generated vs. Executed vs. Gold Summary (`2026-12-04`)

| Benchmark Stage & Suite | Scope / Tier | Target Count | Generated & Executed Count | Passed / Failed | Peak RAM / Latency (`p50` / `p95`) | Gold / Gate Status |
|---|---|---:|---:|---|---:|---|
| **`B0` Diagnostic (`smoke`)** | `51` DIA + `28` TR contrastive & 14 planted errors | `79` diagnostic | **`79`** (`benchmarks/fixtures/`) | **`79 / 0`** (`PASS`) | `10.952 MB` / `1.78 / 3.19 ms` | Unreviewed Diagnostic (`NOT GOLD`) |
| **`B0` Synthetic DIA** | `10` DIA invariant/contrast families (JSONL) | `9,000` | **`9,000`** (`dist/benchmarks/b0/dia`) | **`9,000 / 0`** (`PASS`) | `1.933 MB` / `2.54 / 4.93 ms` | Synthetic Invariants (`NOT GOLD`) |
| **`B0` Synthetic TR** | `10` TR numeric/claim/TM/security families (JSONL) | `9,000` | **`9,000`** (`dist/benchmarks/b0/translation`) | **`9,000 / 0`** (`PASS`) | `1.921 MB` / `0.47 / 0.86 ms` | Synthetic Invariants (`NOT GOLD`) |
| **`B1` Synthetic DIA** | `10` DIA families (4 streamed Parquet shards) | `100,000` | **`100,000`** (`dist/benchmarks/b1/dia`) | **`100,000 / 0`** (`PASS`) | `22.03 MB` / `2.68 / 5.69 ms` | Synthetic Invariants (`NOT GOLD`) |
| **`B1` Synthetic TR** | `10` TR families (4 streamed Parquet shards) | `100,000` | **`100,000`** (`dist/benchmarks/b1/translation`) | **`100,000 / 0`** (`PASS`) | `22.617 MB` / `0.49 / 0.93 ms` | Synthetic Invariants (`NOT GOLD`) |
| **`B4` Large-Scale Target** | Combined target (`1M+1M` Syn, `100k+100k` Sil, `20k+20k` Gold) | `2,240,000` | `0` (`architecture ready`, deferred by compute & reviewers) | `NOT_RUN` (`B4`) | — | **`BLOCKED`** (requires reviewers & CI runner budget) |
| **`B5` Extended Stress Target** | Extended synthetic scale (`5M+5M`+ target) | `10,240,000+` | `0` (optional streaming generator ready) | `NOT_RUN` (`B5`) | — | **`BLOCKED`** / Optional |
| **`gold_release` / `human_eval`** | Independent human-adjudicated `Gold` (`20k+20k` B4) | `40,000` Gold | `0` executed | `0 / 0` | — | **`BLOCKED`** (0 verified human Gold records) |

**Total Automated Execution Observed Locally:** **`218,079`** unique diagnostic & synthetic cases (`79 + 9,000 + 9,000 + 100,000 + 100,000`) executed offline with **`0` failures** across `reports/benchmarks/{b0_diagnostic_latest,b0_synthetic_dia,b0_synthetic_tr,b1_synthetic_dia,b1_synthetic_tr}.{json,md}`.

## Split Contamination & Anti-Inflation Rules
- `assign_family_split(case_family_id)` (`scripts/benchmark/manifest.py`) hashes family IDs *before* generation/mutation so active/passive contrastive pairs stay in identical splits (`train`/`dev`/`regression`/`holdout`) with zero cross-split leakage.
- `verify_manifest_integrity` rejects duplicate IDs, Gold/Silver hash overlap, or `gold` records lacking `reviewer_ids` and adjudicated `review_status`.
- Re-running one test across multiple modes increments `test_executions`, never `unique_case_count`.

## CLI Commands (`scripts/sirag_bench.py`)
```sh
python scripts/sirag_bench.py inventory --manifest benchmarks/manifests/b0_manifest.json
python scripts/sirag_bench.py generate --task dia --count 9000 --shard-size 3000 --format jsonl
python scripts/sirag_bench.py run --suite smoke --offline
python scripts/sirag_bench.py evaluate --suite gold_release --task tr
```

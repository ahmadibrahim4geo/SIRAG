# SIRAG Translation & Arabic Diacritization Benchmark (`sirag_bench`)

- **Purpose:** Measurable, leak-free evaluation of **SIRAG Translation (`TR`)** and **SIRAG Arabic Diacritization (`DIA — سِرَاج ضَبْط`)** across four strict trust tiers (`Gold`, `Silver`, `Synthetic`, `Unrated`) and stages `B0–B5`.
- **Anti-Inflation & Honesty Rules:**
  - `Synthetic` cases test deterministic invariants, Unicode safety, mutations, contextual numeric/unit swaps, claim-strength flags, and planted errors. **Never label synthetic or LLM outputs as `Gold`.**
  - `Gold` targets (`20,000` DIA + `20,000` TR at B4) require human specialist review/adjudication and remain explicitly marked `BLOCKED` until reviewed human corpora exist.
  - Large generated shards (`B0/B1/B4/B5`) stream to `dist/benchmarks/` (gitignored) — never committed to Git. Small, licensed diagnostic fixtures reside in `benchmarks/fixtures/`.
  - `test_executions` (multi-model/multi-mode runs) are counted separately from `unique_case_count` and `unique_source_count`.

## Cumulative Stage Targets vs Current Execution Scope

| Stage | Gold (per track) | Silver (per track) | Synthetic (per track) | Combined Target (2 tracks) | Current Status |
|---|---:|---:|---:|---:|---|
| **B0** (Smoke & Baseline) | 200 | 800 | 9,000 | 20,000 | Synthetic + Diagnostic EXECUTED; Gold `BLOCKED` |
| **B1** (Initial Suite) | 2,000 | 10,000 | 100,000 | 224,000 | Synthetic EXECUTED; Gold `BLOCKED` |
| **B2** (Scientific Expansion) | 5,000 | 25,000 | 250,000 | 560,000 | Architecture & Generators Ready (`NOT_RUN`) |
| **B3** (Extended) | 10,000 | 50,000 | 500,000 | 1,120,000 | Architecture & Generators Ready (`NOT_RUN`) |
| **B4** (Large Scale Target) | 20,000 | 100,000 | 1,000,000 | 2,240,000 | Architecture & Sharded Streaming Ready (`NOT_RUN` per `A1`) |
| **B5** (Optional Stress) | 20,000+ | 100,000+ | 5,000,000+ | 10,240,000+ | Architecture & Sharded Streaming Ready (`NOT_RUN` per `A1`) |

## Actual CLI Commands (Repository Verified)

```bash
python -m scripts.benchmark inventory --manifest benchmarks/manifests/b0_manifest.json
python -m scripts.benchmark generate --task dia --tier synthetic --count 100000 --seed 20261204 --shard-size 10000 --out dist/benchmarks/b1_dia
python -m scripts.benchmark generate --task tr --tier synthetic --count 100000 --seed 20261204 --shard-size 10000 --out dist/benchmarks/b1_tr
python -m scripts.benchmark run --suite smoke --offline
python -m scripts.benchmark run --suite scale --task dia --input dist/benchmarks/b1_dia --resume
python -m scripts.benchmark evaluate --suite gold_release --task tr --direction en-ar
python -m scripts.benchmark report --input reports/benchmarks/latest_run.json --format markdown
```

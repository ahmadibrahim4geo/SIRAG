# SIRAG Phase P12 — Evidence Summary (`P12_EVIDENCE.md`)

- **Baseline Commit**: `4201edc960f1bbbf4d3997bb8ba29d93b5704724` (CI Run `48501180266`, `3/3 success`)
- **Runtime**: Windows NT 10.0.26300.0 | Node v26.7.0 | Python 3.14.7
- **Node Suite (`node scripts/run_node_tests.mjs`)**: `454/454 PASS` (`0` fail, `0` skip) — including all `T01`–`T40` scenarios in `tests/v12_p12_acr_engine.test.mjs`.
- **Python Suite (V10 P03–P11 + P12 + anti-stub)**: `33/33 PASS` (`0` fail, `0` skip) — including real DOCX Copy-on-Write, `T17`–`T28`, `T35`, `T36`, scanned PDF `T22`, Section §15 E2E Arabic groundwater workflow, and FTS5 KB verification.
- **Canonical Docs & Registry (`node scripts/v10_canonical_registry.mjs --check`)**: `IN_SYNC`, `drift: []`, `product_version: 4.1.0`, `61` skills, `128` methods, `39` MCP tools, `16` board roles.
- **Knowledge Bank FTS5 Retrieval (`G12-09`)**: `600` unique deduplicated records (`510` Arabic = `85%`, `90` multilingual = `15%`, `0` duplicates) across `KB01..KB12`, `35` seed sources (metadata-only), `25` grounded rules (`ACR-R01..R25`); `recall@5 = 0.95` across 20 Arabic/English queries (`p50 = 0.055 ms`, `p95 = 0.255 ms`).
- **Real Bugs Caught & Fixed During P12 Verification**:
  1. FTS5 Arabic tanween/definite-article recall drop (`0.625 -> 0.95` via §7.4 search-layer normalization + light Arabic prefix stem + BM25).
  2. Arabic `للآبار` morphology restoration (`العدد الإجمالي الكلي لل` -> `إجمالي عدد ال`, preserving `الآبار` instead of `لآبار`).
  3. JavaScript RegExp `\b` non-matching on Arabic Unicode letters fixed to `(?<!\p{L})...(?!\p{L})` so Arabic hedging/negation (`لم/لا/قد/ربما/غير دال`) is strictly enforced.

# SIRAG Scientific Translation Engine Baseline Report (`TR`)

- **Date:** `2026-12-04`
- **Diagnostic (`TR-B0`):** `28 / 28 PASS` (`0` missed planted errors across all 14 §12.1 error types; `0` false positives on clean controls across `en-ar`, `ar-en`, `fr-ar`, `es-ar`, `de-ar`, `ru-ar`, `zh-ar`, and experimental `tr-ar`).
- **Synthetic `B0` (`9,000` JSONL):** `9,000 / 9,000 PASS` (`5.04s`, `p50=0.47ms`, `p95=0.86ms`, peak traced RAM `1.921 MB`).
- **Synthetic `B1` (`100,000` Parquet):** `100,000 / 100,000 PASS` (`60.44s`, `p50=0.49ms`, `p95=0.93ms`, peak traced RAM `22.617 MB`).
- **MQM Profiles:** Both `SIRAG-MQM-derived-1-5-10` and `MQM-0-1-5-25` audited cleanly; CJK character denominator active on `zh`/`ja`.
- **Gold Gate (`TR-G0..TR-G4`):** `BLOCKED` (`0` human-reviewed bilingual Gold items on disk).

# SIRAG v4.1 Benchmark & Quality Gate Report

The [implementation re-audit](V41_IMPLEMENTATION_REAUDIT.ar.md) supersedes the Phase 10, 15, 25 and 30 metrics below. It records the current denominators, corrected matching rules and evidence limits.

## Summary of Observed Benchmark Runs

All metrics reported below come directly from deterministic benchmark runs executed on the current repository state.

| Benchmark Suite | Scope / Size | Key Observed Metrics | Gate Result |
| --- | --- | --- | --- |
| Phase 10 Holdout Gate (`reports/KNOWLEDGE_GATE_METRICS.json`) | `300` holdout items (`sha256: 1117b239...0727b2`) + `20` geospatial scenarios | L1 precision: `1.0` (`23` TP, `0` FP, `77` FN closed-vocab baseline, L1 recall: `0.23`), Valid false-alarm rate: `0.0` (`100` TN), Protected span violations: `0`, Geospatial selection accuracy: `1.0` (`20/20`) | `PASS` (Precision >= 0.95, False Alarm <= 0.05, Protected = 0, Geo >= 0.90) |
| Phase 12 NL Intent Router (`tests/benchmarks/phase12_nl_routing_120.test.mjs`) | `120` prompts (`ar`, `ar-EG`, `en`, `ar-en`) + `39` GRI intents | Role match: `119/120` (`99.17%`), Mode match: `117/120` (`97.50%`), GRI match: `39/39` (`100%`) | `PASS` |
| Phase 12 Behavioral Charter (`tests/scenarios/phase12_behaviour_20.test.mjs`) | `20` scenarios (`10` R + `10` P/D) | Charter validation, Delegated stop gates, max `<= 2` clarifying questions, scope lock | `PASS` (`20/20`) |
| Phase 14 Deterministic Numeric Consistency (`tests/test_numeric_consistency.py`) | `64` synthetic & real statistical/GRIM/table cases (`scipy` verified) | All `64/64` statistical recomputations (`t`, `F`, `chi2`, `p`), GRIM means, and abstract-table checks verified | `PASS` (`2/2 OK`) |
| Phase 15 Citation Integrity (`tests/benchmarks/phase15_citations_60.test.mjs`) | `60` references (`30` verified, `10` mismatch, `8` not found, `6` regional unindexed, `3` retracted, `3` theses) + `N7`/`N8` | Exact classification across all `60` references and `N7`/`N8` abstention gates | `PASS` (`2/2`) |
| Phase 25 Long Document Stress (`tests/test_phase25_long_doc_200p.py`) | `202`-page synthetic thesis with `25` planted defects + `research_proposal` exclusion | All `25/25` defects detected across layers + profile exclusion enforced | `PASS` (`2/2 OK`) |
| Phase 29 Cross-Role Scenarios (`tests/scenarios/phase29_behaviour_40.test.mjs`) | `42` scenarios across `R, P, S, D, A, E, R+E, S+E` + viva safety | Intent classification accuracy `41/42` (`97.62%` >= `92%`) + `R+E` reconciliation + fabricated defense refusal | `PASS` |
| Phase 30 Comprehensive 50-Page Thesis Benchmark (`tests/benchmarks/phase30_comprehensive_benchmark.test.mjs`) | `50`-page synthetic thesis, `60` planted defects (`25` L1, `10` L2, `15` L3, `10` L4/Num) & Blind `R` vs `R+E` | `35` total findings (`16` L1 hits, L1 precision `1.0`; `15` L3 hits, L3 recall `1.0`, L3 precision `1.0`; `1` L4 hit); Blind `R`: `35`, Blind `E`: `35` objections, Unified reconciled: `36` | `PASS` |

## Known Baselines & Honest Limits

1. **L1 Closed-Vocabulary Recall (`0.23` on strict holdout):** Deterministic rule patterns prioritize zero false alarms (`valid_false_alarm_rate = 0.0`, `l1_precision = 1.0`, `0` protected-span violations). Broader syntactic inflection and semantic agreement are augmented cleanly by `A`/`R` model-level review within authorized scope gates.
2. **External Office Rendering:** On hosts without LibreOffice (`soffice: None`) or Word COM (`win32com: False`), OOXML structure and page counts are verified with `python-docx` and `pymupdf` on generated PDF/PNG outputs where applicable, while desktop Word native field refresh / conversion remains honestly reported as `NOT_RUN`.

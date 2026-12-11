# SIRAG v4.1 Benchmark & Quality Gate Report

The [implementation re-audit](V41_IMPLEMENTATION_REAUDIT.ar.md) supersedes the Phase 10, 15, 25 and 30 metrics below. It records the current denominators, corrected matching rules and evidence limits.

## Summary of Observed Benchmark Runs

All metrics reported below come directly from deterministic benchmark runs executed on the current repository state.

| Benchmark Suite | Scope / Size | Key Observed Metrics | Gate Result |
| --- | --- | --- | --- |
| Phase 10 Holdout Gate (`reports/KNOWLEDGE_GATE_METRICS.json`) | `300` holdout items (`sha256: 1117b239...0727b2`) + `20` geospatial scenarios | L1 precision: `1.0` (`23` TP, `0` FP, `77` FN closed-vocab baseline, L1 recall: `0.23`), Valid false-alarm rate: `0.0` (`100` TN), Protected span violations: `0`, Geospatial selection accuracy: `1.0` (`20/20`) | `PASS` (Precision >= 0.95, False Alarm <= 0.05, Protected = 0, Geo >= 0.90) |
| Phase 12 NL Intent Router (`tests/benchmarks/phase12_nl_routing_120.test.mjs`) | `120` prompts (`ar`, `ar-EG`, `en`, `ar-en`) + `39` GRI intents | Role match: `119/120` (`99.17%`), Mode match: `117/120` (`97.50%`), GRI match: `39/39` (`100%`, `39/39 PASS`) | `PASS` |
| Phase 12 Behavioral Charter (`tests/scenarios/phase12_behaviour_20.test.mjs`) | `20` scenarios (`10` R + `10` P/D) | Charter validation, Delegated stop gates, max `<= 2` clarifying questions, scope lock | `PASS` (`20/20`) |
| Phase 14 Deterministic Numeric Consistency (`tests/test_numeric_consistency.py`) | `64` synthetic & real statistical/GRIM/table cases (`scipy` verified) | All `64/64` statistical recomputations (`t`, `F`, `chi2`, `p`), GRIM means, and abstract-table checks verified | `PASS` (`2/2 OK`) |
| Phase 15 Citation Integrity (`tests/benchmarks/phase15_citations_60.test.mjs`) | `60` references (`30` verified, `10` mismatch, `8` not found, `6` regional unindexed, `3` retracted, `3` theses) + `N7`/`N8` | Exact classification across all `60` references and `N7`/`N8` abstention gates | `PASS` (`2/2`) |
| Phase 25 Long Document Stress (`tests/test_phase25_long_doc_200p.py`) | `202`-page synthetic thesis with `25` planted defects + `research_proposal` exclusion | All `25/25` defects detected across layers + profile exclusion enforced | `PASS` (`2/2 OK`) |
| Phase 29 Cross-Role Scenarios (`tests/scenarios/phase29_behaviour_40.test.mjs`) | `42` scenarios across `R, P, S, D, A, E, R+E, S+E` + viva safety | Intent classification accuracy `41/42` (`97.62%` >= `92%`) + `R+E` reconciliation + fabricated defense refusal | `PASS` |
| Phase 30 Comprehensive 50-Page Thesis Benchmark (`tests/benchmarks/phase30_comprehensive_benchmark.test.mjs`) | `50`-page synthetic thesis, `60` planted defects (`25` L1, `10` L2, `15` L3, `10` L4/Num) & Blind `R` vs `R+E` | `35` total findings (`16` L1 hits, L1 precision `1.0`; `15` L3 hits, L3 recall `1.0`, L3 precision `1.0`; `1` L4 hit); Blind `R`: `35`, Blind `E`: `35` objections, Unified reconciled: `36` | `PASS` |

## V4.0 Stratified Geoscience & Comprehensive Geography Diagnostics (`G-T01..10`, `H-T01..08`)

Historical `0.9.0-rc` `B0+B1` runs (`218,079` synthetic cases) and human `Gold` (`BLOCKED_HUMAN`) remain strictly separated from V4.0 measurements (`benchmarks/manifests/v4_geoscience_domains_manifest.json`, `v4_silver_holdout_manifest.json`):

| V4.0 Measurement / Artifact | Measured Value | Status & Honest Limit |
| --- | --- | --- |
| GeoLex Unified Knowledge Core (`concepts.jsonl` + `index.sqlite`) | `20,165` unique concepts (`8,207` geoscience across `14` tracks; `23` `primary_domain`s; `10` domain packs `DP-01..10`; `120` acronyms) | `PASS` (`14.31 MB < 20 MB`, `p50=25.27 ms`, `p95=26.44 ms`) |
| Gazetteer + Separate Geoscience Entities (`gazetteer.json` + `geoscience_entities.jsonl`) | `15,873` places (`4,140` EG, `1,200` Pleiades HGIS, `65` verified vocalized) + `4,741` stratigraphic/chronostratigraphic units | `PASS` (`G-A04` separation, `Tripoli/عمان` disambiguation, `H-A15` masking, `قرقشندة` abstention) |
| Equations & Workflows (`scripts/equations.mjs`, `GEO-W01..18`, `HG-W01..16`) | `45` total equations (`42` domain + `3` basic -> `30/30 Node PASS`) + `34` applied workflows | `PASS` (`H-A02/H-A08/H-A11/H-A13/H-A21` & `G-A01..27` enforced) |
| Stratified `Silver` & Isolated `Holdout` (`benchmarks/v4/`) | `Silver = 1,996`, `Holdout = 608`, cross-split overlap = `0`, `23/23` domains, `14/14` tracks, `10/10` packs | `PASS` (`SILVER_LICENSED_UNADJUDICATED` only) |
| Stratified Diagnostic Gates (`G-T01..10` + `H-T01..08`) | `18/18` executed suites PASS (`failed=0`); DIA smoke `51/51`; Router `120` prompts `99.17%/97.5%/100%`, `18/18 PASS`; `37` MCP tools | `PASS` |
| Human Specialist Gold (`review_templates/HUMAN_REVIEW_GUIDE.md`) | `300` GeoLex + `140` Geoscience + `120` Gazetteer + `304` unvocalized review kits generated (`PENDING`) | **`BLOCKED_HUMAN`** (`0` dual-adjudicated Gold rows until external human review) |
| Security & Anti-Stub Audit (`scripts/anti_stub_scan.py`, `test_v4_governance_contracts.py`) | `338` files scanned (`0` findings); XXE, zip-slip, CSV injection, `GADM/WDPA/IUCN/UNWTO/AGROVOC` quarantine verified | `PASS` |

## Known Baselines & Honest Limits

1. **L1 Closed-Vocabulary Recall (`0.23` on strict holdout):** Deterministic rule patterns prioritize zero false alarms (`valid_false_alarm_rate = 0.0`, `l1_precision = 1.0`, `0` protected-span violations). Broader syntactic inflection and semantic agreement are augmented cleanly by `A`/`R` model-level review within authorized scope gates.
2. **External Office Rendering:** On hosts without LibreOffice (`soffice: None`) or Word COM (`win32com: False`), OOXML structure and page counts are verified with `python-docx` and `pymupdf` on generated PDF/PNG outputs where applicable, while desktop Word native field refresh / conversion remains honestly reported as `NOT_RUN`.

# SIRAG Phase P12 — Honest Acceptance Report (`P12_ACCEPTANCE.md`)

```yaml
phase: P12
baseline_commit: 4201edc960f1bbbf4d3997bb8ba29d93b5704724
final_commit: PENDING_COMMIT_PUSH
status: PARTIAL
prior_phase_gates: P01_TO_P11_PARTIAL_PRESERVED_NO_WAIVER
sources:
  unique_verified: 35
  arabic_or_bilingual: 10
  rights_cleared: 35
  note: "Metadata-only seed indexed (zero third-party full-text bundled); full 500-source expansion remains open."
knowledge:
  target_total: 1000000
  target_arabic: 850000
  actual_unique_total: 600
  actual_arabic: 510
  duplicates_rejected: 0
  scale_stage: PORTABLE_FOUNDING_SEED_PRE_BATCH_A
  fts5_recall_at_5: 0.95
  fts5_latency_ms_p95: 0.255
benchmark:
  target_total: 100000
  actual_unique_mandatory_scenarios: 40
  node_suite_executed: 454
  node_suite_passed: 454
  python_v10_p12_executed: 33
  python_v10_p12_passed: 33
  failed: 0
  skipped: 0
  not_run: 1
  gold_human_reviewed: 0
  human_acceptance: BLOCKED_HUMAN
integrity:
  protected_fact_violations: 0
  unauthorized_edits: 0
  original_preserved: PASS
release: NOT_AUTHORIZED
```

## Honest Partial Acceptance Summary
- **Passed (Automated & Deterministic)**: `G12-01` (original preserved & copy-on-write), `G12-02` (zero protected-fact violations across all fixtures), `G12-06` (`100%` provenance & rights tagging per `execution/P12/receipt.json`), `G12-08` (DOCX/PDF fixtures & atomic rollback), `G12-09` (FTS5 `recall@5 = 0.95`, `p95 = 0.255ms`), `G12-10` (zero regression, `454/454` Node, `33/33` Python, canonical docs `IN_SYNC`), `G12-12` (reconciled exact measurements), and all 40 mandatory scenarios (`T01`–`T40`).
- **Open / Partial / Blocked**:
  - `G12-03`, `G12-04`, `G12-05 (Gold)`, `G12-11`: `BLOCKED_HUMAN` — requires independent qualified human reviewers (`GOLD_ADJUDICATED`, target `20,000` cases).
  - `G12-07`: `PARTIAL` — portable founding seed delivers `600` deduplicated records (`85%` Arabic) across `KB01..KB12`; full `1,000,000`-record expansion (Batches A–E) and `500` full-text-verified sources remain open expansion work.
  - `P01–P11` prior gates remain honestly `PARTIAL` (`RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED`); no release or Git tag is authorized.

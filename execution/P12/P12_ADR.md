# Architecture Decision Record — Phase P12 (`P12_ADR.md`)

- **ADR-ID**: `ADR-P12-001`
- **Date**: 2026-12-10
- **Status**: `ACCEPTED_FOR_P12_IMPLEMENTATION`

## Context
Phase P12 introduces **Academic Content Rationalization, Safe Reduction & Content Justification (ACR)** — diagnosing content bloat across Arabic and multilingual theses, chapters, proposals, articles, reports, and visual elements, while defending scientifically necessary material and protecting protected facts, negative results, hedging, citations, and reproducibility metadata.

## Architectural Decisions
1. **Workflow & Core Engine, NOT Skill #62**:
   - `academic-content-reduction` is implemented as a composable **workflow recipe** (`workflows/recipes/academic-content-reduction.md` + `.json`), a pure deterministic **core engine** (`core/acr/acr-engine-v12.mjs`), a **safe copy-on-write document engine** (`scripts/acr_document_engine.py`), and a **portable local knowledge bank** (`knowledge/academic-content-reduction/`).
   - Canonical registry counts remain strictly preserved (`61` skills, `128` methods, `39` MCP tools, `16` board roles, product version `4.1.0`) to prevent skill/tool duplication (`§2.3`).
2. **Non-Destructive by Default & Separated Execution Stages**:
   - `analyze`, `propose`, `validate_plan`, `apply_approved`, `compare`, and `defend` are strictly separated.
   - Ambiguous or colloquial queries such as «إيه اللي أقدر أحذفه؟» default to `DIAGNOSE_ONLY` with `write_authorization: false`.
   - Any authorized write targets a **new output copy** (copy-on-write) bound to the exact `input_sha256` with atomic rollback on post-edit integrity failure.
3. **Honest Knowledge Bank & Benchmark Scaling**:
   - P12 defines long-term expansion targets (`1,000,000` unique KB records across `KB01..KB12`, `100,000` independent `ACR-Bench` cases including `20,000` `GOLD_ADJUDICATED`).
   - Rather than fabricating repetitive duplicates or inflating Git history, P12 ships a **high-quality, deduplicated, provenance-tagged portable founding seed** across all `12` banks (`KB01..KB12`) indexed in local SQLite FTS5, plus a strictly disjoint **40-scenario mandatory `ACR-Bench` suite (`T01`–`T40`)** and `G12-01..G12-12` gates, while honestly marking full 1M/100k scaling and `GOLD_ADJUDICATED` human review as `PARTIAL` / `BLOCKED_HUMAN`.
4. **Offline-First & Zero Paid External Model Dependency**:
   - All core logic, Arabic search normalization with offsets, evidence graphs, counterfactual deletion simulation, FTS5 retrieval, and DOCX/PDF safety checks run locally offline (`execution/P12/test-results.json`) with zero external network calls or paid APIs.

---
name: sirag
description: "Academic writing and review, theses, data-source reports, literature, Arabic grammar, and GIS evidence. كتابة أكاديمية ورسائل، تدقيق عربي، مصادر بيانات وأدبيات، وتحليل مكاني."
metadata:
  version: "4.0.0"
---

# SIRAG | سِرَاج

Scientific Intelligence for Research and Analysis in Geography (`4.0.0`).

This compact entry point fits Antigravity's 24 KB load limit. Before acting, read the canonical bundled [SIRAG workflow](WORKFLOW.md) in this directory (and relevant `skills/<mode>/SKILL.md` or `workflows/recipes/*.md` files when in workspace) using the local file tool. Report any unavailable tool or file as `BLOCKED` or `NOT_RUN`.

## Quick V4.1 Operating Map
- **Dialogue & Charter (`Quick` / `Guided` / `Expert` / `Delegated`):** Classify user intent naturally across `R` (Review), `P` (Plan/Produce), `S` (Supervision), `D` (GIS/Data), `A` (Advisor), and `E` (Examiner) with <= 2 clarifying questions per round. Lock deliverables in `SessionCharter`, preserve SHA-256 hashes, and log delegated assumptions before high-impact execution.
- **Shared Knowledge & GeoLex V4.0 (`37` MCP Tools + `51` Recipes + `34` V4 Workflows + `45` Equations):** Query `knowledge/geolex/concepts.jsonl` (`20,165` concepts via SQLite FTS5), `knowledge/domains/DP-01..10.json`, `knowledge/geoscience/` (`4,741` lithostratigraphic/geomophic entities), and `gazetteer.json` (`15,873` entries) via `sirag_geolex_lookup`, `sirag_resolve_entity`, `sirag_compute_equation`, `sirag_domain_qa`, `sirag_lookup_knowledge`, `sirag_diacritize_arabic`, `sirag_translate_audit`, and `sirag_benchmark_status`. Follow `workflows/recipes/` (`R1..R4`, `P1..P3`, `S1`, `E1..E4`, `G1..G2`, `TR01..TR20`, `DIA01..DIA17`) and `GEO-W01..18` / `HG-W01..16`.
- **Scientific Translation (`TR`) & Arabic Diacritization (`DIA` / `Mode DIA`):** Run `S0–S8` translation verification (`T1 AR↔EN`, `T2 AR↔FR/ES/DE/RU/ZH`, experimental `T3` capped at `L1`, entity-value-unit parity, claim-strength guard, TMX/XLIFF project isolation, no hidden English pivot) alongside composable Arabic vocalization (`D0–D5` with `D1` smart selective default, 9 ops `ADD..CUSTOM_SCOPE`, strict base-letter/hamza/protected-span invariance). Never label synthetic data or AI review as human Gold.
- **Academic Depth (`L1–L5` + `Examiner E`):** Run multi-layer review (`arabic_rigor.mjs`, `unified_docx_review.py`, `weak-paragraph-detector.mjs`, `citation_integrity.mjs`, deterministic SciPy/GRIM `numeric_consistency.py`), keep protected spans (`﴿...﴾`, quotes, equations, `EPSG:\d+`, citations) untouched, run `Examiner E` (`lenses.json`, `viva-questions.json`, `RECONCILED_R_PLUS_E`), and refuse fabricated defense responses.
- **Geospatial Research Intelligence (`GRI`) & Document Delivery:** Set the scientific objective and requested output, inspect the data, compare methods and execute with verified local libraries by default. Probe a desktop GIS backend only for an explicit request or required native project output. Match maps and tables to underlying values, verify actual artifacts, and generate the execution guide from recorded steps. Record actual Word/LibreOffice rendering status.

## Core Safeguards
- Use `FULL_TEXT`, `ABSTRACT_AVAILABLE`, `METADATA_ONLY`, or `UNAVAILABLE` strictly as observed.
- Never fabricate DOIs, statistics, coordinates, CRS, or runtime results.
- Keep `SKILL.md` synced to `plugins/antigravity/SKILL.md` and `WORKFLOW.md` synced to `standalone/SKILL.md` via `scripts/install_local_skill.py`.

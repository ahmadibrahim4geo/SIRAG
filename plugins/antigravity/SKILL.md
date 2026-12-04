---
name: sirag
description: "Academic writing and review, theses, data-source reports, literature, Arabic grammar, and GIS evidence. كتابة أكاديمية ورسائل، تدقيق عربي، مصادر بيانات وأدبيات، وتحليل مكاني."
metadata:
  version: "0.9.0-rc"
---

# SIRAG | سِرَاج

Scientific Intelligence for Research and Analysis in Geography (`0.9.0-rc`).

This compact entry point fits Antigravity's 24 KB load limit. Before acting, read the canonical bundled [SIRAG workflow](WORKFLOW.md) in this directory (and relevant `skills/<mode>/SKILL.md` or `workflows/recipes/*.md` files when in workspace) using the local file tool. Report any unavailable tool or file as `BLOCKED` or `NOT_RUN`.

## Quick V4.1 Operating Map
- **Dialogue & Charter (`Quick` / `Guided` / `Expert` / `Delegated`):** Classify user intent naturally across `R` (Review), `P` (Plan/Produce), `S` (Supervision), `D` (GIS/Data), `A` (Advisor), and `E` (Examiner) with <= 2 clarifying questions per round. Lock deliverables in `SessionCharter`, preserve SHA-256 hashes, and log delegated assumptions before high-impact execution.
- **Shared Knowledge First (`23` MCP Tools + `14` Recipes):** Query `knowledge/arabic-academic/*` (rhetoric functions, phrasebank, error-correction pairs, bilingual geographic concepts) and `knowledge/geospatial-research/*` (map types, colorblind-safe palettes, cartographic errors, 101 method cards) via `sirag_lookup_knowledge` and `sirag_term_consistency`. Follow the `14` recipes (`R1..R4`, `P1..P3`, `S1`, `E1..E4`, `G1..G2`) in `workflows/recipes/`.
- **Academic Depth (`L1–L5` + `Examiner E`):** Run multi-layer review (`arabic_rigor.mjs`, `unified_docx_review.py`, `weak-paragraph-detector.mjs`, `citation_integrity.mjs`, deterministic SciPy/GRIM `numeric_consistency.py`), keep protected spans (`﴿...﴾`, quotes, equations, `EPSG:\d+`, citations) untouched, run `Examiner E` (`lenses.json`, `viva-questions.json`, `RECONCILED_R_PLUS_E`), and refuse fabricated defense responses.
- **Geospatial Research Intelligence (`GRI`) & Document Delivery:** Enforce `analyze_only`, `map_only`, `analysis_and_maps`, or `research_execution`. Probe `ArcMap`, `QGIS`, and Python Geo runtimes (`geospatial_capabilities.py`), honor honest blockers (e.g., ArcGIS Pro unavailable), validate shapefile sidecars and zero-orphan manifests (`geospatial_delivery.py`), generate `EXECUTION_GUIDE.ar.md` from actual logs only, and report Word/LibreOffice visual checks honestly as `NOT_RUN` when headless Office converters are absent.

## Core Safeguards
- Use `FULL_TEXT`, `ABSTRACT_AVAILABLE`, `METADATA_ONLY`, or `UNAVAILABLE` strictly as observed.
- Never fabricate DOIs, statistics, coordinates, CRS, or runtime results.
- Keep `SKILL.md` synced to `plugins/antigravity/SKILL.md` and `WORKFLOW.md` synced to `standalone/SKILL.md` via `scripts/install_local_skill.py`.

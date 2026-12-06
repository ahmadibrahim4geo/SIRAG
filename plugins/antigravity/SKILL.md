---
name: sirag
description: "Academic writing and review, theses, data-source reports, literature, Arabic grammar, and GIS evidence. كتابة أكاديمية ورسائل، تدقيق عربي، مصادر بيانات وأدبيات، وتحليل مكاني."
metadata:
  version: "4.1.0"
---

# SIRAG | سِرَاج

Scientific Intelligence for Research and Analysis in Geography (`4.1.0`).

This compact entry point fits Antigravity's 24 KB load limit. Before acting, read the canonical bundled [SIRAG workflow](WORKFLOW.md) in this directory (and relevant `skills/<mode>/SKILL.md` or `workflows/recipes/*.md` files when in workspace) using the local file tool. Report any unavailable tool or file as `BLOCKED` or `NOT_RUN`.

## Quick V4.1 Operating Map
- **Dialogue & Charter (`Quick` / `Guided` / `Expert` / `Delegated`):** Classify intent via `extractTaskContract` across `R/P/S/D/A/E`, enforce compute tiers `T0/T1/T2` (`auto_install: false`), keep `SessionCharter` SHA-256 locks, and avoid loading unrelated heavy GIS/MODFLOW/GeoAI stacks on research-only requests.
- **Knowledge, GeoLex & 30 Branches (`39` MCP Tools + `19`-Facet Index):** Query `knowledge/geolex/concepts.jsonl` (`20,263` concepts, `134` acronyms, TBX/SKOS/CSV exporters), `knowledge/branches/` (17 human + 12 physical/geoscience + BR-24 water = 30 §5.1 branches), `knowledge/domains/DP-01..10.json`, `knowledge/geoscience/` (`4,741` entities), and `gazetteer.json` (`15,873` entries) via `sirag_extract_task_contract`, `sirag_export_provenance`, `sirag_geolex_lookup`, `sirag_resolve_entity`, `sirag_compute_equation`, `sirag_domain_qa`, `sirag_review_flow` (Kappa/RoB), and `sirag_export_references` (RIS/BibTeX/CSL).
- **Groundwater, Hydrology & Hydraulics:** Run independent Groundwater Research (`10` subfields, `9` indexes, no mandatory GIS/MODFLOW), analytical Pumping Tests/CBE/SAR (`scripts/groundwater_pipeline.py`), Hydrology Routes `A–G` (`scripts/hydrology_pipeline.py`), and `9` Country Drainage Profiles + isolated `EPA SWMM 5.2` (`scripts/hydraulics_pipeline.py`).
- **GeoAI, Cloud EO, Read-Only IoT & Security:** Apply baseline-first ML & MGWR (`scripts/mgwr_engine.py`), AlphaEarth `int8` dequantization, STAC/COG/Zarr/GeoParquet offline parsing, 8-check read-only SensorThings QC (no actuator writes), `.safetensors`/`.onnx` weight checks, editable QGIS `.qpt` layouts (`qgis_adapter.py`), and W3C PROV / RO-Crate / Croissant provenance export.
- **Arabic, Universal Multilingual (`8` Groups) & Academic Review:** Enforce RTL/LTR script isolation (`knowledge/translation/language_capability_matrix.json`), selective D1 vocalization, `arabicAbjad`/`OMML` DOCX QA, and `E0–E5` reporting (`BLOCKED_HUMAN` where expert review is absent).

## Core Safeguards
- Use `FULL_TEXT`, `ABSTRACT_AVAILABLE`, `METADATA_ONLY`, or `UNAVAILABLE` strictly as observed.
- Never fabricate DOIs, statistics, coordinates, CRS, or runtime results.
- Keep `SKILL.md` synced to `plugins/antigravity/SKILL.md` and `WORKFLOW.md` synced to `standalone/SKILL.md` via `scripts/install_local_skill.py`.

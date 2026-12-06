# SIRAG 4.1.0 User Guide — Quality Max V2, 30 Branches, Groundwater Field, GeoLex & 39 MCP Tools

[النسخة العربية](USER_GUIDE_V4.ar.md) · [Knowledge Index](KNOWLEDGE_INDEX.md)

## 1. Architecture Summary (61 Unchanged Skills + Lazy Compute Tiers T0/T1/T2)
SIRAG 4.1.0 offers 61 specialist skills across 30 modes for physical, human and applied geography, hydrology, groundwater, hydraulics, GeoAI, IoT QC, and earth sciences, orchestrated via `extractTaskContract` and `selectModulesForIntent` (`auto_install: false`).

- **GeoLex core (`20,263` concepts, `134` acronyms, `2,296` glossary items):** Includes `knowledge/geolex/exporters.py` (`JSONL/CSV/TBX/SKOS-JSONLD`), `19`-facet `master_indexes.json`, and `R01–R60` open primary source catalog (`v2_sources_r01_r60.json`).
- **Separate Entity Registries (`P5/G4/H4`):** `15,873` geographic names (`gazetteer.json`) strictly separated from `4,741` stratigraphic/chronostratigraphic units (`geoscience_entities.jsonl`).
- **`30` Geographic Branches (`BR-01..BR-30`) & `10` Lazy Packs (`DP-01..DP-10`):** Full packs spanning Human (`BR-01..16, BR-29`), Physical/Geoscience (`BR-17..23, BR-25..28, BR-30`), and Water/Groundwater (`BR-24`, `10` independent subfields + `9` indexes without mandatory GIS/MODFLOW).
- **`71` Equations (`45` V4 + `26` V2)**, **Hydrology Routes `A–G`**, **`9` Middle East Drainage Country Codes**, isolated **`EPA SWMM 5.2`** adapter, **MGWR backfitting**, **AlphaEarth `int8` dequantization**, **STAC/COG/Zarr/GeoParquet**, **8-check read-only IoT QC**, and **W3C PROV / RO-Crate / Croissant + CycloneDX SBOM**.

## 2. Quick Usage Examples (MCP / CLI / Python)
```bash
# 1. Look up a concept or export TBX/SKOS/CSV
python -B -m scripts.geolex.lookup --query "Spatial resolution" --limit 5

# 2. Extract strict TaskContract or run V2 Quality Max / diagnostics
python -B scripts/quality_max_registry.py generate --verify --receipt reports/quality_max_receipt.json
python -B -m scripts.geolex.run_v4_diagnostics
# MCP tools: 39 total including sirag_extract_task_contract, sirag_export_provenance, sirag_geolex_lookup, sirag_compute_equation, sirag_domain_qa
```

## 3. Privacy, Licensing & Honest Acceptance Limits
- **Quarantined against MIT redistribution:** `gadm`, `wdpa`, `iucn-redlist`, `unwto`, `agrovoc`, and `tashkeela`.
- **Privacy Enforcement (`H-A01` / `BR-02` / `BR-29` / `IoT`):** Blocks patient/victim residential points, individual trajectories, active field hardware writes (`field_control_write`), and raw unsafe `.pkl`/`.pt` weights.
- **Gold Human Gate:** All `20,000` independent Gold tasks and `E5` expert acceptance across all `128` methods remain **`BLOCKED_HUMAN`**.

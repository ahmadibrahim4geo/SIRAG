# SIRAG 4.0.1 User Guide — GeoLex, 10 Geography Domain Packs, and 14 Geoscience Tracks

[النسخة العربية](USER_GUIDE_V4.ar.md) · [Knowledge Index](KNOWLEDGE_INDEX.md)

## 1. Architecture Summary (61 Unchanged Skills + Lazy Knowledge)
SIRAG 4.0.1 offers 61 specialist skills across 30 modes for physical, human and applied geography and earth sciences.

- **GeoLex core.** `knowledge/geolex/concepts.jsonl` contains 20,165 concepts across 23 primary domains, including 8,207 geoscience concepts. The runtime builds a versioned SQLite FTS5 cache on first use under the system temporary directory or `SIRAG_GEOLEX_CACHE_DIR`. The knowledge base also has 120 acronyms and 2,185 aligned glossary entries across seven languages.
- **Separate Entity Registries (`P5/G4/H4`):** `15,873` geographic names (`gazetteer.json`: `4,140` Egypt, Arab capitals, GeoNames CC-BY-4.0, `1,200` Pleiades CC-BY-3.0 HGIS places with `valid_from/valid_to`) strictly separated from `4,741` stratigraphic/chronostratigraphic units (`knowledge/geoscience/geoscience_entities.jsonl`: Macrostrat intervals & formations + Egypt/MENA reference units).
- **`10` Lazy Domain Packs (`knowledge/domains/DP-01..DP-10.json`):** Medical/Health (`DP-01`), Political/Electoral (`DP-02`), Economic/Energy (`DP-03`), Agricultural/Food (`DP-04`), Marine/Coastal (`DP-05`), Biogeography/Conservation (`DP-06`), Tourism/Heritage (`DP-07`), Historical HGIS (`DP-08`), Social/Urban/SUHI (`DP-09`), and Transport/Aviation/Arid/Cryosphere/Regional (`DP-10`).
- **`14` Geoscience Subtracks (`knowledge/geoscience/tracks.json`):** `G-01` Mineralogy through `G-14` Digital Geology & Spectral Remote Sensing.
- **`45` Equations (`42` domain + `3` basic)** & **`34` Workflows (`GEO-W01..18` + `HG-W01..16`)** with mandatory invariants (`G-A01..30`, `H-A01..24`).

## 2. Quick Usage Examples (MCP / CLI / Python)
```bash
# 1. Look up a concept using the local FTS5 index
python -B -m scripts.geolex.lookup --query "Spatial resolution" --limit 5

# 2. Compute any of the 42 domain equations with guard checks (node / MCP)
# MCP tools: sirag_geolex_lookup, sirag_resolve_entity, sirag_compute_equation, sirag_domain_qa (37 tools total)

# 3. Check quarantined sources, Silver/Holdout isolation, & V4 diagnostic suites
python -B -m scripts.geolex.run_v4_diagnostics
```

## 3. Privacy, Licensing & Honest Acceptance Limits
- **Quarantined against MIT redistribution:** `gadm`, `wdpa`, `iucn-redlist`, `unwto`, `agrovoc` (license header discrepancy), and `tashkeela`.
- **Privacy Enforcement (`H-A01` / `H-A15`):** Individual medical coordinates are blocked; unprotected heritage sites have exact coordinates masked (`MASKED_PROTECTED_HERITAGE`).
- **Gold Human Gate:** Human Gold annotations remain **`BLOCKED_HUMAN`** (`review_templates/HUMAN_REVIEW_GUIDE.md` provides `560` stratified CSV review rows + `304` unvocalized diacritization rows awaiting independent human adjudication).

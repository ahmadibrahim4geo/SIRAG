# License & Third-party rights
SIRAG is open-source software licensed under the MIT License (see `LICENSE`).
The framework includes derived GeoLex terminology and historical-place and geological-entity records. Each source retains its own terms. See [Data & Knowledge Licenses](DATA_LICENSES.md), [Third-Party Notices](THIRD_PARTY_NOTICES.md), and the [source manifest](libraries/data-source-registry/sources_manifest.json) for attribution, permitted uses, and the distinction between distributed records and reference-only sources. A portable instructions archive contains the workflow text and this notice.

## Natural Earth real-data test subset
The two Natural Earth 1:110m test GeoJSON subsets are public-domain map data, not SIRAG source-code license grants. Made with Natural Earth. Upstream tag v5.1.2, commit f1890d9f152c896d250a77557a5751a93d494776. Rights: https://www.naturalearthdata.com/about/terms-of-use/ . See tests/fixtures/natural-earth-provenance.json for exact original blobs and transformations. De facto generalized boundaries and historical estimates; not legal boundaries or authoritative population data.

## Academic, Knowledge & Geospatial References
All Arabic academic phrasebank items (`knowledge/arabic-academic/`), error-correction pairs, and `300`-item holdout benchmarks are original curated research examples grounded in open-access linguistic/editorial sources cited in `docs/SOURCE_REGISTRY.md` and `EASI` source records (`reports/EASI_EVALUATION.md`). Color palettes and cartographic error checks (`knowledge/geospatial-research/`) use mathematical perceptual principles without vendoring proprietary fonts, symbols, or third-party assets.

## P13 Reference-Only Policy & Out-of-Repo Evaluation Sources
Under `OWNER-DELEGATED-2026-12-10-P13`, third-party reference corpora remain strictly reference-only (`FAO AGROVOC` remains quarantined; 11 terminology bodies remain `reference_only`). Out-of-repo local evaluation benchmarks (`Tanzil` CC BY 3.0 verbatim, `Quranic Arabic Corpus 0.4` GNU GPL verbatim, `FLORES+` CC BY-SA 4.0, `ISO/TC 211 MLGT`, and `Crossref/Retraction Watch` CC0) are never distributed inside SIRAG packages. See [DATA_LICENSES.md](DATA_LICENSES.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Phase 16 SGME Optional Provider & Supply-Chain Policy
Phase 16 (`SGME V2.0`) preserves SIRAG's pure MIT core distribution: external GIS-MCP server catalogs (`sparkgeo/geo-mcp-servers`, `gisMcp`, `gis-mcp`, `qgis-mcp`) were audited at metadata level only (`0` third-party code copied or bundled), and local `GIS Development Skills` / owner workspace adapters remain strictly opt-in, path-verified, and excluded from distributable archives.


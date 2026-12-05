# License & Third-party rights
SIRAG is open-source software licensed under the MIT License (see `LICENSE`).
The framework includes derived GeoLex terminology and historical-place and geological-entity records. Each source retains its own terms. See [Data & Knowledge Licenses](DATA_LICENSES.md), [Third-Party Notices](THIRD_PARTY_NOTICES.md), and the [source manifest](libraries/data-source-registry/sources_manifest.json) for attribution, permitted uses, and the distinction between distributed records and reference-only sources. A portable instructions archive contains the workflow text and this notice.

## Natural Earth real-data test subset
The two Natural Earth 1:110m test GeoJSON subsets are public-domain map data, not SIRAG source-code license grants. Made with Natural Earth. Upstream tag v5.1.2, commit f1890d9f152c896d250a77557a5751a93d494776. Rights: https://www.naturalearthdata.com/about/terms-of-use/ . See tests/fixtures/natural-earth-provenance.json for exact original blobs and transformations. De facto generalized boundaries and historical estimates; not legal boundaries or authoritative population data.

## Academic, Knowledge & Geospatial References
All Arabic academic phrasebank items (`knowledge/arabic-academic/`), error-correction pairs, and `300`-item holdout benchmarks are original curated research examples grounded in open-access linguistic/editorial sources cited in `docs/SOURCE_REGISTRY.md` and `EASI` source records (`reports/EASI_EVALUATION.md`). Color palettes and cartographic error checks (`knowledge/geospatial-research/`) use mathematical perceptual principles without vendoring proprietary fonts, symbols, or third-party assets.

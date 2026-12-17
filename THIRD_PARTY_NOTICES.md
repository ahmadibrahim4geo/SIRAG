# Third-Party Notices (`SIRAG v4.1.0`)

See [`NOTICE.md`](./NOTICE.md) and [`DATA_LICENSES.md`](./DATA_LICENSES.md) for the complete separation between MIT-licensed source code and third-party data/vocabulary licenses.

## Attributed Open-Data Integrations & Reference Standards

- **Macrostrat** ([API v2](https://macrostrat.org/docs/data-services), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)): Stratigraphic names, lithologies, and geological intervals in GeoLex and the entity registry. SIRAG selects and normalizes rows. Preserve the API record locators and credit the original dataset contributors when applying a source to a publication.
- **GeoNames** ([data exports](https://www.geonames.org/export/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)): Place labels and coordinates derived from the Egypt and `cities15000` exports. SIRAG selects rows, normalizes names, rounds coordinates, and preserves GeoNames IDs.
- **Wikidata** (`https://www.wikidata.org/`, `CC0-1.0`): Used for structured multilingual concept and entity labels where explicitly tagged `source_id: "wikidata"`.
- **Pleiades** ([the contributors to the Pleiades gazetteer](https://pleiades.stoa.org/downloads), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)): Historical places selected from the CSV export. SIRAG preserves Pleiades IDs and date fields, rounds representative coordinates, and withholds coordinates of selected heritage types pending review.
- **OpenAlex** ([topics and concepts](https://docs.openalex.org/), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)): Source labels and keywords in draft GeoLex records. SIRAG routes the records by domain and retains source locators.
- **Natural Earth** (`https://www.naturalearthdata.com/`, `Public Domain`): Used for generalized geographic reference boundaries and test fixtures (`v5.1.2`).
- **geoBoundaries** (`https://www.geoboundaries.org/`, `CC-BY-4.0`): Open-licensed administrative boundary reference alternative to restricted datasets (`GADM`).
- **World Bank Open Data** (`https://data.worldbank.org/`, `CC-BY-4.0`): Open socioeconomic reference indicators (`DP-03`).
- **UNESCO Thesaurus** (`https://vocabularies.unesco.org/`, `CC-BY-SA-3.0-IGO`): Referenced and selectively attributed where explicitly tagged with Share-Alike metadata.
- **OpenStreetMap / OpenFlights** (`ODbL-1.0`): Referenced with explicit Share-Alike disclosure; never misrepresented as MIT.
- **Restricted Datasets Never Bundled in MIT Archives:** `GADM`, `WDPA`, `IUCN Red List`, `UNWTO`, `FAO AGROVOC` (pending release license resolution), `openAIP`, `OpenSky`, `WorldClim`, `Tashkeela`, `Mishkal`, `PyArabic`, `Tashkeel-v4`.
- **V4.1 Open Reference & Standards Attributions (Metadata / Contracts Only):** UNESCO Thesaurus verified `OFFICIAL_DIRECT` entries (`CC-BY-SA-3.0-IGO`), The Groundwater Project (`gw-project.org`), USGS MODFLOW 6 & PHREEQC (`Public Domain`), EPA SWMM 5.2 (`Public Domain`), OGC SensorThings API (`OGC Open Standard`), and Google DeepMind AlphaEarth Foundations attribution guidance (`CC-BY-4.0` / requester-pays caveats).
- **P13 Local-Only External Evaluation Sources (Downloaded Out-of-Repo Only, Never Bundled):**
  - **Tanzil Project** (`https://tanzil.net`, `CC BY 3.0`, verbatim copies only, no modification).
  - **Quranic Arabic Corpus 0.4** (`https://corpus.quran.com`, Copyright (C) 2011 Kais Dukes, `GNU GPL`, verbatim copies only, no modification).
  - **FLORES+** (`openlanguagedata/flores_plus`, `CC BY-SA 4.0`, gated evaluation-integrity terms).
  - **ISO/TC 211 Multi-Lingual Glossary of Terms (MLGT)** (`https://isotc211.geolexica.org/`, `https://github.com/ISO-TC211/TMG`, pair/locator cross-matching only).
  - **Crossref / Retraction Watch Database** (`https://gitlab.com/crossref/retraction-watch-data`, `CC0-1.0`, attribution requested).
- **Optional Out-of-Repo Local OCR Engines & Models (Never Bundled in MIT Archives; Opt-In Local Cache Only):**
  - **Waraqa OCR** (`https://github.com/ieasybooks/waraqa`, `https://github.com/ieasybooks/waraqa-rs`, `https://huggingface.co/ieasybooks-org/waraqa`, `Apache-2.0`, by `ieasybooks` / الكتب المُيسّرة): Optional offline CPU ONNX Arabic/Turath OCR integrated via adapter only. Note: the hosted web preview (`https://arabi.tools/ocr`) is strictly for manual non-sensitive testing and is never called programmatically by SIRAG.
  - **PaddleOCR-VL-1.8** (`https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8`, `PaddlePaddle` / `PP-DocLayoutV4`): Optional offline local GPU VLM document parser integrated via isolated adapter only; verify the upstream Hugging Face model card license terms before installing locally.


# Data & Knowledge Licenses Policy (`SIRAG v4.1.0`)

**Code vs. Data Separation:**
- SIRAG's **source code** (Python, JavaScript/Node.js, schemas, recipes, and original documentation) is licensed under the **MIT License** ([`LICENSE`](./LICENSE)).
- **Third-party vocabularies, gazetteers, corpora, and geospatial datasets are NEVER automatically relicensed under MIT.** Every imported or referenced artifact carries its own explicit license metadata in [`libraries/data-source-registry/sources_manifest.json`](./libraries/data-source-registry/sources_manifest.json) and [`libraries/data-source-registry/attribution.json`](./libraries/data-source-registry/attribution.json).

---

## 1. Open-Redistributable Sources (`IMPORT` — Permitted in Core/Distributable Artifacts with Attribution)

| Source ID | Source Name | Verified License | Commercial | Conditions |
|---|---|---|---|---|
| `sirag-original` | SIRAG Original Curated Seeds, Definitions & Equations | `MIT` | Allowed | SIRAG Project |
| `wikidata` | Wikidata Structured Labels & Identifiers | `CC0-1.0` | Allowed | Applies to structured items/labels; never generalize to external linked media/text |
| `natural-earth` | Natural Earth Vector/Raster Map Data | `Public Domain` | Allowed | Cite Natural Earth version/commit |
| `macrostrat` | Macrostrat API v2 (Stratigraphy, Lithologies, Intervals) | `CC-BY-4.0` | Allowed | Explicit attribution (`Macrostrat`) + source layer attribution |
| `geoboundaries` | geoBoundaries Open Administrative Boundaries | `CC-BY-4.0` | Allowed | Attribution required; non-authoritative boundaries |
| `geonames` | GeoNames Geographical Database | `CC-BY-4.0` | Allowed | Explicit attribution (`GeoNames`) + version date |
| `pleiades` | Pleiades Historical Gazetteer | `CC-BY-3.0` | Allowed | Explicit attribution (`Pleiades / ISAW NYU`) |
| `worldbank-opendata` | World Bank Open Data API | `CC-BY-4.0` | Allowed | Attribution + indicator base year & currency preservation |
| `global-solar-wind-atlas` | Global Solar Atlas / Global Wind Atlas | `CC-BY-4.0` | Allowed | Attribution; theoretical resource != grid connection capacity |
| `isric-soilgrids` | ISRIC SoilGrids 250m | `CC-BY-4.0` | Allowed | Attribution; coarse modeled grids != plot lab tests |
| `ourairports` | OurAirports Open Data | `CC0-1.0` / `PD` | Allowed | Not certified AIRAC navigation data |
| `gemet` | GEMET (EEA Eionet Environmental Thesaurus) | `CC-BY-4.0` | Allowed | Attribution required; live endpoint returned `HTTP 503` on `2026-12-05` (`NOT_RUN` for bulk pull) |
| `osm` | OpenStreetMap (when distributed) | `ODbL-1.0` | Allowed (Share-Alike) | Must preserve `ODbL` attribution & Share-Alike obligation separately from MIT |

---

## 2. Reference-Only & Protected Sources (`REFERENCE` — Citation/Consultation Only, NO Bulk Copy)

- **Esri GIS Dictionary & A to Z GIS (3rd ed., 2025)** — Copyrighted; reference/conceptual comparison only.
- **AGI Glossary of Geology (6th ed.)** — Copyrighted; no bulk copying or systematic translation.
- **ISO 19104:2016 / ISO/TC 211 MLGT** — Copyrighted standards; reference only unless explicit redistributable license is verified.
- **Egyptian Supreme Council of Culture GIS Glossary (2024), Cairo Arabic Academy, Arabterm, ALECSO (`alecso-geog-1994`), UNTERM, UNDRR, WMO, IPCC, EMRA** — Consultation/verification references unless explicit redistributable release is documented.
- **Torab *Encyclopedia of Geomorphology* (`torab-geomorph-2009`, 2nd ed. 2009/2011) & Pierre George *Dictionnaire de la Géographie* (`pierre-george-ar-2002`, trans. Dr. Hamad El-Tofaili, 2nd ed. 2002)** — Copyrighted Arabic geographic reference works; **headword, French/English equivalent, and domain-tag cross-matching only (`reference_only`)**. Zero verbatim explanatory paragraphs are copied into **SIRAG Geographic Dictionary (SGD)** (`knowledge/geolex/`).
- **UNESCO Thesaurus (`CC-BY-SA 3.0 IGO`) & `agentlans/wikidata-entity-translations` (`CC BY 4.0`)** — Attribution retained separately from Wikidata `CC0-1.0` structured labels; quarantined `agrovoc` citations remain strictly inside `attestation_refs` and are never emitted as `source_id: "agrovoc"` (preserving `governance.py` and `governance.json` quarantine).
- **UNWTO Tourism Statistics** — Restricted publication terms; consultation only, never redistributed in MIT bundles.

---

## 3. Quarantined / Non-Commercial / Prohibited from MIT Bundles (`BLOCKED` / `LOCAL_OPTIONAL`)

- **`GADM` (`gadm.org`)** — Non-commercial / academic redistribution restrictions; **prohibited from MIT bundle distribution** (`LOCAL_OPTIONAL` / `prohibited` in distributable packages). Use **`geoBoundaries` (`CC-BY-4.0`)** or **`Natural Earth` (`PD`)** instead.
- **`WDPA` (Protected Planet) & `IUCN Red List`** — Non-commercial restrictions prohibit commercial redistribution inside MIT archives; **`quarantined`** (`REFERENCE` / `LOCAL_OPTIONAL` only).
- **`FAO AGROVOC`** — **License Conflict Detected (`2026-12-05`):**
  - `https://aims.fao.org/standards/agrovoc/access-agrovoc` states `CC-BY IGO 3.0` for UN languages (EN, RU, FR, ES, AR, ZH).
  - `https://www.fao.org/agrovoc/maintenance` states `CC-BY-4.0` for UN languages.
  - Prior SIRAG audit (`SECTION7_RESOURCE_EVALUATION.md`) observed `CC-BY-NC-SA-3.0-IGO` in older documentation.
  - **Policy:** Held as `BLOCKED` / `LOCAL_OPTIONAL` until the specific downloadable RDF release header confirms exact terms.
- **`OpenSky Network`, `openAIP` (`CC-BY-NC-SA`), `WorldClim` (`non-commercial`)** — Non-commercial terms isolated from MIT archives (`FREEMIUM_CONDITIONAL` / `LOCAL_OPTIONAL`).
- **`Tashkeela` (`GPL-2.0`), `PyArabic`/`Mishkal` (`GPL-3.0`), `Tashkeel-v4` (`NC`)** — Excluded from MIT core distribution.

---

## 4. Privacy & High-Risk Spatial Data Controls

- **Medical Geography (`DP-01`, `H-A01`):** Individual patient residential coordinates and personal health identifiers are strictly blocked from storage, export, or map rendering; only aggregated/anonymized counts with small-number warnings (`O < 20`) are allowed.
- **Heritage & Archaeology (`DP-07`, `DP-08`, `H-A15`):** Unprotected/loot-vulnerable archaeological coordinates are masked/generalized (`sensitivity="protected_heritage"`).
- **Private Boreholes & Thesis Measurements (`G-A21`):** Private researcher well/lab logs default to local-only (`privacy="restricted"` or `"private"`), never auto-uploaded or included in public `plugins/full-bundle-files.json`.
- **Disputed Borders & Toponyms (`DP-02`, `H-A06`):** Neutral scientific reporting of multiple official/historical designations without fabricating diplomatic recognition.

## Source snapshots behind the place and geoscience registries

The hashes identify the cached public inputs inspected during release preparation. Gazetteer records keep their GeoNames or Pleiades IDs. Macrostrat records keep API record locators. The Pleiades CSV is a rolling export and its numbered archival release was not established.

| Input | Version or observed date | SHA-256 |
| --- | --- | --- |
| GeoNames Egypt `EG.zip` | ZIP member date 2026-12-04 | `38c8ac26669fe70e81ab915dbc11dca2f276ab0cc81ccbef46cdd492ad826366` |
| GeoNames `cities15000.zip` | ZIP member date 2026-12-04 | `dc0b8f107c077d7e87342071f951915737ca17fe904643994af4e68bc32268fc` |
| Pleiades `pleiades-places-latest.csv.gz` | Rolling CSV export | `4a13d5e86f15f706ef60382a701fdd1726587f4d517eb0be3ce513fda03d93a4` |
| Macrostrat geological intervals | API v2 | `03b8abb6ec4494df9107aaf2e567539c3a8b36a556d6419feeba637673d20eec` |
| Macrostrat formal stratigraphic names | API v2 | `2b9cbebfd1a7b4a3d830f3cf926ffb98229185c163d2b0a9430b9940f356fe4a` |

SIRAG withheld coordinates for 136 Pleiades records whose primary or secondary source types indicate heritage review. The remaining coordinates retain the source scope and positional uncertainty. See [Third-Party Notices](THIRD_PARTY_NOTICES.md) for attribution and source-specific terms.

## 5. V4.1 / V2.0 Cloud EO, AlphaEarth & Hydrogeology Open Reference Policies

- **AlphaEarth Foundations (`GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`):** Embedding outputs carry `CC-BY-4.0` attribution when accessed under permitted Earth Engine or open GCS mirrors; **Requester Pays** GCS buckets remain explicitly gated behind user billing approval and are never silently fetched by SIRAG.
- **Hydrogeology & Hydraulics Manuals:** USGS (`MODFLOW 6`, `PHREEQC`), EPA (`SWMM 5.2`), *The Groundwater Project* (`Freeze & Cherry`), `Kruseman & de Ridder` (`ILRI`), and IAEA manuals follow their respective public-domain / open-access attributions without bundling external binaries.
- **National Engineering Drainage Manuals (`SA`, `AE-*`, `EG`, `QA`, `OM`, `KW`, `BH`):** Authority names are metadata identifiers only; project-specific editions must be supplied by the supervising engineer.

## 6. P13 Reference-Only Policy & Local External Evaluation Caches (`OWNER-DELEGATED-2026-12-10-P13`)

SIRAG officially adopts a **Reference-Only Policy** for third-party linguistic, terminological, and benchmark corpora: no restricted, verbatim-only, copyleft, or share-alike external corpus is redistributed inside this MIT repository or its packaged archives. This policy substantially reduces licensing risk (final legal determinations remain outside automated agent authority).

External evaluation datasets downloaded locally into the out-of-repo cache (`%LOCALAPPDATA%\SIRAG\cache` on Windows, `~/.cache/sirag` otherwise) are read-only, SHA-256 verified, and never committed or bundled:

| External Evaluation Source | License & Conditions | Local-Only Use in SIRAG |
| --- | --- | --- |
| **Tanzil Quran Text (`simple`)** (`https://tanzil.net`) | `CC BY 3.0`, verbatim copies only, no modification, attribution + link required | Read-only positive reference for Arabic grammar/diacritization gates (`Q1`, `Q2`, `classical_quranic` stratum) |

| **Quranic Arabic Corpus 0.4** (`https://corpus.quran.com`) | `GNU GPL`, verbatim copies only, no modification, attribution + link required | Read-only local morphology/syntax reference (`Q3`, `Q4`); never bundled in MIT repo |
| **FLORES+ `devtest`** (`openlanguagedata/flores_plus`) | `CC BY-SA 4.0` + gated evaluation-integrity terms | Local translation evaluation (`ar<->en`, `ar<->fr`); never committed to prevent benchmark leakage |
| **ISO/TC 211 Multi-Lingual Glossary of Terms (MLGT)** (`https://github.com/ISO-TC211/TMG`) | Open standards terminology reference | Pair/locator cross-matching only (`SOURCE_ATTESTED`); full glossary never copied |
| **Crossref / Retraction Watch Database** (`https://gitlab.com/crossref/retraction-watch-data`) | `CC0-1.0` (public domain metadata; attribution requested) | Retraction detection benchmark (`WP-14`) |
| **UD Arabic-PADT / WikiNews-2024** | `CC BY-NC-SA` / unspecified repo license | Optional local-only MSA evaluation complement; never bundled |
| **SadeedDiac-25** | `CC BY-NC-SA 4.0` as specified by the dataset publisher | Local noncommercial diagnostic evaluation of the original benchmark partition. [Dataset and license](https://huggingface.co/datasets/Misraj/SadeedDiac-25) |

P15 stores the Tanzil corpus in an external cache. The quotation verifier uses the SHA-256-registered verbatim bytes and evidence receipts omit the corpus. The MOS crosswalk stores owner-supplied catalogue metadata. Shamela text requires documented edition-specific rights and remains outside Git. Europe PMC inspections check the item-level JATS license, and the rights decision and storage policy apply to each retrieved article separately.

The P15 diagnostic ONNX runs used local SHA-256-pinned CATT EO and Rawi v2 weights under Apache-2.0 and libtashkeel weights under MIT. Model files, vocabulary assets and benchmark text stay in external caches. [CATT EO](https://huggingface.co/TigreGotico/catt-diacritizer) · [Rawi v2](https://huggingface.co/TigreGotico/rawi-v2) · [libtashkeel](https://huggingface.co/TigreGotico/libtashkeel-diacritizer)

---

## 7. Phase 16 SGME External Repositories & Owner Projects Boundary

- **External GIS-MCP References (`153` audited candidates across `sparkgeo/geo-mcp-servers`, `aiHelpmate/gisMcp`, `mahdin75/gis-mcp`, `nkarasiak/qgis-mcp`, and catalog seeds):** Metadata and architectural reference audit only (`execution/P16/external_mcp_inventory.json`). **Zero third-party source code is copied, vendored, or relicensed under MIT inside SIRAG packages**; any optional runtime integration uses lazy metadata/schema contracts (`core/geospatial/supply_chain.mjs`) enforcing explicit approval and pinned revision digests.
- **GIS Development Skills (`D:\My Software\Skills\GIS Development Skills`) & Owner Local Projects (`OWN-01..OWN-16`):** Integrated as strictly **optional local providers** (`engineering-dev` in `core/capability-discovery/extras.json` and `adapters/owner_projects/owner_adapters.py`). Proprietary, AGPL/GPL, or commercial third-party repos (such as `Z EARTH`, `FreeArcGISPro`, or non-redistributable local artifacts) are never bundled into MIT release archives.


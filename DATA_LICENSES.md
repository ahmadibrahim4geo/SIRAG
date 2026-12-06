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
- **Egyptian Supreme Council of Culture GIS Glossary (2024), Cairo Arabic Academy, Arabterm, ALECSO, UNTERM, UNDRR, WMO, IPCC, EMRA** — Consultation/verification references unless explicit redistributable release is documented.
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

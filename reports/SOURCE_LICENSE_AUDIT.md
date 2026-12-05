# Source & License Verification Audit (`SIRAG v4.0` — `P1 / G1 / H1`)

- **Audit Date:** `2026-12-05`
- **Method:** Live read-only HTTP inspection of public license pages, API responses, and repository manifests (`User-Agent: SIRAG-Research-Tool/4.0`); zero private research data transmitted.

## Live Verification Results (`2026-12-05`)

| Resource | Endpoint Audited | HTTP / Outcome | Observed License Evidence | Disposition |
|---|---|---|---|---|
| **Macrostrat API v2** | `https://macrostrat.org/api/v2/defs/strat_names?rank=Fm&environ=marine&format=json` & `/defs/lithologies` & `/defs/intervals` | `200 OK` | Explicit JSON header `"license": "CC-BY 4.0"` | **`IMPORT`** |
| **GeoNames Dumps** | `https://download.geonames.org/export/dump/readme.txt` | `200 OK` | `"licensed under a Creative Commons Attribution 4.0 License, see https://creativecommons.org/licenses/by/4.0/"` | **`IMPORT`** (with attribution) |
| **Wikidata Action API** | `https://www.wikidata.org/w/api.php?action=wbgetentities...` | `200 OK` | Structured labels/QIDs under `CC0 1.0` per Wikimedia licensing policy | **`IMPORT`** (structured items only) |
| **Pleiades Gazetteer** | `https://pleiades.stoa.org/downloads` | `200 OK` | `"Creative Commons Attribution 3.0 License (cc-by)"` | **`IMPORT`** (with attribution) |
| **geoBoundaries** | `https://www.geoboundaries.org/api/current/gbOpen/EGY/ADM0/` | `200 OK` | `CC BY 4.0` open administrative boundary API | **`IMPORT`** (replaces quarantined `GADM`) |
| **World Bank Open Data** | `https://api.worldbank.org/v2/indicator?format=json&per_page=2` | `200 OK` | `CC BY 4.0` | **`IMPORT`** (discovery/metadata) |
| **FAO AGROVOC** | `https://aims.fao.org/standards/agrovoc/access-agrovoc` vs `https://www.fao.org/agrovoc/maintenance` | `200 OK` | **CONFLICT OBSERVED:** AIMS Access page states `CC-BY IGO 3.0` for UN languages; FAO Maintenance page states `CC-BY-4.0`; prior `SECTION7` audit noted `CC-BY-NC-SA-3.0-IGO`. | **`BLOCKED`** (until RDF release file header resolves conflict) |
| **GEMET (EEA)** | `https://www.eionet.europa.eu/gemet/en/about/` & `/latest/` | `503 Service Temporarily Unavailable` | Known `CC-BY-4.0` per prior EEA docs (`SECTION7`), but live server returned `503` on `2026-12-05`. | **`LOCAL_OPTIONAL` / `NOT_RUN`** for live import |
| **ICS JSON (ARDC LDA)** | `https://vocabs.ardc.edu.au/...` | `TimeoutError` | Endpoint timed out on `2026-12-05` | **`REFERENCE`** (use Macrostrat `CC-BY-4.0` intervals + manual ICS chart check) |
| **USGS Thesaurus** | `https://apps.usgs.gov/thesaurus/` | `200 OK` | US Federal Government Public Domain (verify third-party exceptions per entry) | **`REFERENCE`** |
| **CGI Vocabularies / BGS** | `https://cgi.vocabs.ga.gov.au/`, `https://www.bgs.ac.uk/information-hub/dictionaries/vocabularies/` | `200 OK` | Requires per-vocabulary license inspection | **`REFERENCE`** |
| **GADM / WDPA / IUCN / UNWTO** | Policy review | — | Non-commercial or no-redistribution clauses incompatible with `MIT` archive distribution | **`BLOCKED` (Quarantined)** |

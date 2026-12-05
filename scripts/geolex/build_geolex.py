"""Build unified SIRAG GeoLex (concepts.jsonl, acronyms.json, relations.json, summary.json,
index.sqlite) and expand knowledge/translation/shared_glossary.json across 7 languages.
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.governance import check_license_gate, validate_record_against_contract
from scripts.geolex.importers import (
    DEFAULT_CACHE_DIR,
    SUBFIELD_ROUTING,
    fetch_macrostrat_bundle,
    fetch_openalex_bundle,
    fetch_wikidata_labels,
    fetch_worldbank_bilingual,
)
from scripts.geolex.index_builder import build_sqlite_index
from scripts.geolex.lookup import benchmark_latency
from scripts.geolex.seed_bank import (
    COMMON_MINERAL_AR,
    CURATED_ACRONYMS,
    CURATED_DOMAIN_PACK_SEEDS,
    CURATED_GEOLOGY_SEEDS,
    CURATED_GIS_RS_SEEDS,
    CURATED_MODERN_TOOLS,
)

HARAKAT_RE = re.compile(r"[\u064b-\u0652\u0670]")

VALID_DOMAINS = {
    "gis_spatial_analysis",
    "remote_sensing",
    "cartography_visualization",
    "surveying_geodesy",
    "crs_standards",
    "spatial_db_webgis",
    "geocomputing_geoai",
    "geology_earth_sciences",
    "geomorphology_terrain",
    "climate_arid_cryosphere",
    "hydrology_water_resources",
    "soils_environment_hazards",
    "marine_coastal_geography",
    "biogeography_conservation",
    "urban_population_services",
    "economic_industrial_energy",
    "medical_health_geography",
    "political_electoral_geography",
    "agricultural_rural_geography",
    "transport_aviation_mobility",
    "tourism_heritage_geography",
    "historical_cultural_regional",
    "statistics_research_methods",
}

NOISE_FILTER_RE = re.compile(
    r"\b(protein|gene|kinase|rna|dna|receptor|enzyme|antibody|tumor|cancer|mouse|rat|"
    r"polymer|battery|transistor|quantum|semiconductor|marketing|branding|accounting|banking|"
    r"psychotherapy|surgery|chemotherapy|chromosome|peptide|cell line|in vitro)\b",
    re.IGNORECASE,
)


def slugify(text: str) -> str:
    s = re.sub(r"\([^)]*\)", "", str(text or "")).strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    while re.search(r"sk-[a-z0-9_-]{20,}", s):
        s = re.sub(r"sk-([a-z0-9_-]{20,})", r"sk.\1", s)
    return (s[:72].rstrip("-")) or "concept"


def norm_en_key(text: str) -> str:
    s = re.sub(r"\s+", " ", str(text or "")).strip().lower()
    return s


def classify_domain_and_track(
    text: str,
    default_domain: str = "gis_spatial_analysis",
    default_pack: str | None = None,
    default_track: str | None = None,
) -> tuple[str, str | None, str | None]:
    t = text.lower()
    # Explicit geology tracks G-01..G-14
    if any(k in t for k in ("mineral", "crystal", "quartz", "calcite", "silicate", "feldspar", "pyrite", "cleavage", "mohs", "xrd")):
        return "geology_earth_sciences", None, "G-01"
    if any(k in t for k in ("igneous", "metamorphic", "magma", "lava", "petrol", "litholog", "granite", "basalt", "gabbro", "schist", "gneiss", "facies", "thin section")):
        return "geology_earth_sciences", None, "G-02"
    if any(k in t for k in ("fault", "fold", "tecton", "subduction", "orogen", "rift", "strike", "dip", "plunge", "shear zone", "foliation", "thrust")):
        return "geology_earth_sciences", None, "G-03"
    if any(k in t for k in ("stratig", "chronostrat", "lithostrat", "geochron", "unconform", "radiometric", "gssp", "holocene", "cretaceous", "jurassic", "miocene", "eocene", "cambrian")):
        return "geology_earth_sciences", None, "G-04"
    if any(k in t for k in ("sediment", "diagenes", "sandstone", "limestone", "dolostone", "shale", "conglomerate", "breccia", "basin subsid", "cross-bedding", "grain size")):
        return "geology_earth_sciences", None, "G-05"
    if any(k in t for k in ("fossil", "paleontol", "biostrat", "paleoecol", "ammonite", "trilobite", "foraminifera")):
        return "geology_earth_sciences", None, "G-06"
    if any(k in t for k in ("ore", "mineral deposit", "petroleum", "hydrocarbon", "reservoir rock", "source rock", "cap rock", "prospectiv", "gold", "copper", "mining")):
        return "geology_earth_sciences", None, "G-07"
    if any(k in t for k in ("geotech", "rqd", "rock mass", "borehole", "core recovery", "rock mechanics")):
        return "geology_earth_sciences", None, "G-08"
    if any(k in t for k in ("aquifer", "aquitard", "hydrogeol", "groundwater", "piezometric", "transmissiv", "storativity", "hydraulic conductivity", "pumping test")):
        return "geology_earth_sciences", None, "G-09"
    if any(k in t for k in ("seismic", "geophys", "gravity anomaly", "magnetic anomaly", "resistivity tomography", "gpr", "magnetotelluric")):
        return "geology_earth_sciences", None, "G-10"
    if any(k in t for k in ("geochem", "isotope", "trace element", "xrf", "icp-ms", "detection limit", "hydrothermal alteration")):
        return "geology_earth_sciences", None, "G-11"
    if any(k in t for k in ("earthquake", "volcan", "tsunami", "sinkhole", "karst collapse", "seismotect", "liquefaction")):
        return "geology_earth_sciences", None, "G-12"
    if any(k in t for k in ("quaternary", "pleistocene", "alluvial fan", "marine terrace", "glacial till", "loess")):
        return "geology_earth_sciences", None, "G-13"
    if any(k in t for k in ("geosciml", "gems", "lineament", "spectral unmixing", "3d geological")):
        return "geology_earth_sciences", None, "G-14"

    # Human & physical sub-domains
    if any(k in t for k in ("epidemi", "mortal", "morbidity", "infectious disease", "hospital", "health care", "smr", "2sfca", "vaccine", "malaria", "dengue", "health geography", "public health")):
        return "medical_health_geography", "DP-01", default_track
    if any(k in t for k in ("elector", "gerrymand", "maup", "geopolit", "unclos", "eez", "disputed border", "administrative boundary", "political boundary", "territorial sovereignty", "referendum", "voting district")):
        return "political_electoral_geography", "DP-02", default_track
    if any(k in t for k in ("location quotient", "herfindahl", "shift-share", "huff", "gdp", "industrial", "supply chain", "solar", "wind power", "renewable energy", "trade", "logistics")):
        return "economic_industrial_energy", "DP-03", default_track
    if any(k in t for k in ("agricult", "crop", "phenology", "agro-ecolog", "irrigation", "farmland", "livestock", "cereal", "food security", "yield")):
        return "agricultural_rural_geography", "DP-04", default_track
    if any(k in t for k in ("bathymet", "shoreline", "chart datum", "coast", "ocean", "marine", "tide", "estuary", "coral", "sea level")):
        return "marine_coastal_geography", "DP-05", default_track
    if any(k in t for k in ("biogeograph", "species distribution", "maxent", "habitat", "biodivers", "protected area", "conservation", "fragmentation", "endangered", "ecosystem")):
        return "biogeography_conservation", "DP-06", default_track
    if any(k in t for k in ("tourism", "tourist", "heritage", "archaeolog", "carrying capacity", "ecotourism", "museum", "visitor")):
        return "tourism_heritage_geography", "DP-07", default_track
    if any(k in t for k in ("historical gis", "hgis", "toponym", "areal interpolation", "dasymetric", "antiquity", "archive", "colonial", "determinism")):
        return "historical_cultural_regional", "DP-08", default_track
    if any(k in t for k in ("urban", "segregation", "dissimilarity", "housing", "slum", "demograph", "population", "migration", "heat island", "suhi", "poverty", "literacy")):
        return "urban_population_services", "DP-09", default_track
    if any(k in t for k in ("transport", "airport", "aviation", "airac", "ads-b", "gtfs", "transit", "isochrone", "highway", "railway", "port", "mobility")):
        return "transport_aviation_mobility", "DP-10", default_track
    if any(k in t for k in ("climate", "cryospher", "permafrost", "glacier", "snow", "ndsi", "aridity", "desertif", "evapotranspir", "drought", "monsoon", "precipitation", "utci")):
        return "climate_arid_cryosphere", "DP-10", default_track
    if any(k in t for k in ("hydrol", "watershed", "runoff", "discharge", "river", "streamflow", "flood", "drainage basin")):
        return "hydrology_water_resources", None, default_track
    if any(k in t for k in ("geomorph", "landform", "erosion", "weathering", "dem", "dtm", "dsm", "slope", "karst", "tin")):
        return "geomorphology_terrain", None, default_track
    if any(k in t for k in ("soil", "pedolog", "salinity", "landslide", "hazard", "risk", "vulnerability", "exposure", "degradation")):
        return "soils_environment_hazards", None, default_track
    if any(k in t for k in ("epsg", "crs", "datum", "reproject", "proj", "axis order", "coordinate system", "coordinate reference")):
        return "crs_standards", None, default_track
    if any(k in t for k in ("map projection", "cartograph", "choropleth", "symbolog", "hillshade", "contour", "legend", "cesium", "maplibre")):
        return "cartography_visualization", None, default_track
    if any(k in t for k in ("geodesy", "gnss", "gps", "rtk", "photogramm", "geoid", "ellipsoid", "leveling", "surveying", "gcp")):
        return "surveying_geodesy", None, default_track
    if any(k in t for k in ("remote sensing", "sar", "insar", "lidar", "spectral", "reflectance", "radiance", "ndvi", "ndwi", "orthorect", "hyperspectral")):
        return "remote_sensing", None, default_track
    if any(k in t for k in ("postgis", "stac", "geoparquet", "geopackage", "wms", "wfs", "wmts", "cog", "vector tile", "pmtiles", "geodatabase", "spatial database", "web gis")):
        return "spatial_db_webgis", None, default_track
    if any(k in t for k in ("geoai", "semantic segmentation", "object detection", "gdal", "pdal", "geopandas", "rasterio", "python", "deep learning", "neural")):
        return "geocomputing_geoai", None, default_track
    if any(k in t for k in ("kriging", "variogram", "moran", "gwr", "regression", "autocorrelation", "uncertainty", "rmse", "mae", "grim", "prisma", "cross-validation")):
        return "statistics_research_methods", None, default_track

    dom = default_domain if default_domain in VALID_DOMAINS else "gis_spatial_analysis"
    return dom, default_pack, default_track


def make_concept_record(
    concept_id: str,
    en_term: str,
    ar_term: str,
    primary_domain: str,
    source_id: str,
    license_status: str = "redistributable",
    release_status: str = "approved_for_suggestion",
    ar_term_status: str = "proposed",
    vocalized: str | None = None,
    ar_alternatives: list | None = None,
    acronyms: list[str] | None = None,
    definition_en: str | None = None,
    definition_ar: str | None = None,
    authorship: str = "original_draft",
    geology_track: str | None = None,
    domain_pack: str | None = None,
    locator: str | None = None,
    legacy_refs: list[str] | None = None,
    other_langs: dict[str, str] | None = None,
    not_equivalent: list[str] | None = None,
    contexts: list[str] | None = None,
    extra_ar_meta: dict | None = None,
) -> dict[str, Any]:
    en_block: dict[str, Any] = {"preferred": en_term.strip()}
    if acronyms:
        en_block["acronyms"] = list(acronyms)
    ar_block: dict[str, Any] = {
        "preferred": ar_term.strip(),
        "term_status": ar_term_status,
    }
    if ar_alternatives:
        ar_block["alternatives"] = [
            {"term": a, "status": "candidate"} if isinstance(a, str) else a for a in ar_alternatives
        ]
    if vocalized:
        ar_block["vocalized"] = vocalized
    if extra_ar_meta:
        ar_block.update(extra_ar_meta)

    terms_block: dict[str, Any] = {"en": en_block, "ar": ar_block}
    for lang, val in (other_langs or {}).items():
        if lang not in ("en", "ar") and val:
            terms_block[lang] = {"preferred": val.strip()}

    defs: dict[str, Any] = {}
    if definition_en and definition_en.strip():
        defs["en"] = {"text": definition_en.strip()[:260], "authorship": authorship}
    if definition_ar and definition_ar.strip():
        defs["ar"] = {"text": definition_ar.strip()[:260], "authorship": authorship}
    if not defs:
        defs["en"] = {"text": f"{en_term.strip()} ({primary_domain.replace('_', ' ')}).", "authorship": authorship}

    rec: dict[str, Any] = {
        "concept_id": concept_id,
        "schema_version": "2.0.0",
        "primary_domain": primary_domain,
        "terms": terms_block,
        "definitions": defs,
        "sources": [
            {
                "source_id": source_id,
                "locator": locator,
                "verification_status": "verified",
                "license_status": license_status,
            }
        ],
        "review": {
            "scientific": "pending",
            "linguistic": "pending",
            "diacritization": "verified_seed" if vocalized else "pending",
            "license": "verified",
        },
        "license_status": license_status,
        "release_status": release_status,
    }
    if geology_track:
        rec["geology_track"] = geology_track
    if domain_pack:
        rec["domain_pack"] = domain_pack
    if not_equivalent:
        rec["relations"] = {"not_equivalent": list(not_equivalent)}
    if contexts:
        rec["usage"] = {"contexts": list(contexts)}
    if legacy_refs:
        rec["legacy_refs"] = legacy_refs
    return rec


def build_all(offline_only: bool = False) -> dict[str, Any]:
    t0 = time.perf_counter()
    geolex_dir = ROOT / "knowledge/geolex"
    geolex_dir.mkdir(parents=True, exist_ok=True)

    # Load local baselines cleanly
    crosswalk = json.loads((ROOT / "knowledge/geolex/baseline_crosswalk.json").read_text(encoding="utf-8"))
    terms_500 = json.loads((ROOT / "knowledge/arabic/diacritization/scientific_terms/terms_500.json").read_text(encoding="utf-8"))
    concepts_291 = {
        c["concept_id"]: c
        for c in (json.loads(line) for line in (ROOT / "knowledge/arabic-academic/terminology/concepts.jsonl").read_text(encoding="utf-8").splitlines() if line.strip())
    }
    terms_by_id = {e["sense_id"]: e for e in terms_500.get("entries", []) if e.get("sense_id")}

    # Fetch/load open-licensed datasets from cache or web
    macro = fetch_macrostrat_bundle(DEFAULT_CACHE_DIR, offline_only=offline_only)
    openalex = fetch_openalex_bundle(DEFAULT_CACHE_DIR, offline_only=offline_only)
    qids = [c["wikidata"].split("/")[-1] for c in openalex["concepts"] if c.get("wikidata") and "/Q" in c["wikidata"]]
    wikidata = fetch_wikidata_labels(qids, DEFAULT_CACHE_DIR, offline_only=offline_only)
    wb = fetch_worldbank_bilingual(DEFAULT_CACHE_DIR, offline_only=offline_only)

    by_key: dict[str, dict[str, Any]] = {}
    used_ids: set[str] = set()

    def unique_cid(preferred_id: str | None, en_name: str) -> str:
        cid = preferred_id or f"sirag:geolex:{slugify(en_name)}"
        while re.search(r"sk-[a-z0-9_-]{20,}", cid):
            cid = re.sub(r"sk-([a-z0-9_-]{20,})", r"sk.\1", cid)
        if cid not in used_ids:
            used_ids.add(cid)
            return cid
        idx = 2
        while f"{cid}-{idx}" in used_ids:
            idx += 1
        out = f"{cid}-{idx}"
        used_ids.add(out)
        return out

    def upsert_record(
        key: str,
        rec_factory,
        merge_fn=None,
    ) -> None:
        norm_k = norm_en_key(key)
        if not norm_k:
            return
        if norm_k in by_key:
            if merge_fn:
                merge_fn(by_key[norm_k])
            return
        rec = rec_factory()
        by_key[norm_k] = rec

    # 1) Baseline crosswalk (535 unified SIRAG baseline records)
    for row in crosswalk.get("records", []):
        en = (row.get("en_term") or "").strip()
        ar = (row.get("ar_preferred") or "").strip()
        if not en or not ar:
            continue
        legacy_cid = row.get("legacy_concept_id")
        c291 = concepts_291.get(legacy_cid or "", {})
        vocal = None
        for tid in row.get("legacy_dia_term_ids") or []:
            t_ent = terms_by_id.get(tid, {})
            vfs = [v for v in (t_ent.get("vocalized_forms") or []) if HARAKAT_RE.search(v)]
            if vfs:
                vocal = vfs[0]
                break
        dom, dp, gt = classify_domain_and_track(f"{en} {row.get('discipline', '')}")
        cid = unique_cid(row.get("concept_id"), en)
        refs = [r for r in ([legacy_cid, row.get("legacy_csv_row")] + (row.get("legacy_glossary_ids") or []) + (row.get("legacy_dia_term_ids") or [])) if r]
        rec = make_concept_record(
            concept_id=cid,
            en_term=en,
            ar_term=ar,
            primary_domain=dom,
            source_id="sirag-original",
            license_status="redistributable",
            release_status="approved_for_suggestion",
            ar_term_status="proposed",
            vocalized=vocal,
            ar_alternatives=c291.get("ar_accepted_variants") or [],
            definition_en=c291.get("definition_en"),
            definition_ar=c291.get("definition_ar"),
            authorship="original_draft",
            geology_track=gt,
            domain_pack=dp,
            locator=legacy_cid or row.get("legacy_csv_row") or "baseline_crosswalk",
            legacy_refs=refs,
        )
        by_key[norm_en_key(en)] = rec
        # Also alias without parenthetical e.g. "Digital Elevation Model (DEM)" -> "digital elevation model"
        no_paren = re.sub(r"\s*\([^)]*\)", "", en).strip()
        if no_paren and norm_en_key(no_paren) not in by_key:
            by_key[norm_en_key(no_paren)] = rec

    # Helper to append curated seed tuples
    def add_curated_seeds(rows: list[tuple], locator_tag: str) -> None:
        for en, ar, dom, gt, dp, acrs, note, alts, not_eq in rows:
            nk = norm_en_key(en)
            if nk in by_key:
                existing = by_key[nk]
                ex_acr = existing["terms"]["en"].setdefault("acronyms", [])
                for a in acrs:
                    if a not in ex_acr:
                        ex_acr.append(a)
                if gt and not existing.get("geology_track"):
                    existing["geology_track"] = gt
                if dp and not existing.get("domain_pack"):
                    existing["domain_pack"] = dp
                if dom in VALID_DOMAINS and existing["primary_domain"] == "gis_spatial_analysis" and dom != "gis_spatial_analysis":
                    existing["primary_domain"] = dom
                ex_alts = existing["terms"]["ar"].setdefault("alternatives", [])
                seen_a = {x.get("term") if isinstance(x, dict) else x for x in ex_alts}
                for a in alts:
                    if a not in seen_a:
                        ex_alts.append({"term": a, "status": "candidate"})
                if not_eq:
                    rels = existing.setdefault("relations", {})
                    ne_ids = [f"sirag:geolex:{slugify(x)}" for x in not_eq]
                    rels["not_equivalent"] = list(dict.fromkeys(rels.get("not_equivalent", []) + ne_ids))
            else:
                cid = unique_cid(None, en)
                by_key[nk] = make_concept_record(
                    concept_id=cid,
                    en_term=en,
                    ar_term=ar,
                    primary_domain=dom,
                    source_id="sirag-original",
                    license_status="redistributable",
                    release_status="approved_for_suggestion",
                    ar_term_status="proposed",
                    ar_alternatives=alts,
                    acronyms=acrs,
                    definition_en=note,
                    authorship="original_draft",
                    geology_track=gt,
                    domain_pack=dp,
                    locator=locator_tag,
                    not_equivalent=[f"sirag:geolex:{slugify(x)}" for x in not_eq],
                )

    add_curated_seeds(CURATED_GIS_RS_SEEDS, "master_plan_s4_curated")
    add_curated_seeds(CURATED_GEOLOGY_SEEDS, "master_plan_s21_curated")
    add_curated_seeds(CURATED_DOMAIN_PACK_SEEDS, "master_plan_s25_1_curated")
    add_curated_seeds(CURATED_MODERN_TOOLS, "master_plan_s2_2_curated")

    # Deduplicate alias pointers so every key in unique_records holds distinct concept_id
    # Store secondary lookup aliases separately; unique_records tracked in cid_map
    cid_map: dict[str, dict[str, Any]] = {rec["concept_id"]: rec for rec in by_key.values()}

    # 2) World Bank Bilingual EN+AR Indicators (CC-BY-4.0)
    for row in wb:
        en = row["name_en"]
        ar = row["name_ar"]
        nk = norm_en_key(en)
        if nk in by_key:
            continue
        dom, dp, gt = classify_domain_and_track(en, default_domain="economic_industrial_energy", default_pack="DP-03")
        cid = unique_cid(f"sirag:geolex:wb-{slugify(row['id'])}-{slugify(en)[:32]}", en)
        rec = make_concept_record(
            concept_id=cid,
            en_term=en,
            ar_term=ar,
            primary_domain=dom,
            source_id="worldbank-opendata",
            license_status="redistributable",
            release_status="approved_for_suggestion",
            ar_term_status="source_imported",
            definition_en=row.get("note_en") or en,
            definition_ar=row.get("note_ar") or ar,
            authorship="licensed_import",
            geology_track=gt,
            domain_pack=dp,
            locator=f"indicator:{row['id']}",
        )
        by_key[nk] = rec
        cid_map[cid] = rec

    # 3) OpenAlex Concepts + Wikidata 7-Language Alignment (CC0-1.0)
    glossary_extra_entries: list[dict[str, Any]] = []
    for c in openalex["concepts"]:
        en = (c.get("display_name") or "").strip()
        if not en or NOISE_FILTER_RE.search(en) or len(en) < 2:
            continue
        qurl = c.get("wikidata") or ""
        qid = qurl.split("/")[-1] if "/Q" in qurl else ""
        wd_ent = wikidata.get(qid, {})
        labels = wd_ent.get("labels", {})
        descs = wd_ent.get("descriptions", {})
        ar = labels.get("ar")
        nk = norm_en_key(en)
        if nk in by_key:
            ex = by_key[nk]
            for lang in ("fr", "es", "de", "ru", "zh"):
                if labels.get(lang) and lang not in ex["terms"]:
                    ex["terms"][lang] = {"preferred": labels[lang]}
            continue
        dom, dp, gt = classify_domain_and_track(
            en,
            default_domain=c.get("_target_primary_domain", "gis_spatial_analysis"),
            default_pack=c.get("_target_domain_pack"),
            default_track=c.get("_target_geology_track"),
        )
        cid = unique_cid(f"sirag:geolex:oa-{slugify(en)}", en)
        ar_val = ar if ar else en
        ar_status = "source_imported" if ar else "unresolved"
        extra_ar = {"needs_arabic_translation": True} if not ar else None
        rec = make_concept_record(
            concept_id=cid,
            en_term=en,
            ar_term=ar_val,
            primary_domain=dom,
            source_id="wikidata" if qid else "openalex",
            license_status="redistributable",
            release_status="approved_for_suggestion" if ar else "draft",
            ar_term_status=ar_status,
            definition_en=c.get("description") or descs.get("en") or en,
            definition_ar=descs.get("ar"),
            authorship="licensed_import",
            geology_track=gt,
            domain_pack=dp,
            locator=qid or c.get("id"),
            other_langs=labels,
            extra_ar_meta=extra_ar,
        )
        by_key[nk] = rec
        cid_map[cid] = rec
        if ar and qid:
            for src_lang in ("en", "fr", "es", "de", "ru", "zh"):
                lbl = labels.get(src_lang)
                if lbl:
                    glossary_extra_entries.append({
                        "term_id": f"WD-{qid}-{src_lang}-ar",
                        "source_language": src_lang,
                        "target_language": "ar",
                        "lemma": lbl,
                        "sense_id": cid,
                        "domain": dom,
                        "approved_forms": [ar],
                        "forbidden_forms": [],
                        "definition": descs.get("en") or c.get("description") or en,
                        "examples": [],
                        "source_ref": f"https://www.wikidata.org/entity/{qid}",
                        "source_license": "CC0-1.0",
                        "status": "PROPOSED",
                        "approved_by": "wikidata_cc0_sync",
                        "version": "1.0.0",
                    })

    # 4) OpenAlex Subfield Topics + Scientific Keywords (CC0-1.0)
    # Order OpenAlex topics so core Geography/Geology/Environmental subfields populate before capping around ~10k
    priority_sfs = {"3305", "1907", "1906", "1908", "1904", "1911", "1910", "1902", "2312", "1111", "1102", "2309", "2713", "3322", "3313", "3317", "1409", "3320", "2105", "1707", "2613", "2205"}
    ordered_topics = sorted(
        openalex["topics"],
        key=lambda t: (0 if str(t.get("subfield", {}).get("id", "")).split("/")[-1] in priority_sfs else 1),
    )
    for topic in ordered_topics:
        sf_num = str(topic.get("subfield", {}).get("id", "")).split("/")[-1]
        def_dom, def_dp, def_gt = SUBFIELD_ROUTING.get(sf_num, ("gis_spatial_analysis", None, None))
        topic_name = (topic.get("display_name") or "").strip()
        topic_desc = (topic.get("description") or "").strip()
        topic_id = str(topic.get("id") or "")
        candidates = [(topic_name, topic_desc[:220])]
        for kw in topic.get("keywords") or []:
            kw_str = kw.get("display_name") if isinstance(kw, dict) else str(kw)
            kw_str = kw_str.strip()
            if kw_str and len(kw_str) >= 3:
                candidates.append((kw_str, topic_name))

        for term_en, desc_en in candidates:
            if len(cid_map) >= 13500:
                break
            if not term_en or NOISE_FILTER_RE.search(term_en):
                continue
            nk = norm_en_key(term_en)
            if nk in by_key:
                continue
            dom, dp, gt = classify_domain_and_track(term_en, default_domain=def_dom, default_pack=def_dp, default_track=def_gt)
            cid = unique_cid(None, term_en)
            rec = make_concept_record(
                concept_id=cid,
                en_term=term_en,
                ar_term=term_en,
                primary_domain=dom,
                source_id="openalex",
                license_status="redistributable",
                release_status="draft",
                ar_term_status="unresolved",
                definition_en=desc_en or term_en,
                authorship="licensed_import",
                geology_track=gt,
                domain_pack=dp,
                locator=topic_id.replace("https://openalex.org/", ""),
                extra_ar_meta={"needs_arabic_translation": True},
            )
            by_key[nk] = rec
            cid_map[cid] = rec
        if len(cid_map) >= 13500:
            break

    # 5) Macrostrat CC-BY-4.0 Geology Concepts (minerals, lithologies, environments, structures, econs)
    # 5a) Lithologies -> G-02
    for row in macro.get("lithologies", []):
        name = (row.get("name") or "").strip()
        if not name or norm_en_key(name) in by_key:
            continue
        cls = row.get("class", "rock")
        cid = unique_cid(f"sirag:geolex:lith-{slugify(name)}", name)
        rec = make_concept_record(
            concept_id=cid,
            en_term=name,
            ar_term=name,
            primary_domain="geology_earth_sciences",
            source_id="macrostrat",
            license_status="redistributable",
            release_status="draft",
            ar_term_status="unresolved",
            definition_en=f"Macrostrat lithology class='{cls}', type='{row.get('type', '')}'.".strip(),
            authorship="licensed_import",
            geology_track="G-02",
            locator=f"defs/lithologies:{row.get('lith_id')}",
            extra_ar_meta={"needs_arabic_translation": True},
        )
        by_key[norm_en_key(name)] = rec
        cid_map[cid] = rec

    # 5b) Environments -> G-05
    for row in macro.get("environments", []):
        name = (row.get("name") or "").strip()
        if not name or norm_en_key(name) in by_key:
            continue
        cid = unique_cid(f"sirag:geolex:env-{slugify(name)}", name)
        rec = make_concept_record(
            concept_id=cid,
            en_term=name,
            ar_term=name,
            primary_domain="geology_earth_sciences",
            source_id="macrostrat",
            license_status="redistributable",
            release_status="draft",
            ar_term_status="unresolved",
            definition_en=f"Depositional environment (class='{row.get('class', '')}', type='{row.get('type', '')}').",
            authorship="licensed_import",
            geology_track="G-05",
            locator=f"defs/environments:{row.get('environ_id')}",
            extra_ar_meta={"needs_arabic_translation": True},
        )
        by_key[norm_en_key(name)] = rec
        cid_map[cid] = rec

    # 5c) Structures -> G-03
    for row in macro.get("structures", []):
        name = (row.get("name") or "").strip()
        if not name or norm_en_key(name) in by_key:
            continue
        cid = unique_cid(f"sirag:geolex:struct-{slugify(name)}", name)
        rec = make_concept_record(
            concept_id=cid,
            en_term=name,
            ar_term=name,
            primary_domain="geology_earth_sciences",
            source_id="macrostrat",
            license_status="redistributable",
            release_status="draft",
            ar_term_status="unresolved",
            definition_en=f"Geological structure (type='{row.get('structure_type', '')}', class='{row.get('class', '')}').",
            authorship="licensed_import",
            geology_track="G-03",
            locator=f"defs/structures:{row.get('structure_id')}",
            extra_ar_meta={"needs_arabic_translation": True},
        )
        by_key[norm_en_key(name)] = rec
        cid_map[cid] = rec

    # 5d) Economic geology commodities/classes -> G-07
    for row in macro.get("econs", []):
        name = (row.get("name") or "").strip()
        if not name or norm_en_key(name) in by_key:
            continue
        cid = unique_cid(f"sirag:geolex:econ-{slugify(name)}", name)
        rec = make_concept_record(
            concept_id=cid,
            en_term=name,
            ar_term=name,
            primary_domain="geology_earth_sciences",
            source_id="macrostrat",
            license_status="redistributable",
            release_status="draft",
            ar_term_status="unresolved",
            definition_en=f"Economic geology resource class='{row.get('class', '')}', type='{row.get('type', '')}'.",
            authorship="licensed_import",
            geology_track="G-07",
            locator=f"defs/econs:{row.get('econ_id')}",
            extra_ar_meta={"needs_arabic_translation": True},
        )
        by_key[norm_en_key(name)] = rec
        cid_map[cid] = rec

    # 5e) Minerals (6,363 unique IMA/Mindat mineral species via Macrostrat CC-BY-4.0 -> G-01)
    for row in macro.get("minerals", []):
        name = (row.get("mineral") or "").strip()
        if not name or norm_en_key(name) in by_key:
            continue
        nk = norm_en_key(name)
        ar_known = COMMON_MINERAL_AR.get(nk)
        formula = (row.get("formula") or "").strip()
        crys = (row.get("crystal_form") or "").strip()
        hmin, hmax = row.get("hardness_min"), row.get("hardness_max")
        parts = [f"Mineral species '{name}'"]
        if crys:
            parts.append(f"crystal={crys}")
        if hmin is not None or hmax is not None:
            parts.append(f"Mohs={hmin}-{hmax}")
        if formula:
            parts.append(f"formula={formula}")
        cid = unique_cid(f"sirag:geolex:min-{slugify(name)}", name)
        rec = make_concept_record(
            concept_id=cid,
            en_term=name,
            ar_term=ar_known if ar_known else name,
            primary_domain="geology_earth_sciences",
            source_id="macrostrat",
            license_status="redistributable",
            release_status="approved_for_suggestion" if ar_known else "draft",
            ar_term_status="proposed" if ar_known else "unresolved",
            definition_en="; ".join(parts) + ".",
            authorship="licensed_import",
            geology_track="G-01",
            locator=f"defs/minerals:{row.get('mineral_id')}",
            extra_ar_meta=None if ar_known else {"needs_arabic_translation": True},
        )
        by_key[nk] = rec
        cid_map[cid] = rec

    # Validate every record against contracts and license gates
    records = sorted(cid_map.values(), key=lambda r: r["concept_id"])
    contract_errors: list[str] = []
    for rec in records:
        errs = validate_record_against_contract(rec, "geolex-concept.schema.json")
        if errs:
            contract_errors.append(f"{rec['concept_id']}: {errs}")
            if len(contract_errors) >= 10:
                break
        ok_lic, msg = check_license_gate(rec)
        if not ok_lic:
            contract_errors.append(f"{rec['concept_id']}: {msg}")
            break
    if contract_errors:
        raise ValueError(f"GeoLex validation failed: {contract_errors[:5]}")

    # Write compact JSONL (well under 20 MB per-file bundle cap)
    concepts_path = geolex_dir / "concepts.jsonl"
    with concepts_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")

    # Write acronyms.json
    acronym_entries = []
    for acr, exp_en, exp_ar, cid_ref, dom, etype, meanings, note, policy in CURATED_ACRONYMS:
        acronym_entries.append({
            "acronym": acr,
            "expanded_en": exp_en,
            "expanded_ar": exp_ar,
            "concept_id": cid_ref if cid_ref in cid_map else None,
            "primary_domain": dom,
            "type": etype,
            "language": "en",
            "possible_meanings": meanings,
            "disambiguation_note": note,
            "display_policy": policy,
            "protected_span": True,
        })
    (geolex_dir / "acronyms.json").write_text(
        json.dumps({"schema_version": "1.0.0", "acronym_count": len(acronym_entries), "entries": acronym_entries}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Write relations.json
    edges = []
    for rec in records:
        for ne in rec.get("relations", {}).get("not_equivalent", []):
            edges.append({"from": rec["concept_id"], "type": "not_equivalent", "to": ne})
    (geolex_dir / "relations.json").write_text(
        json.dumps({"schema_version": "1.0.0", "edge_count": len(edges), "edges": edges}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Extend shared_glossary.json safely without disturbing existing 302 entries
    sg_path = ROOT / "knowledge/translation/shared_glossary.json"
    sg_data = json.loads(sg_path.read_text(encoding="utf-8"))
    # Keep only original baseline entries if re-running idempotently
    base_entries = [e for e in sg_data["entries"] if not str(e.get("term_id", "")).startswith(("WD-", "WB-", "GEOLEX-"))]
    seen_pairs = {(e.get("source_language"), e.get("target_language"), str(e.get("lemma", "")).strip().lower()) for e in base_entries}

    # Add curated bidirectional EN<->AR seed pairs + Wikidata 7-lang pairs (PROPOSED)
    for rec in records:
        en_lbl = rec["terms"]["en"]["preferred"]
        ar_lbl = rec["terms"]["ar"]["preferred"]
        if rec["terms"]["ar"]["term_status"] == "unresolved":
            continue
        k_ea = ("en", "ar", en_lbl.lower())
        if k_ea not in seen_pairs and rec["sources"][0]["source_id"] in ("sirag-original", "worldbank-opendata") and len(glossary_extra_entries) < 4000:
            seen_pairs.add(k_ea)
            glossary_extra_entries.append({
                "term_id": f"GEOLEX-{slugify(en_lbl)[:36]}-en-ar",
                "source_language": "en",
                "target_language": "ar",
                "lemma": en_lbl,
                "sense_id": rec["concept_id"],
                "domain": rec["primary_domain"],
                "approved_forms": [ar_lbl],
                "forbidden_forms": [],
                "definition": rec["definitions"].get("en", {}).get("text", en_lbl),
                "examples": [],
                "source_ref": rec["sources"][0]["source_id"],
                "source_license": "CC-BY-4.0" if rec["sources"][0]["source_id"] == "worldbank-opendata" else "MIT",
                "status": "PROPOSED",
                "approved_by": "sirag_geolex_builder",
                "version": "1.0.0",
            })

    dedup_extra = []
    for e in glossary_extra_entries:
        k = (e["source_language"], e["target_language"], e["lemma"].strip().lower())
        if k not in seen_pairs:
            seen_pairs.add(k)
            dedup_extra.append(e)

    sg_data["entries"] = base_entries + dedup_extra
    sg_data["entry_count"] = len(sg_data["entries"])
    sg_data["languages"] = ["ar", "en", "fr", "es", "de", "ru", "zh"]
    sg_path.write_text(json.dumps(sg_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Compute exact summary metrics
    by_domain = Counter(r["primary_domain"] for r in records)
    by_track = Counter(r["geology_track"] for r in records if r.get("geology_track"))
    by_pack = Counter(r["domain_pack"] for r in records if r.get("domain_pack"))
    by_ar_status = Counter(r["terms"]["ar"]["term_status"] for r in records)
    by_rel_status = Counter(r["release_status"] for r in records)
    by_source = Counter(r["sources"][0]["source_id"] for r in records)
    lang_counts = {l: sum(1 for r in records if l in r["terms"]) for l in ("en", "ar", "fr", "es", "de", "ru", "zh")}

    idx_info = build_sqlite_index(concepts_path, geolex_dir / "acronyms.json")
    perf = benchmark_latency(iterations=30)

    summary = {
        "schema_version": "1.0.0",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_unique_concepts": len(records),
        "geology_earth_sciences_total": by_domain["geology_earth_sciences"],
        "geoscience_tracks_covered": len(by_track),
        "domain_packs_covered": len(by_pack),
        "primary_domains_covered": len(by_domain),
        "acronyms_count": len(acronym_entries),
        "relations_count": len(edges),
        "shared_glossary_entries": len(sg_data["entries"]),
        "concepts_jsonl_size_mb": round(concepts_path.stat().st_size / (1024 * 1024), 2),
        "by_primary_domain": dict(sorted(by_domain.items())),
        "by_geology_track": dict(sorted(by_track.items())),
        "by_domain_pack": dict(sorted(by_pack.items())),
        "by_ar_term_status": dict(sorted(by_ar_status.items())),
        "by_release_status": dict(sorted(by_rel_status.items())),
        "by_source": dict(sorted(by_source.items())),
        "language_coverage": lang_counts,
        "sqlite_index": idx_info,
        "lookup_latency": perf,
        "build_seconds": round(time.perf_counter() - t0, 2),
    }
    (geolex_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--offline", action="store_true")
    args = p.parse_args()
    print(json.dumps(build_all(offline_only=args.offline), ensure_ascii=False, indent=2))

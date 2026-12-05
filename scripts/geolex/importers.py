"""Licensed open-data importers for SIRAG GeoLex, Geosciences, Gazetteer & Multilingual Glossary (P4/G3/H3).

Supported Redistributable Sources (audited in reports/SOURCE_LICENSE_AUDIT.md):
- Macrostrat API v2 (CC-BY-4.0)
- OpenAlex API v2 topics, concepts & keywords (CC0-1.0)
- Wikidata Action API wbgetentities multilingual labels (CC0-1.0)
- World Bank Indicators API v2 EN & AR (CC-BY-4.0)

Strictly blocks quarantined sources (GADM, WDPA, IUCN, UNWTO, AGROVOC, Tashkeela),
enforces HTTPS allowlist, path-containment, XXE-safe XML checks, and CSV sanitization.
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from scripts.geolex.governance import QUARANTINED_SOURCES, sanitize_csv_cell, validate_safe_relative_path

ROOT = Path(__file__).resolve().parents[2]
USER_AGENT = "SIRAG-GeoLex/4.0 (https://github.com/ahmadibrahim4geo/SIRAG; mailto:sirag-research@example.org)"

ALLOWED_HTTPS_HOSTS = {
    "macrostrat.org",
    "api.openalex.org",
    "www.wikidata.org",
    "api.worldbank.org",
    "download.geonames.org",
    "pleiades.stoa.org",
    "atlantides.org",
    "www.geoboundaries.org",
    "github.com",
    "raw.githubusercontent.com",
}

DEFAULT_CACHE_DIR = Path(
    r"C:\Users\ahmad\.gemini\antigravity\brain\09cbe62d-092d-449a-a3bf-6f6cd950aca3\scratch\geolex_cache"
)


def assert_allowed_url(url: str, source_id: str | None = None) -> None:
    if source_id and source_id.strip().lower() in QUARANTINED_SOURCES:
        raise PermissionError(f"License quarantine blocks automated import from source_id='{source_id}'")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"Only HTTPS URLs are allowed for open-data import: {url}")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HTTPS_HOSTS:
        raise PermissionError(f"Host '{host}' is not in verified ALLOWED_HTTPS_HOSTS")


def parse_safe_xml(raw_xml: str | bytes) -> ET.Element:
    """XXE-safe XML parser rejecting DTD declarations and external entities."""
    text = raw_xml.decode("utf-8", errors="strict") if isinstance(raw_xml, bytes) else raw_xml
    upper = text.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        raise ValueError("XXE Security Block: XML DTD/ENTITY declarations are forbidden.")
    return ET.fromstring(text)


def sanitize_export_table(headers: list[str], rows: list[list[Any]]) -> list[list[str]]:
    return [[sanitize_csv_cell(c) for c in row] for row in rows]


def fetch_json_cached(
    url: str,
    cache_key: str,
    source_id: str,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    timeout: int = 30,
    offline_only: bool = False,
    max_attempts: int = 5,
) -> Any:
    assert_allowed_url(url, source_id=source_id)
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = validate_safe_relative_path(cache_key, cache_dir)
    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))
    if offline_only:
        raise FileNotFoundError(f"Offline mode and cache missing: {cache_file}")
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    last_err = None
    for attempt in range(max_attempts):
        try:
            time.sleep(0.85 if attempt == 0 else 1.5)
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
            data = json.loads(raw)
            cache_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return data
        except urllib.error.HTTPError as err:
            last_err = err
            if attempt + 1 < max_attempts:
                if err.code in (429, 503):
                    retry_after = float(err.headers.get("Retry-After") or (5.0 * (attempt + 1)))
                    time.sleep(min(retry_after, 30.0))
                else:
                    time.sleep(1.5 * (attempt + 1))
        except Exception as err:  # noqa: BLE001
            last_err = err
            if attempt + 1 < max_attempts:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed fetching {url}: {last_err}")


def fetch_macrostrat_bundle(cache_dir: Path = DEFAULT_CACHE_DIR, offline_only: bool = False) -> dict[str, Any]:
    """Fetch CC-BY-4.0 Macrostrat definitions: minerals, lithologies, environments, structures, econs, intervals."""
    endpoints = ["minerals", "lithologies", "environments", "structures", "econs", "intervals"]
    out: dict[str, Any] = {}
    for ep in endpoints:
        url = f"https://macrostrat.org/api/v2/defs/{ep}?all"
        payload = fetch_json_cached(url, f"macrostrat_{ep}.json", source_id="macrostrat", cache_dir=cache_dir, timeout=45, offline_only=offline_only)
        succ = payload.get("success", {})
        lic = str(succ.get("license", ""))
        if "CC-BY" not in lic.upper():
            raise ValueError(f"Macrostrat {ep} unexpected license: {lic}")
        out[ep] = succ.get("data", [])
    return out


# Subfield -> default primary_domain + optional domain_pack / geology_track
SUBFIELD_ROUTING: dict[str, tuple[str, str | None, str | None]] = {
    "1907": ("geology_earth_sciences", None, "G-02"),
    "1906": ("geology_earth_sciences", None, "G-11"),
    "1908": ("geology_earth_sciences", None, "G-10"),
    "1911": ("geology_earth_sciences", None, "G-06"),
    "1904": ("geomorphology_terrain", None, "G-13"),
    "1910": ("marine_coastal_geography", "DP-05", "G-13"),
    "1902": ("climate_arid_cryosphere", "DP-10", None),
    "1912": ("remote_sensing", None, None),
    "2312": ("hydrology_water_resources", None, "G-09"),
    "2306": ("climate_arid_cryosphere", "DP-10", None),
    "2309": ("biogeography_conservation", "DP-06", None),
    "2303": ("biogeography_conservation", "DP-06", None),
    "2302": ("biogeography_conservation", "DP-06", None),
    "2305": ("soils_environment_hazards", None, "G-12"),
    "2307": ("soils_environment_hazards", None, "G-12"),
    "2310": ("soils_environment_hazards", None, "G-12"),
    "1111": ("soils_environment_hazards", None, None),
    "1102": ("agricultural_rural_geography", "DP-04", None),
    "1104": ("marine_coastal_geography", "DP-05", None),
    "1107": ("biogeography_conservation", "DP-06", None),
    "3305": ("gis_spatial_analysis", None, None),
    "3322": ("urban_population_services", "DP-09", None),
    "3317": ("urban_population_services", "DP-09", None),
    "3313": ("transport_aviation_mobility", "DP-10", None),
    "3320": ("political_electoral_geography", "DP-02", None),
    "3312": ("political_electoral_geography", "DP-02", None),
    "3316": ("historical_cultural_regional", "DP-08", None),
    "3302": ("tourism_heritage_geography", "DP-07", None),
    "1202": ("historical_cultural_regional", "DP-08", None),
    "1409": ("tourism_heritage_geography", "DP-07", None),
    "2002": ("economic_industrial_energy", "DP-03", None),
    "2105": ("economic_industrial_energy", "DP-03", None),
    "2713": ("medical_health_geography", "DP-01", None),
    "2205": ("surveying_geodesy", None, "G-08"),
    "2212": ("marine_coastal_geography", "DP-05", "G-13"),
    "1707": ("remote_sensing", None, None),
    "1704": ("cartography_visualization", None, None),
    "2613": ("statistics_research_methods", None, None),
}

DOMAIN_SEARCH_QUERIES: list[tuple[str, str | None, str | None, str]] = [
    ("gis_spatial_analysis", None, None, "spatial"),
    ("gis_spatial_analysis", None, None, "gis"),
    ("remote_sensing", None, None, "remote sensing"),
    ("remote_sensing", None, None, "satellite"),
    ("cartography_visualization", None, None, "cartography"),
    ("surveying_geodesy", None, None, "geodesy"),
    ("crs_standards", None, None, "coordinate"),
    ("spatial_db_webgis", None, None, "database"),
    ("geocomputing_geoai", None, None, "geocomputation"),
    ("geology_earth_sciences", None, "G-01", "mineralogy"),
    ("geology_earth_sciences", None, "G-02", "petrology"),
    ("geology_earth_sciences", None, "G-03", "tectonics"),
    ("geology_earth_sciences", None, "G-04", "stratigraphy"),
    ("geology_earth_sciences", None, "G-05", "sediment"),
    ("geology_earth_sciences", None, "G-06", "fossil"),
    ("geology_earth_sciences", None, "G-07", "petroleum"),
    ("geology_earth_sciences", None, "G-08", "geotechnical"),
    ("geology_earth_sciences", None, "G-09", "aquifer"),
    ("geology_earth_sciences", None, "G-10", "seismic"),
    ("geology_earth_sciences", None, "G-11", "geochemistry"),
    ("geology_earth_sciences", None, "G-12", "earthquake"),
    ("geology_earth_sciences", None, "G-13", "quaternary"),
    ("geomorphology_terrain", None, None, "geomorphology"),
    ("climate_arid_cryosphere", "DP-10", None, "climate"),
    ("hydrology_water_resources", None, None, "hydrology"),
    ("soils_environment_hazards", None, None, "soil"),
    ("marine_coastal_geography", "DP-05", None, "oceanography"),
    ("biogeography_conservation", "DP-06", None, "biogeography"),
    ("urban_population_services", "DP-09", None, "urban"),
    ("economic_industrial_energy", "DP-03", None, "economic geography"),
    ("medical_health_geography", "DP-01", None, "epidemiology"),
    ("political_electoral_geography", "DP-02", None, "geopolitics"),
    ("agricultural_rural_geography", "DP-04", None, "agriculture"),
    ("transport_aviation_mobility", "DP-10", None, "transport"),
    ("tourism_heritage_geography", "DP-07", None, "tourism"),
    ("historical_cultural_regional", "DP-08", None, "geography"),
    ("statistics_research_methods", None, None, "geostatistics"),
]


def fetch_openalex_bundle(cache_dir: Path = DEFAULT_CACHE_DIR, offline_only: bool = False) -> dict[str, Any]:
    """Fetch CC0 OpenAlex topics & domain-targeted concepts (with Wikidata Q-IDs)."""
    subfield_ids = sorted(SUBFIELD_ROUTING.keys())
    topics: list[dict] = []
    # Batch subfields in groups of 8 using '|' filter
    for idx in range(0, len(subfield_ids), 8):
        chunk = "|".join(subfield_ids[idx : idx + 8])
        page = 1
        while True:
            url = (
                f"https://api.openalex.org/topics?filter=subfield.id:{chunk}"
                f"&per-page=200&page={page}"
                "&select=id,display_name,description,keywords,subfield,field,domain"
            )
            data = fetch_json_cached(
                url,
                f"openalex_topics_g{idx}_p{page}.json",
                source_id="openalex",
                cache_dir=cache_dir,
                timeout=35,
                offline_only=offline_only,
            )
            results = data.get("results", [])
            if not results:
                break
            topics.extend(results)
            total = int(data.get("meta", {}).get("count", 0))
            if page * 200 >= total or page >= 10:
                break
            page += 1

    concepts: list[dict] = []
    for dom, dp, gtrack, q in DOMAIN_SEARCH_QUERIES:
        q_enc = urllib.parse.quote(q)
        slug = re.sub(r"[^a-z0-9]+", "_", q.lower()).strip("_")
        url = (
            f"https://api.openalex.org/concepts?search={q_enc}&per-page=100"
            "&select=id,display_name,wikidata,level,description,works_count"
        )
        try:
            data = fetch_json_cached(
                url,
                f"openalex_concepts_{slug}.json",
                source_id="openalex",
                cache_dir=cache_dir,
                timeout=20,
                offline_only=offline_only,
                max_attempts=1,
            )
        except Exception as exc:  # noqa: BLE001
            # Graceful fallback when OpenAlex rate-limits secondary searches; topics remain cached.
            print(f"[importers] OpenAlex concept search skipped for '{q}': {exc}", flush=True)
            continue
        for item in data.get("results", []):
            item["_target_primary_domain"] = dom
            item["_target_domain_pack"] = dp
            item["_target_geology_track"] = gtrack
            concepts.append(item)

    return {"topics": topics, "concepts": concepts}


def fetch_wikidata_labels(qids: list[str], cache_dir: Path = DEFAULT_CACHE_DIR, offline_only: bool = False) -> dict[str, dict]:
    """Batch-fetch CC0 7-language labels & descriptions from Wikidata Action API."""
    clean_qids = sorted({q for q in qids if re.match(r"^Q\d+$", str(q or ""))})
    result: dict[str, dict] = {}
    langs = "ar|en|fr|es|de|ru|zh"
    for idx in range(0, len(clean_qids), 50):
        batch = clean_qids[idx : idx + 50]
        joined = "|".join(batch)
        url = (
            f"https://www.wikidata.org/w/api.php?action=wbgetentities"
            f"&ids={joined}&props=labels|descriptions&languages={langs}&format=json"
        )
        data = fetch_json_cached(
            url,
            f"wikidata_batch_{idx // 50:04d}.json",
            source_id="wikidata",
            cache_dir=cache_dir,
            timeout=35,
            offline_only=offline_only,
        )
        entities = data.get("entities", {})
        for qid, ent in entities.items():
            labels_raw = ent.get("labels", {})
            descs_raw = ent.get("descriptions", {})
            labels = {l: labels_raw[l]["value"] for l in ("ar", "en", "fr", "es", "de", "ru", "zh") if l in labels_raw}
            descs = {l: descs_raw[l]["value"] for l in ("ar", "en", "fr", "es", "de", "ru", "zh") if l in descs_raw}
            if labels:
                result[qid] = {"labels": labels, "descriptions": descs}
    return result


def fetch_worldbank_bilingual(cache_dir: Path = DEFAULT_CACHE_DIR, offline_only: bool = False, max_pages: int = 3) -> list[dict]:
    """Fetch CC-BY-4.0 World Bank indicators in English & Arabic aligned by indicator id."""
    by_id: dict[str, dict] = {}
    for lang in ("en", "ar"):
        for page in range(1, max_pages + 1):
            url = f"https://api.worldbank.org/v2/{lang}/indicator?format=json&per_page=800&page={page}&source=2"
            payload = fetch_json_cached(
                url,
                f"wb_indicators_{lang}_p{page}.json",
                source_id="worldbank-opendata",
                cache_dir=cache_dir,
                timeout=35,
                offline_only=offline_only,
            )
            rows = payload[1] if isinstance(payload, list) and len(payload) > 1 and isinstance(payload[1], list) else []
            for r in rows:
                iid = r.get("id")
                if not iid:
                    continue
                slot = by_id.setdefault(iid, {"id": iid, "topics": r.get("topics") or []})
                slot[f"name_{lang}"] = (r.get("name") or "").strip()
                slot[f"note_{lang}"] = (r.get("sourceNote") or "").strip()
    return [v for v in by_id.values() if v.get("name_en") and v.get("name_ar")]


if __name__ == "__main__":
    print("Fetching Macrostrat (CC-BY-4.0)...")
    m = fetch_macrostrat_bundle()
    print("Macrostrat:", {k: len(v) for k, v in m.items()})
    print("Fetching OpenAlex (CC0-1.0)...")
    oa = fetch_openalex_bundle()
    qids = [c["wikidata"].split("/")[-1] for c in oa["concepts"] if c.get("wikidata") and "/Q" in c["wikidata"]]
    print(f"OpenAlex: topics={len(oa['topics'])}, concepts={len(oa['concepts'])}, unique_qids={len(set(qids))}")
    print("Fetching Wikidata 7-lang labels (CC0-1.0)...")
    wd = fetch_wikidata_labels(qids)
    print(f"Wikidata enriched entities: {len(wd)}")
    print("Fetching World Bank EN+AR (CC-BY-4.0)...")
    wb = fetch_worldbank_bilingual()
    print(f"World Bank bilingual indicators: {len(wb)}")

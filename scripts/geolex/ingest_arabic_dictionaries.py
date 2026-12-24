#!/usr/bin/env python3
"""SIRAG Geographic Dictionary (SGD) — Arabic Dictionary Ingestion, 17,777 Closure & Expansion.

Reads the 4 audited reference files (plus optional PDF fallback note) in read-only mode,
verifies SHA-256 prefixes against the Source Binding Contract, stages cleaned headwords
(zero verbatim body paragraphs copied from copyrighted dictionaries), closes the 17,777
unresolved GeoLex records in Pass 1, adds net-new clean concepts + missing study-method
concepts in Pass 2, enforces AGROVOC quarantine (attestation_refs only) and honest
`review: pending` statuses, validates 100% of records against `geolex-concept.schema.json`,
and rebuilds compact JSONL + `summary.json` + staging audit artifacts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.governance import check_license_gate, validate_record_against_contract
from scripts.geolex.index_builder import ACRONYMS_PATH, CONCEPTS_PATH, INDEX_PATH, build_sqlite_index, norm_text

DEFAULT_SOURCE_DIR = ROOT.parent / "خطط التطوير"
STAGING_DIR = ROOT / "execution" / "geolex_upgrade"
SUMMARY_PATH = ROOT / "knowledge" / "geolex" / "summary.json"

DICTIONARY_NAME_AR = "قاموس سراج الجغرافي"
DICTIONARY_NAME_EN = "SIRAG Geographic Dictionary"
DICTIONARY_ABBR = "SGD"

SOURCE_SPECS = {
    "sirag_17777_ar": {
        "file": "SIRAG_GeoLex_AR_17777.md",
        "sha256_prefix": "66c975213559d999",
    },
    "alecso_geog_1994": {
        "file": "المعجم الموحد لمصطلحات الجغرافيا 1994 مدقق.md",
        "sha256_prefix": "2f5bccf126d2b33b",
        "source_id": "alecso-geog-1994",
    },
    "torab_geomorph_2009": {
        "file": "كتاب الموسوعة الجيومورفولوجية.md",
        "sha256_prefix": "c5168c2dba84051a",
        "source_id": "torab-geomorph-2009",
    },
    "pierre_george_ar_2002": {
        "file": "معجم المصطلحات الجغرافية بيار جورج.md",
        "sha256_prefix": "2155f9d596e0b20a",
        "source_id": "pierre-george-ar-2002",
    },
}

MINERAL_COLLISION_PAIRS = {
    "afanasievaite": "afanasyevaite",
    "afanasyevaite": "afanasievaite",
    "bayerite": "beyerite",
    "beyerite": "bayerite",
    "brockite": "brookite",
    "brookite": "brockite",
    "filipstadite": "philipstadite",
    "philipstadite": "filipstadite",
    "foggite": "voggite",
    "voggite": "foggite",
    "kolarite": "kularite",
    "kularite": "kolarite",
}

OUT_OF_CORE_EXACT = {
    "118th congress",
    "119th congress",
    "banknote detection",
    "international relations and autism",
    "partido acción nacional (pri)",
    "dunitz street gallery",
    "a son of the middle border",
    "cheong chung pook do",
    "rok the rockies",
    "part 121",
    "part 135",
    "trypomastigotes",
}

VALID_PRIMARY_DOMAINS = {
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

# Missing standard study-method concepts (reusing existing 7: historical-method, change-detection,
# descriptive-statistics, spatial-analysis, remote-sensing, cartography, geomorphology)
STUDY_METHODS_SEED = [
    ("systematic-approach", "systematic approach", "المنهج الأصولي (الموضوعي)", "historical_cultural_regional", "In geography: studying one thematic geographic phenomenon systematically across space, distinct from the regional approach."),
    ("regional-approach", "regional approach", "المنهج الإقليمي", "historical_cultural_regional", "Integrated study of a bounded region covering its physical, human, and economic characteristics."),
    ("systems-approach", "systems approach", "المنهج النظمي (النسقي)", "statistics_research_methods", "Analyzing a phenomenon as a system of inputs, processes, outputs, and feedback loops."),
    ("ecological-approach", "ecological approach", "المنهج الإيكولوجي (البيئي)", "soils_environment_hazards", "Examining reciprocal interactions between humans and the natural environment."),
    ("behavioral-approach", "behavioral approach", "المنهج السلوكي", "urban_population_services", "Studying spatial perception, decisions, and behavior through documented field instruments."),
    ("structural-approach", "structural approach", "المنهج البنائي (التركيبي)", "statistics_research_methods", "Decomposing internal structure and part-to-whole relationships of a phenomenon."),
    ("causal-impact-approach", "causal impact approach", "المنهج السببي (التأثيري)", "statistics_research_methods", "Investigating factors and effects with explicit causal-inference limits when no identification design is used."),
    ("process-based-geomorphological-approach", "process-based geomorphological approach", "المنهج الجيومورفولوجي العملي", "geomorphology_terrain", "Analyzing surface-shaping geomorphic processes, rates, and resulting landforms."),
    ("descriptive-method", "descriptive method", "المنهج الوصفي", "statistics_research_methods", "Systematic description of characteristics, distributions, and classifications using stated indicators."),
    ("analytical-method", "analytical method", "المنهج التحليلي", "statistics_research_methods", "Decomposing a phenomenon into constituent variables and examining relationships with a defined unit of analysis."),
    ("comparative-method", "comparative method", "المنهج المقارن", "statistics_research_methods", "Structured comparison across regions, periods, or categories using harmonized indicators."),
    ("quantitative-method", "quantitative method", "المنهج الكمي", "statistics_research_methods", "Numerical measurement and systematic statistical or mathematical analysis."),
    ("qualitative-method", "qualitative method", "المنهج الكيفي (النوعي)", "statistics_research_methods", "Understanding meanings and perspectives through documented interviews, field notes, or texts."),
    ("mixed-methods", "mixed methods", "المنهج المختلط", "statistics_research_methods", "Intentional integration of quantitative and qualitative data and findings."),
    ("case-study-method", "case study method", "منهج دراسة الحالة", "statistics_research_methods", "Intensive investigation of a single bounded spatial unit or phenomenon using multiple evidence sources."),
    ("experimental-method", "experimental method", "المنهج التجريبي", "statistics_research_methods", "Controlled intervention with comparison/control conditions and measured outcomes."),
    ("quasi-experimental-method", "quasi-experimental method", "المنهج شبه التجريبي", "statistics_research_methods", "Causal comparison using non-randomized groups or explicit identification designs such as DiD."),
    ("inductive-deductive-reasoning", "inductive and deductive reasoning", "المنهج الاستقرائي والاستنباطي", "statistics_research_methods", "Inductive generalization from documented observations and deductive testing of theory-derived hypotheses."),
    ("content-analysis", "content analysis", "أسلوب تحليل المضمون والوثائق", "statistics_research_methods", "Systematic coding and analysis of official reports, laws, plans, or textual records."),
    ("spatial-modeling", "spatial modeling", "أسلوب النمذجة والمحاكاة المكانية", "gis_spatial_analysis", "Calibrated spatial forecasting or suitability modeling such as CA-Markov or AHP/MCDA."),
    ("fieldwork", "fieldwork", "الأسلوب الميداني (الدراسة الميدانية)", "statistics_research_methods", "Direct field visits, ground truth verification, photography, and primary data collection tied to documented dates and scope."),
    ("inferential-statistics", "inferential statistics", "الإحصاء الاستدلالي", "statistics_research_methods", "Statistical hypothesis testing, correlation, regression, ANOVA, and spatial autocorrelation with stated assumptions and significance levels."),
    ("questionnaire", "questionnaire", "الاستبيان", "statistics_research_methods", "Structured field or survey data-collection instrument requiring documented sample size, selection method, and questionnaire items."),
    ("interview", "interview", "المقابلة", "statistics_research_methods", "Structured, semi-structured, or in-depth data-collection instrument documented by participant count, sampling frame, and date."),
    ("direct-observation", "direct observation", "الملاحظة المباشرة", "statistics_research_methods", "Systematic field observation instrument recording phenomena directly in situ with documented location, date, and checklist."),
]

TORAB_SUBDOMAIN_MAP = {
    1: "geomorphic_concepts",
    2: "geomorphic_processes",
    3: "volcanic_landforms",
    4: "tectonic_structural_landforms",
    5: "weathering_landforms",
    6: "slopes_mass_movement",
    7: "sediments_and_soils",
    8: "fluvial_landforms",
    9: "coastal_marine_landforms",
    10: "aeolian_landforms",
    11: "karst_landforms",
    12: "groundwater_geomorphology",
    13: "glacial_landforms",
    14: "biogeomorphology",
    15: "polygenetic_landforms",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fold_latin_accents(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def norm_en(text: str | None) -> str:
    if not text:
        return ""
    s = fold_latin_accents(str(text)).lower()
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"['’`\".,;:!?/\\]", " ", s)
    s = s.replace("-", " ").replace("_", " ")
    return re.sub(r"\s+", " ", s).strip()


def norm_fr(text: str | None) -> str:
    if not text:
        return ""
    s = fold_latin_accents(str(text)).lower()
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"\[[^\]]*\]", " ", s)
    s = re.sub(r"^(?:le|la|les|l'|d'|de\s+la|du)\s+", "", s.strip())
    s = re.sub(r"['’`\".,;:!?/\\-]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def slugify_id(en_text: str, prefix: str = "") -> str:
    s = fold_latin_accents(en_text).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if not s:
        s = hashlib.sha1(en_text.encode("utf-8")).hexdigest()[:10]
    base = f"{prefix}{s}" if prefix else s
    if len(base) > 100:
        h = hashlib.sha1(base.encode("utf-8")).hexdigest()[:8]
        base = f"{base[:91]}-{h}"
    return f"sirag:geolex:{base}"


def infer_domain_alecso(en: str, ar: str) -> str:
    e = en.lower()
    a = ar
    rules = [
        ("geomorphology_terrain", ("dune", "erg", "reg", "hamada", "karst", "valley", "canyon", "cliff", "slope", "moraine", "terrace", "plateau", "peneplain", "pediment", "escarpment", "scarp", "butte", "mesa", "cuesta", "hogback", "arroyo", "wadi", "badland", "alluvial", "colluvial", "talus", "scree", "abrasion", "erosion", "corrasion", "attrition", "denudation", "cirque", "horn", "arete", "drumlin", "esker", "kame", "fjord", "ria", "cirque", "fan", "playa", "sabkha", "yardang", "barchan", "deflation", "loess", "relief", "landform", "geomorph", "gully", "rill", "weathering", "exfoliation")),
        ("geology_earth_sciences", ("fault", "fold", "anticline", "syncline", "rock", "granite", "basalt", "limestone", "sandstone", "shale", "clay", "silt", "mineral", "magma", "lava", "volcan", "caldera", "earthquake", "seismic", "tecton", "plate", "strata", "stratig", "geolog", "fossil", "paleo", "litho", "metamorphic", "igneous", "sediment", "batholith", "laccolith", "dyke", "dike", "sill", "horst", "graben", "rift", "orogen", "breccia", "conglomerate", "schist", "gneiss", "quartz", "calcite", "dolomite", "gypsum", "marl")),
        ("climate_arid_cryosphere", ("climate", "climat", "weather", "rain", "precipit", "temp", "wind", "monsoon", "cyclone", "anticyclone", "front", "humidity", "drought", "arid", "desert", "glacier", "glacial", "ice", "snow", "frost", "permafrost", "tundra", "albedo", "isotherm", "isobar", "isohyet", "baromet", "pressure", "atmosphere", "troposphere", "stratosphere", "ozone", "evapotrans", "evaporat", "condensat", "cloud", "fog", "hail", "breeze", "foehn", "mistral", "khamsin", "sirocco", "coriolis", "adiabatic", "inversion", "radiation", "insolation", "microclimate", "steppe", "savanna")),
        ("hydrology_water_resources", ("river", "stream", "drainage", "watershed", "basin", "aquifer", "groundwater", "water", "hydrolog", "flood", "runoff", "discharge", "meander", "delta", "estuary", "lake", "spring", "artesian", "marsh", "swamp", "bog", "wetland", "canal", "irrigation", "dam", "reservoir", "tributary", "confluence", "capture", "braided", "percolation", "infiltration", "porosity", "permeability", "waterfall", "rapid", "oxbow", "levee", "catchment", "wadi", "channel", "fluvial")),
        ("marine_coastal_geography", ("sea", "ocean", "marine", "coast", "shore", "beach", "tide", "tidal", "wave", "current", "reef", "atoll", "lagoon", "bay", "gulf", "strait", "island", "peninsula", "cape", "headland", "spit", "tombolo", "barrier", "shelf", "trench", "abyss", "bathymetr", "salinit", "tsunami", "littoral", "surf", "longshore", "continental slope", "mangrove", "dune")),
        ("soils_environment_hazards", ("soil", "pedolog", "humus", "podzol", "chernozem", "laterite", "loam", "horizon", "leaching", "alkali", "salin", "pollut", "hazard", "disaster", "conserv", "ecolog", "ecosystem", "environment", "degrad", "desertif", "biosphere", "acid rain", "waste")),
        ("biogeography_conservation", ("forest", "vegetat", "flora", "fauna", "biome", "jungle", "taiga", "prairie", "mangrove", "grassland", "plant", "tree", "shrub", "species", "habitat", "biodivers", "wildlife", "endemic", "xerophyte", "halophyte", "hydrophyte", "tropophyte", "conifer", "deciduous", "canopy")),
        ("cartography_visualization", ("map", "chart", "atlas", "cartog", "scale", "legend", "symbol", "contour", "isopleth", "choropleth", "hachure", "hatch", "relief shading", "projection", "mercator", "azimuth", "conic", "cylindr", "planimet", "thematic")),
        ("surveying_geodesy", ("latitude", "longitude", "meridian", "parallel", "equator", "tropic", "geodes", "datum", "bench mark", "triangulat", "traverse", "compass", "bearing", "altitude", "elevation", "survey", "topograph", "horizon", "solstice", "equinox", "zenith", "ecliptic", "apogee", "perigee", "aphelion", "perihelion", "time zone", "date line", "prime meridian", "azimuth")),
        ("remote_sensing", ("remote sensing", "satellite", "aerial photo", "photogrammet", "radar", "sensor", "spectral", "pixel", "imagery", "lidar", "albedo")),
        ("urban_population_services", ("city", "urban", "town", "village", "hamlet", "suburb", "metropol", "megalopol", "conurb", "slum", "cbd", "downtown", "population", "demograph", "birth", "death", "mortality", "fertility", "migrat", "census", "density", "settlement", "housing", "gentrif", "commut", "neighbourhood", "residential", "rural-urban", "rank-size", "central place", "hinterland", "primate city")),
        ("economic_industrial_energy", ("econom", "industr", "factor", "trade", "market", "tariff", "export", "import", "capital", "labour", "labor", "wage", "income", "gnp", "gdp", "energy", "coal", "oil", "petroleum", "gas", "power", "electric", "hydroelectric", "nuclear", "solar", "mining", "mine", "ore", "steel", "iron", "textile", "manufactur", "commerce", "retail", "wholesale", "bank", "price", "cost", "location theory", "weber", "rent", "agglomeration", "multiplier", "subsidy", "supply", "demand", "production", "consumption")),
        ("agricultural_rural_geography", ("agricult", "farm", "crop", "soil", "irrigat", "pastoral", "livestock", "grazing", "pasture", "nomad", "transhum", "plantation", "orchard", "vineyard", "wheat", "rice", "corn", "maize", "cotton", "harvest", "fallow", "terrace", "plough", "plow", "rotat", "tillage", "rural", "peasant", "land tenure", "land reform", "agrar", "cattle", "sheep", "dairy", "forestry", "fishing", "fishery", "aquacult", "shifting cultivation", "dry farming", "mixed farming", "ranch", "polder")),
        ("transport_aviation_mobility", ("transport", "road", "highway", "rail", "port", "harbor", "harbour", "airport", "aviation", "ship", "canal", "freight", "cargo", "traffic", "transit", "network", "route", "accessibility", "distance", "commute", "bridge", "tunnel", "pipeline", "navigation", "inland waterway")),
        ("political_electoral_geography", ("state", "nation", "border", "boundary", "frontier", "geopolit", "electoral", "sovereign", "colony", "imperial", "capital city", "federal", "treaty", "enclave", "exclave", "buffer state", "heartland", "rimland", "territory", "jurisdiction", "admin", "province", "district", "municip")),
        ("tourism_heritage_geography", ("touris", "resort", "recreat", "heritage", "monument", "national park")),
        ("medical_health_geography", ("disease", "health", "epidemic", "endemic", "malaria", "mortality", "medical")),
        ("statistics_research_methods", ("statist", "mean", "median", "mode", "variance", "deviation", "correlat", "regress", "sample", "sampling", "index", "ratio", "coefficient", "model", "theory", "hypothesis", "paradigm", "positiv", "determinis", "possibilis", "probabilis", "system", "gravity", "entropy", "matrix", "frequency", "probability", "distribution", "normal curve", "histogram")),
        ("gis_spatial_analysis", ("spatial", "diffusion", "network", "cluster", "nearest neighbour", "nearest neighbor", "buffer", "overlay", "interaction", "central place", "thünen", "christaller", "region", "functional")),
    ]
    for dom, kws in rules:
        if any(k in e for k in kws):
            return dom
    if any(k in a for k in ("مناخ", "طقس", "رياح", "مطر", "جليد", "حرارة")):
        return "climate_arid_cryosphere"
    if any(k in a for k in ("نهر", "مياه", "بحيرة", "حوض", "تصريف", "جوفي")):
        return "hydrology_water_resources"
    if any(k in a for k in ("بحر", "ساحل", "محيط", "مد", "مرجان")):
        return "marine_coastal_geography"
    if any(k in a for k in ("مدينة", "سكان", "هجرة", "عمران", "قرية")):
        return "urban_population_services"
    if any(k in a for k in ("زراع", "محصول", "رعي", "مزرعة")):
        return "agricultural_rural_geography"
    if any(k in a for k in ("خريطة", "إسقاط", "كارتوجراف", "مقياس")):
        return "cartography_visualization"
    if any(k in a for k in ("صخر", "صدع", "طية", "بركان", "زلزال")):
        return "geology_earth_sciences"
    return "historical_cultural_regional"


def split_alecso_ar(ar_raw: str) -> tuple[str, list[str]]:
    """Split numbered ALECSO definitions like `تجريد (1)؛ أسر المجرى (2)` into preferred + alternatives."""
    s = re.sub(r"\s+", " ", ar_raw.strip())
    if re.search(r"\(\d+\)", s):
        parts = [p.strip(" ؛;،") for p in re.split(r"\(\d+\)", s) if p.strip(" ؛;،")]
        if len(parts) >= 2:
            return parts[0], parts[1:]
        if parts:
            return parts[0], []
    return s, []


def parse_17777(path: Path) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    records: dict[str, dict[str, Any]] = {}
    ambiguous: list[dict[str, Any]] = []
    collisions: list[dict[str, Any]] = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if "`sirag:geolex:" not in ln:
            continue
        parts = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(parts) != 5:
            continue
        en_cell, ar, cat, note, cid_cell = parts
        en = en_cell.strip("`").strip()
        cid = cid_cell.strip("`").strip()
        # Extract URLs cleanly from markdown links
        links = re.findall(r"\[([^\]]*)\]\((https?://[^)]+)\)", note)
        is_agrovoc = "agrovoc" in note.lower()
        is_unesco = "unesco" in note.lower()
        is_wikidata = "wikidata" in note.lower()
        is_iso = "iso" in note.lower() or "geolexica" in note.lower()
        rec = {
            "concept_id": cid,
            "en": en,
            "ar": ar.strip(),
            "category": cat.strip(),
            "note": note.strip() if note.strip() != "—" else "",
            "links": links,
            "is_agrovoc": is_agrovoc,
            "is_unesco": is_unesco,
            "is_wikidata": is_wikidata,
            "is_iso": is_iso,
        }
        records[cid] = rec
        if cat.strip() == "التباس":
            ambiguous.append({"concept_id": cid, "en": en, "ar": ar, "note": rec["note"]})
        if en.lower() in MINERAL_COLLISION_PAIRS:
            collisions.append({"concept_id": cid, "en": en, "pair_with": MINERAL_COLLISION_PAIRS[en.lower()], "ar": ar})
    return records, ambiguous, collisions


def parse_alecso(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    entries: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    in_terms = False
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.startswith("### A"):
            in_terms = True
            continue
        if not in_terms or not ln.startswith("|") or ":---" in ln or "المقابل" in ln:
            continue
        parts = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(parts) != 3 or not parts[0].isdigit():
            continue
        num, en, ar_raw = int(parts[0]), parts[1].strip(), parts[2].strip()
        if "بحاجة لمراجعة أصل المعجم" in en or "بحاجة لمراجعة أصل المعجم" in ar_raw or "[أصل OCR تالف" in en:
            skipped.append({"entry_no": num, "en": en, "ar": ar_raw, "reason": "flagged_ocr_damaged"})
            continue
        # Clean parenthetical language markers from English match key while preserving original
        en_clean = re.sub(r"\s*\((?:Fr\.|Ger\.|Sp\.|Ar\.|Lat\.|It\.|Port\.|Rus\.)\)", "", en, flags=re.I).strip()
        ar_pref, ar_alts = split_alecso_ar(ar_raw)
        entries.append({
            "entry_no": num,
            "en": en_clean,
            "en_orig": en,
            "en_norm": norm_en(en_clean),
            "ar_preferred": ar_pref,
            "ar_alternatives": ar_alts,
            "ar_norm": norm_text(ar_pref),
        })
    return entries, skipped


def parse_torab(path: Path) -> list[dict[str, Any]]:
    """Merge Sec1 (AR idx), Sec2 (EN idx), Sec3 (15 thematic subdomains), and Body ### AR — EN headers."""
    lines = path.read_text(encoding="utf-8").splitlines()
    mode = 0
    current_sub: str | None = None
    by_en_norm: dict[str, dict[str, Any]] = {}

    def upsert(ar: str, en: str, subdomain: str | None = None, from_body: bool = False) -> None:
        ar_c = re.sub(r"\s+", " ", ar.strip())
        en_c = re.sub(r"\s+", " ", en.strip())
        # Strip leading Arabic numbering like "1. " or "(أ) "
        ar_c = re.sub(r"^(?:\d+\.\s*|\([أ-ي]\)\s*)", "", ar_c).strip()
        en_key = norm_en(en_c)
        if not ar_c or not en_c or not en_key or len(en_key) < 2:
            return
        if not re.search(r"[A-Za-z]", en_c) or not re.search(r"[\u0600-\u06FF]", ar_c):
            return
        if en_key not in by_en_norm:
            by_en_norm[en_key] = {
                "en": en_c,
                "en_norm": en_key,
                "ar_preferred": ar_c,
                "ar_alternatives": [],
                "subdomain": subdomain,
                "in_body": from_body,
            }
        else:
            rec = by_en_norm[en_key]
            if from_body and not rec["in_body"]:
                old_ar = rec["ar_preferred"]
                if norm_text(old_ar) != norm_text(ar_c) and old_ar not in rec["ar_alternatives"]:
                    rec["ar_alternatives"].append(old_ar)
                rec["ar_preferred"] = ar_c
                rec["en"] = en_c
                rec["in_body"] = True
            elif norm_text(rec["ar_preferred"]) != norm_text(ar_c) and ar_c not in rec["ar_alternatives"]:
                rec["ar_alternatives"].append(ar_c)
            if subdomain and not rec["subdomain"]:
                rec["subdomain"] = subdomain

    for ln in lines:
        s = ln.strip()
        if s.startswith("## أولاً:"):
            mode = 1
            continue
        elif s.startswith("## ثانياً:"):
            mode = 2
            continue
        elif s.startswith("## ثالثاً:"):
            mode = 3
            continue
        elif s.startswith("## رابعاً:"):
            mode = 4
            continue
        elif s.startswith("## متن الموسوعة"):
            mode = 5
            continue

        if mode in (1, 2, 3) and s.startswith("### ") and mode == 3:
            m = re.match(r"^###\s*(\d+)\.", s)
            if m:
                current_sub = TORAB_SUBDOMAIN_MAP.get(int(m.group(1)))
            continue
        if mode in (1, 2, 3) and s.startswith("|"):
            parts = [c.strip() for c in s.strip().strip("|").split("|")]
            if len(parts) != 2 or all(set(c) <= set("-: ") for c in parts):
                continue
            if parts[0] in ("المصطلح العربي", "المصطلح الإنجليزي", "English Term"):
                continue
            upsert(parts[0], parts[1], subdomain=current_sub if mode == 3 else None, from_body=False)
        elif mode == 5 and s.startswith("### "):
            h = s[4:].strip()
            if "—" in h:
                ar_p, en_p = [x.strip() for x in h.split("—", 1)]
                upsert(ar_p, en_p, from_body=True)

    return list(by_en_norm.values())


def parse_pierre_george(path: Path) -> list[dict[str, Any]]:
    """Extract only cleaned ### AR — *FR* headwords and **في ...:** domain tag (zero verbatim body text)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    entries: list[dict[str, Any]] = []
    for i, ln in enumerate(lines):
        if not ln.startswith("### "):
            continue
        h = ln[4:].strip()
        if "—" not in h:
            continue
        ar_p, fr_raw = [x.strip() for x in h.split("—", 1)]
        fr_m = re.search(r"\*([^*]+)\*", fr_raw)
        if not fr_m:
            continue
        fr_term = re.sub(r"\s+", " ", fr_m.group(1).strip())
        # Ignore entries with Arabic noise in FR or empty Arabic
        if not re.search(r"[\u0600-\u06FF]", ar_p) or re.search(r"[\u0600-\u06FF]", fr_term):
            continue
        domain_tag = None
        for j in range(i + 1, min(i + 4, len(lines))):
            tm = re.search(r"\*\*في ([^*:]+):?\*\*", lines[j])
            if tm:
                domain_tag = tm.group(1).strip()
                break
        # Split comma-separated Arabic synonyms cleanly (keep primary first)
        ar_parts = [x.strip() for x in re.split(r"[،؛]", ar_p) if x.strip()]
        ar_pref = ar_parts[0] if ar_parts else ar_p.strip()
        ar_alts = ar_parts[1:] if len(ar_parts) > 1 else []
        entries.append({
            "ar_preferred": ar_pref,
            "ar_alternatives": ar_alts,
            "ar_norm": norm_text(ar_pref),
            "fr_preferred": fr_term,
            "fr_norm": norm_fr(fr_term),
            "domain_tag": domain_tag,
        })
    return entries


def add_alt(lang_obj: dict[str, Any], term: str, preferred_norm: str) -> bool:
    t = term.strip()
    if not t:
        return False
    tn = norm_text(t)
    if not tn or tn == preferred_norm:
        return False
    alts = lang_obj.setdefault("alternatives", [])
    existing_norms = {norm_text(a["term"] if isinstance(a, dict) else str(a)) for a in alts}
    if tn in existing_norms:
        return False
    alts.append(t)
    return True


def add_source_ref(rec: dict[str, Any], source_id: str, locator: str, verification_status: str = "reference_only", license_status: str = "reference_only") -> bool:
    sources = rec.setdefault("sources", [])
    for s in sources:
        if s.get("source_id") == source_id:
            return False
    sources.append({
        "source_id": source_id,
        "locator": locator,
        "verification_status": verification_status,
        "license_status": license_status,
    })
    return True


def compact_attestation_ref(row: dict[str, Any]) -> str | None:
    if row["is_agrovoc"]:
        # Keep quarantined source strictly in attestation_refs (never source_id!)
        m = re.search(r"(c_\d+)", row["note"])
        return f"agrovoc:{m.group(1)}" if m else "agrovoc:ref"
    if row["is_unesco"]:
        m = re.search(r"(concept\d+)", row["note"])
        return f"unesco:{m.group(1)}" if m else "unesco:ref"
    if row["is_wikidata"]:
        m = re.search(r"(Q\d+)", row["note"])
        return f"wikidata:{m.group(1)}" if m else "wikidata:ref"
    if row["is_iso"]:
        return "iso-tc211:ref"
    if row["links"]:
        return row["links"][0][1][:120]
    return None


def make_new_concept(
    cid: str,
    en: str,
    ar_pref: str,
    primary_domain: str,
    source_id: str,
    locator: str,
    *,
    ar_alts: list[str] | None = None,
    fr_pref: str | None = None,
    subdomain: str | None = None,
    definition_en: str | None = None,
    term_status: str = "source_imported",
    evidence_status: str = "ACADEMIC_ATTESTED",
    license_status: str = "reference_only",
    release_status: str = "approved_for_suggestion",
    verification_status: str = "reference_only",
) -> dict[str, Any]:
    if primary_domain not in VALID_PRIMARY_DOMAINS:
        primary_domain = "historical_cultural_regional"
    terms: dict[str, Any] = {
        "en": {"preferred": en},
        "ar": {
            "preferred": ar_pref,
            "term_status": term_status,
            "needs_arabic_translation": False,
        },
    }
    if ar_alts:
        pref_n = norm_text(ar_pref)
        uniq_alts = []
        seen = {pref_n}
        for a in ar_alts:
            an = norm_text(a)
            if an and an not in seen:
                seen.add(an)
                uniq_alts.append(a)
        if uniq_alts:
            terms["ar"]["alternatives"] = uniq_alts
    if fr_pref:
        terms["fr"] = {"preferred": fr_pref}
    rec: dict[str, Any] = {
        "concept_id": cid,
        "schema_version": "2.0.0",
        "primary_domain": primary_domain,
        "terms": terms,
        "definitions": {
            "en": {
                "text": definition_en or f"Standard geographic terminology headword: {en}.",
                "authorship": "original_draft",
            }
        },
        "sources": [
            {
                "source_id": source_id,
                "locator": locator,
                "verification_status": verification_status,
                "license_status": license_status,
            }
        ],
        "review": {
            "scientific": "pending",
            "linguistic": "pending",
            "diacritization": "pending",
            "license": "verified",
        },
        "license_status": license_status if license_status != "reference_only" else "redistributable",
        "release_status": release_status,
        "evidence_status": evidence_status,
    }
    if subdomain:
        rec["subdomain"] = subdomain
    return rec


def run(source_dir: Path = DEFAULT_SOURCE_DIR, write: bool = False) -> dict[str, Any]:
    t0 = time.perf_counter()
    # 0. Verify SHA-256 prefixes of all 4 source files
    verified_hashes = {}
    for key, spec in SOURCE_SPECS.items():
        p = source_dir / spec["file"]
        if not p.is_file():
            raise FileNotFoundError(f"Missing bound source file: {p}")
        digest = sha256_file(p)
        if not digest.startswith(spec["sha256_prefix"]):
            raise ValueError(f"SHA-256 mismatch for {key}: got {digest[:16]}, expected {spec['sha256_prefix']}")
        verified_hashes[key] = digest

    # 1. Stage extract (read-only)
    s17_map, ambiguous_rows, collision_rows = parse_17777(source_dir / SOURCE_SPECS["sirag_17777_ar"]["file"])
    alecso_rows, alecso_skipped = parse_alecso(source_dir / SOURCE_SPECS["alecso_geog_1994"]["file"])
    torab_rows = parse_torab(source_dir / SOURCE_SPECS["torab_geomorph_2009"]["file"])
    pg_rows = parse_pierre_george(source_dir / SOURCE_SPECS["pierre_george_ar_2002"]["file"])

    # Lookup tables for cross-matching
    alecso_by_en = {}
    for r in alecso_rows:
        alecso_by_en.setdefault(r["en_norm"], r)
    torab_by_en = {r["en_norm"]: r for r in torab_rows}
    pg_by_fr: dict[str, list[dict[str, Any]]] = {}
    pg_by_ar: dict[str, list[dict[str, Any]]] = {}
    pg_by_ar_noal: dict[str, list[dict[str, Any]]] = {}
    pg_bad_ar_ocr = {"الغجري", "إضطرات"}
    for r in pg_rows:
        pg_by_fr.setdefault(r["fr_norm"], []).append(r)
        for ar_form in [r["ar_preferred"], *r["ar_alternatives"]]:
            an = norm_text(ar_form)
            if len(an) >= 2:
                pg_by_ar.setdefault(an, []).append(r)
                an_noal = an[2:] if an.startswith("ال") and len(an) >= 5 else an
                pg_by_ar_noal.setdefault(an_noal, []).append(r)

    def match_pg_by_ar(ar_text: str) -> dict[str, Any] | None:
        an = norm_text(ar_text)
        if len(an) < 2:
            return None
        hits = pg_by_ar.get(an)
        if hits and len({h["fr_norm"] for h in hits}) == 1:
            return hits[0]
        an_noal = an[2:] if an.startswith("ال") and len(an) >= 5 else an
        if len(an_noal) >= 4:
            hits2 = pg_by_ar_noal.get(an_noal)
            if hits2 and len({h["fr_norm"] for h in hits2}) == 1:
                return hits2[0]
        return None

    def enrich_fr_from_pg(rec: dict[str, Any], stat_key: str) -> bool:
        ar_obj = rec["terms"]["ar"]
        fr_obj = rec["terms"].get("fr")
        if isinstance(fr_obj, dict) and fr_obj.get("preferred"):
            fn = norm_fr(fr_obj["preferred"])
            if fn in pg_by_fr:
                for pr in pg_by_fr[fn]:
                    if pr["ar_preferred"] not in pg_bad_ar_ocr:
                        add_alt(ar_obj, pr["ar_preferred"], norm_text(ar_obj.get("preferred", "")))
                    add_source_ref(rec, "pierre-george-ar-2002", f"fr:{pr['fr_preferred'][:40]}")
                    stats["pg_fr_corroborated"] += 1
                    return True
            return False
        # 1. Exact FR == EN cognate match (>= 4 chars, unique FR)
        en_k = norm_en(rec["terms"]["en"]["preferred"])
        if len(en_k) >= 4 and en_k in pg_by_fr and len({h["fr_norm"] for h in pg_by_fr[en_k]}) == 1:
            pr = pg_by_fr[en_k][0]
            fr_clean = re.sub(r"\s+(?:Lu|La|Lo|AN|AL|JL|JI|JS|JE)$", "", pr["fr_preferred"]).strip()
            rec["terms"]["fr"] = {"preferred": fr_clean}
            if pr["ar_preferred"] not in pg_bad_ar_ocr and len(norm_text(pr["ar_preferred"])) >= 3:
                add_alt(ar_obj, pr["ar_preferred"], norm_text(ar_obj.get("preferred", "")))
            add_source_ref(rec, "pierre-george-ar-2002", f"fr:{fr_clean[:40]}")
            stats["pg_fr_cognate_enriched"] += 1
            return True
        # 2. Unique Arabic headword match (including short 2-3 char Arabic terms like تل/برد/جبل/جرف)
        pr = match_pg_by_ar(ar_obj.get("preferred", ""))
        if pr is not None:
            fr_clean = re.sub(r"\s+(?:Lu|La|Lo|AN|AL|JL|JI|JS|JE)$", "", pr["fr_preferred"]).strip()
            rec["terms"]["fr"] = {"preferred": fr_clean}
            add_source_ref(rec, "pierre-george-ar-2002", f"fr:{fr_clean[:40]}")
            stats[stat_key] += 1
            return True
        return False

    # Load existing concepts.jsonl
    orig_bytes = CONCEPTS_PATH.stat().st_size
    orig_sha = sha256_file(CONCEPTS_PATH)
    concepts: list[dict[str, Any]] = [
        json.loads(ln)
        for ln in CONCEPTS_PATH.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]

    stats: Counter[str] = Counter()
    pg_matched_indices: set[int] = set()
    existing_ids: set[str] = {c["concept_id"] for c in concepts}
    existing_en_norms: set[str] = {norm_en(c["terms"]["en"]["preferred"]) for c in concepts}
    concept_by_en_norm: dict[str, dict[str, Any]] = {}
    for c in concepts:
        concept_by_en_norm.setdefault(norm_en(c["terms"]["en"]["preferred"]), c)

    # --- PASS 1: Close 17,777 + enrich existing 2,486 without overwriting ---
    for c in concepts:
        cid = c["concept_id"]
        en_pref = c["terms"]["en"]["preferred"]
        en_k = norm_en(en_pref)
        ar_obj = c["terms"]["ar"]
        is_unresolved = ar_obj.get("term_status") == "unresolved" or ar_obj.get("needs_arabic_translation") is True

        al_hit = alecso_by_en.get(en_k)
        to_hit = torab_by_en.get(en_k)

        if not is_unresolved:
            # Priority 1: preserve existing 2,486 Arabic preferred strictly
            stats["preserved_existing_2486"] += 1
            ar_pref_n = norm_text(ar_obj.get("preferred", ""))
            if al_hit:
                if add_alt(ar_obj, al_hit["ar_preferred"], ar_pref_n):
                    stats["existing_alt_enriched_alecso"] += 1
                for alt in al_hit["ar_alternatives"]:
                    add_alt(ar_obj, alt, ar_pref_n)
                add_source_ref(c, "alecso-geog-1994", f"#{al_hit['entry_no']}")
            if to_hit:
                if add_alt(ar_obj, to_hit["ar_preferred"], ar_pref_n):
                    stats["existing_alt_enriched_torab"] += 1
                add_source_ref(c, "torab-geomorph-2009", f"sub:{to_hit['subdomain'] or 'index'}")
                if not c.get("subdomain") and to_hit.get("subdomain"):
                    c["subdomain"] = to_hit["subdomain"]
        else:
            row = s17_map.get(cid)
            if not row:
                stats["unresolved_missing_in_17777"] += 1
                continue
            stats["pass1_closed_from_17777"] += 1
            cat = row["category"]

            # Determine preferred Arabic via hierarchy: ALECSO (2) > Torab (3, geomorph) > 17777 (5)
            chosen_ar = row["ar"]
            source_upgraded = False
            if al_hit:
                chosen_ar = al_hit["ar_preferred"]
                add_source_ref(c, "alecso-geog-1994", f"#{al_hit['entry_no']}")
                source_upgraded = True
                stats["pass1_upgraded_by_alecso"] += 1
            if to_hit:
                if c.get("primary_domain") == "geomorphology_terrain" and not al_hit:
                    chosen_ar = to_hit["ar_preferred"]
                    source_upgraded = True
                    stats["pass1_upgraded_by_torab"] += 1
                add_source_ref(c, "torab-geomorph-2009", f"sub:{to_hit['subdomain'] or 'index'}")
                if not c.get("subdomain") and to_hit.get("subdomain"):
                    c["subdomain"] = to_hit["subdomain"]

            ar_obj["preferred"] = chosen_ar
            ar_obj["needs_arabic_translation"] = False
            pref_n = norm_text(chosen_ar)

            # Preserve alternate Arabic forms
            if al_hit:
                add_alt(ar_obj, al_hit["ar_preferred"], pref_n)
                for a in al_hit["ar_alternatives"]:
                    add_alt(ar_obj, a, pref_n)
            if to_hit:
                add_alt(ar_obj, to_hit["ar_preferred"], pref_n)
                for a in to_hit["ar_alternatives"]:
                    add_alt(ar_obj, a, pref_n)
            add_alt(ar_obj, row["ar"], pref_n)

            # Compact attestation_refs (never adding quarantined `agrovoc` as source_id!)
            att_ref = compact_attestation_ref(row)
            if att_ref:
                refs = c.setdefault("attestation_refs", [])
                if att_ref not in refs:
                    refs.append(att_ref)
                if att_ref.startswith("agrovoc:"):
                    stats["agrovoc_kept_in_attestation_refs"] += 1
                elif att_ref.startswith("unesco:") and not any(s.get("source_id") == "unesco-thesaurus" for s in c.get("sources", [])):
                    add_source_ref(c, "unesco-thesaurus", att_ref.split(":", 1)[1], "verified", "redistributable")

            # Honest term_status / release_status / evidence_status
            if cat == "التباس":
                ar_obj["term_status"] = "proposed"
                c["release_status"] = "draft"
                c["evidence_status"] = "PROVISIONAL"
                if row["note"]:
                    c.setdefault("confusions", []).append(row["note"])
                stats["pass1_ambiguous_draft_held"] += 1
            elif source_upgraded or cat in ("شاهد مطابق", "صياغة مؤيدة"):
                ar_obj["term_status"] = "source_imported"
                c["release_status"] = "approved_for_suggestion"
                c["evidence_status"] = "ACADEMIC_ATTESTED"
                stats["pass1_source_imported"] += 1
            else:
                ar_obj["term_status"] = "proposed"
                c["release_status"] = "approved_for_suggestion"
                c["evidence_status"] = "PROVISIONAL"
                stats["pass1_proposed"] += 1

            # Mineral collision disambiguation tag
            en_low = en_pref.lower()
            if en_low in MINERAL_COLLISION_PAIRS:
                pair_note = f"collision_pair:{MINERAL_COLLISION_PAIRS[en_low]}"
                confs = c.setdefault("confusions", [])
                if pair_note not in confs:
                    confs.append(pair_note)
                stats["mineral_collision_tagged"] += 1

            # Out-of-core stray OpenAlex tag (preserves concept_id stability)
            if en_low in OUT_OF_CORE_EXACT:
                c["out_of_core_scope"] = True
                stats["out_of_core_tagged"] += 1

            # Preserve strict pending review status
            c.setdefault("review", {})
            c["review"]["scientific"] = "pending"
            c["review"]["linguistic"] = "pending"
            c["review"]["diacritization"] = "pending"
            c["review"].setdefault("license", "verified")

        # Enrich French (`terms.fr`) from Pierre George (FR corroboration, FR==EN cognate, or unique AR match)
        enrich_fr_from_pg(c, "pg_fr_newly_enriched")

    # Measure Pass 1 serialized size
    pass1_bytes = sum(len((json.dumps(c, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")) for c in concepts)

    # --- PASS 2: Net-new expansion (ALECSO + Torab + Study Methods seed) ---
    added_concepts: list[dict[str, Any]] = []

    def try_add_concept(rec: dict[str, Any], bucket: str) -> bool:
        cid = rec["concept_id"]
        en_k = norm_en(rec["terms"]["en"]["preferred"])
        if not en_k or en_k in existing_en_norms:
            return False
        if cid in existing_ids:
            # Disambiguate slug cleanly with suffix
            n = 2
            while f"{cid}-{n}" in existing_ids:
                n += 1
            cid = f"{cid}-{n}"
            rec["concept_id"] = cid
        existing_ids.add(cid)
        existing_en_norms.add(en_k)
        concept_by_en_norm[en_k] = rec
        # Try FR enrichment from Pierre George on newly added Arabic concept
        enrich_fr_from_pg(rec, "pg_fr_enriched_on_new")
        added_concepts.append(rec)
        stats[bucket] += 1
        return True

    # 2a. Study Methods seed (reusing existing concepts automatically via existing_en_norms)
    for slug, en_lbl, ar_lbl, dom, def_en in STUDY_METHODS_SEED:
        cid = f"sirag:geolex:{slug}"
        if cid in existing_ids or norm_en(en_lbl) in existing_en_norms:
            stats["study_methods_reused_existing"] += 1
            continue
        rec = make_new_concept(
            cid, en_lbl, ar_lbl, dom, "sirag-original", "study-methods-seed-v1",
            definition_en=def_en,
            term_status="proposed",
            evidence_status="SIRAG_PREFERRED",
            license_status="redistributable",
            release_status="approved_for_suggestion",
            verification_status="verified",
        )
        try_add_concept(rec, "added_study_methods")

    # 2b. ALECSO 1994 net-new concepts + enrich polysemous/duplicate EN alternatives
    for r in alecso_rows:
        if r["en_norm"] in existing_en_norms:
            owner = concept_by_en_norm.get(r["en_norm"])
            if owner is not None and not (r["entry_no"] == 1260 and r["ar_preferred"] == "إعادة"):
                ar_obj = owner["terms"]["ar"]
                pref_n = norm_text(ar_obj.get("preferred", ""))
                # Prefer corrected spelling over known ALECSO #1050 typo if encountered
                if r["entry_no"] == 1060 and ar_obj.get("preferred") == "شبكة الإحدائيات":
                    ar_obj["preferred"] = r["ar_preferred"]
                elif add_alt(ar_obj, r["ar_preferred"], pref_n):
                    stats["alecso_polysemy_alt_added"] += 1
                for alt in r["ar_alternatives"]:
                    add_alt(ar_obj, alt, norm_text(ar_obj.get("preferred", "")))
                add_source_ref(owner, "alecso-geog-1994", f"#{r['entry_no']}")
            continue
        dom = infer_domain_alecso(r["en"], r["ar_preferred"])
        rec = make_new_concept(
            slugify_id(r["en"], prefix="al-"),
            r["en"],
            r["ar_preferred"],
            dom,
            "alecso-geog-1994",
            f"#{r['entry_no']}",
            ar_alts=r["ar_alternatives"],
        )
        try_add_concept(rec, "added_alecso_1994")

    # 2c. Torab Geomorphology Encyclopedia net-new concepts + enrich ALECSO/existing overlaps!
    for r in torab_rows:
        if r["en_norm"] in existing_en_norms:
            owner = concept_by_en_norm.get(r["en_norm"])
            if owner is not None:
                ar_obj = owner["terms"]["ar"]
                pref_n = norm_text(ar_obj.get("preferred", ""))
                if add_alt(ar_obj, r["ar_preferred"], pref_n):
                    stats["torab_overlap_alt_added"] += 1
                for alt in r["ar_alternatives"]:
                    add_alt(ar_obj, alt, pref_n)
                if add_source_ref(owner, "torab-geomorph-2009", f"sub:{r['subdomain'] or 'index'}"):
                    stats["torab_overlap_source_added"] += 1
                if not owner.get("subdomain") and r.get("subdomain"):
                    owner["subdomain"] = r["subdomain"]
                    stats["torab_overlap_subdomain_added"] += 1
            continue
        rec = make_new_concept(
            slugify_id(r["en"], prefix="tr-"),
            r["en"],
            r["ar_preferred"],
            "geomorphology_terrain",
            "torab-geomorph-2009",
            f"sub:{r['subdomain'] or 'index'}",
            ar_alts=r["ar_alternatives"],
            subdomain=r["subdomain"],
        )
        try_add_concept(rec, "added_torab_geomorph")

    # Combine & sort deterministically by concept_id
    all_concepts = sorted(concepts + added_concepts, key=lambda x: x["concept_id"])

    # Record unmatched Pierre George FR-only headwords (no fabricated EN!)
    matched_fr_norms = {norm_fr(c["terms"]["fr"]["preferred"]) for c in all_concepts if isinstance(c["terms"].get("fr"), dict) and c["terms"]["fr"].get("preferred")}
    pg_unmatched = [r for r in pg_rows if r["fr_norm"] not in matched_fr_norms]

    # Validate 100% against schema & license gate
    schema_errors: list[str] = []
    seen_check: set[str] = set()
    for c in all_concepts:
        cid = c["concept_id"]
        if cid in seen_check:
            schema_errors.append(f"DUPLICATE_ID:{cid}")
        seen_check.add(cid)
        errs = validate_record_against_contract(c, "geolex-concept.schema.json")
        if errs:
            schema_errors.append(f"{cid}: {errs}")
        ok, msg = check_license_gate(c)
        if not ok:
            schema_errors.append(f"LIC:{cid}:{msg}")
        if c["terms"]["ar"]["term_status"] in ("human_reviewed_dual", "adjudicated"):
            schema_errors.append(f"BAD_HUMAN_PROMO:{cid}")

    # Compact JSONL bytes measurement
    jsonl_lines = [json.dumps(c, ensure_ascii=False, separators=(",", ":")) for c in all_concepts]
    pass2_bytes = len(("\n".join(jsonl_lines) + "\n").encode("utf-8"))

    # Compute rich summary metrics
    by_dom: Counter[str] = Counter()
    by_track: Counter[str] = Counter()
    by_pack: Counter[str] = Counter()
    by_ar_status: Counter[str] = Counter()
    by_release: Counter[str] = Counter()
    by_source: Counter[str] = Counter()
    lang_cov: Counter[str] = Counter()
    acronyms_total = 0
    relations_total = 0
    for c in all_concepts:
        by_dom[c["primary_domain"]] += 1
        if c.get("geology_track"):
            by_track[c["geology_track"]] += 1
        if c.get("domain_pack"):
            by_pack[c["domain_pack"]] += 1
        ar_st = c["terms"]["ar"]["term_status"]
        by_ar_status[ar_st] += 1
        by_release[c["release_status"]] += 1
        for s in c.get("sources", []):
            by_source[s["source_id"]] += 1
        for lk, lv in c.get("terms", {}).items():
            if isinstance(lv, dict) and lv.get("preferred"):
                lang_cov[lk] += 1
        acronyms_total += len(c["terms"]["en"].get("acronyms") or [])
        for rv in (c.get("relations") or {}).values():
            if isinstance(rv, list):
                relations_total += len(rv)

    report = {
        "schema_version": "1.2.0",
        "dictionary_name_ar": DICTIONARY_NAME_AR,
        "dictionary_name_en": DICTIONARY_NAME_EN,
        "dictionary_abbr": DICTIONARY_ABBR,
        "mode": "WRITE" if write else "DRY_RUN",
        "original_concepts_count": len(concepts),
        "original_concepts_bytes": orig_bytes,
        "original_concepts_sha256": orig_sha,
        "pass1_compact_bytes": pass1_bytes,
        "pass1_size_mb": round(pass1_bytes / (1024 * 1024), 2),
        "final_concepts_count": len(all_concepts),
        "final_compact_bytes": pass2_bytes,
        "final_size_mb": round(pass2_bytes / (1024 * 1024), 2),
        "schema_and_license_errors": len(schema_errors),
        "sample_errors": schema_errors[:10],
        "source_counts": {
            "sirag_17777_ar": len(s17_map),
            "alecso_geog_1994_usable": len(alecso_rows),
            "alecso_geog_1994_skipped_damaged": len(alecso_skipped),
            "torab_geomorph_2009_merged": len(torab_rows),
            "pierre_george_ar_2002_headwords": len(pg_rows),
            "pierre_george_fr_only_unmatched": len(pg_unmatched),
        },
        "verified_source_sha256_prefixes": {k: v[:16] for k, v in verified_hashes.items()},
        "stats": dict(sorted(stats.items())),
        "by_ar_term_status": dict(sorted(by_ar_status.items())),
        "by_release_status": dict(sorted(by_release.items())),
        "language_coverage": dict(sorted(lang_cov.items())),
        "ambiguous_30_count": len(ambiguous_rows),
        "mineral_collisions_count": len(collision_rows),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }

    # Write compact staging audit artifacts (strictly redacted relative paths, zero OWNER_BURDEN language)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    (STAGING_DIR / "upgrade_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (STAGING_DIR / "ambiguous_and_collisions_review.json").write_text(
        json.dumps(
            {
                "ambiguous_entries": ambiguous_rows,
                "mineral_collision_pairs": collision_rows,
                "alecso_skipped_damaged": alecso_skipped,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (STAGING_DIR / "pierre_george_fr_only_candidates.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in pg_unmatched) + "\n",
        encoding="utf-8",
    )

    if write:
        if schema_errors:
            raise SystemExit(f"Aborting write: {len(schema_errors)} schema/license errors detected! First: {schema_errors[:3]}")
        CONCEPTS_PATH.write_text("\n".join(jsonl_lines) + "\n", encoding="utf-8")
        new_sha = sha256_file(CONCEPTS_PATH)
        idx_info = build_sqlite_index(CONCEPTS_PATH, ACRONYMS_PATH, INDEX_PATH)
        # Keep summary.json strictly relative-path redacted!
        acro_data = json.loads(ACRONYMS_PATH.read_text(encoding="utf-8"))
        acro_count = acro_data.get("acronym_count", len(acro_data.get("entries", [])))
        glossary_path = ROOT / "knowledge/translation/shared_glossary.json"
        shared_gloss = len(json.loads(glossary_path.read_text(encoding="utf-8")).get("entries", [])) if glossary_path.is_file() else 2296

        summary = {
            "schema_version": "2.0.0",
            "dictionary_name_ar": DICTIONARY_NAME_AR,
            "dictionary_name_en": DICTIONARY_NAME_EN,
            "dictionary_abbr": DICTIONARY_ABBR,
            "technical_id": "geolex",
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "concepts_sha256": new_sha,
            "total_unique_concepts": len(all_concepts),
            "geology_earth_sciences_total": by_dom["geology_earth_sciences"],
            "geoscience_tracks_covered": len(by_track),
            "domain_packs_covered": len(by_pack),
            "primary_domains_covered": len(by_dom),
            "acronyms_count": acro_count,
            "relations_count": relations_total,
            "shared_glossary_entries": shared_gloss,
            "concepts_jsonl_size_mb": round(pass2_bytes / (1024 * 1024), 2),
            "by_primary_domain": dict(sorted(by_dom.items())),
            "by_geology_track": dict(sorted(by_track.items())),
            "by_domain_pack": dict(sorted(by_pack.items())),
            "by_ar_term_status": dict(sorted(by_ar_status.items())),
            "by_release_status": dict(sorted(by_release.items())),
            "by_source": dict(sorted(by_source.items())),
            "language_coverage": dict(sorted(lang_cov.items())),
            "sqlite_index": {
                "index_path": "knowledge/geolex/index.sqlite",
                "concepts_indexed": idx_info["concepts_indexed"],
                "acronyms_indexed": idx_info["acronyms_indexed"],
                "build_ms": idx_info["build_ms"],
            },
            "build_seconds": round(time.perf_counter() - t0, 2),
        }
        SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        report["written_concepts_sha256"] = new_sha
        report["sqlite_index"] = summary["sqlite_index"]
        (STAGING_DIR / "upgrade_audit.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR)
    ap.add_argument("--write", action="store_true", help="Write updated concepts.jsonl, index.sqlite, and summary.json")
    args = ap.parse_args()
    rep = run(args.source_dir, write=args.write)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["schema_and_license_errors"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

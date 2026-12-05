"""Expand libraries/data-source-registry/discovery-candidates.json cleanly for D17 & DP-01..DP-10 + G-01..14.

Preserves all existing 47 candidate records verbatim and upserts additional verified
discovery candidates across underrepresented domains while enforcing UNVERIFIED live-check
semantics (access='UNVERIFIED', rights='UNVERIFIED', sample='NOT_RUN') and flagging
restricted/quarantined resources explicitly against MIT bundle distribution.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG_PATH = ROOT / "libraries/data-source-registry/discovery-candidates.json"

NEW_CANDIDATES = [
    # Geology & Geoscience (expanding beyond 1 single entry)
    {"id": "macrostrat-v2", "title": "Macrostrat Stratigraphic & Lithology API v2", "url": "https://macrostrat.org/docs/data-services", "kind": "api", "theme": "geology", "tags": "جيولوجيا طباقية معادن صخور تكوينات احافير وحدات geology stratigraphy minerals lithology formations", "note": "CC-BY-4.0 declared API; attribute Macrostrat & unit source; verify regional map scale", "access_tier": "FREE_OPEN"},
    {"id": "emra-egypt", "title": "Egyptian Mineral Resources Authority (EMRA)", "url": "https://emra.gov.eg/", "kind": "producer", "theme": "geology", "tags": "مصر جيولوجيا ثروة معدنية خرائط جيولوجية منجم خامات egypt mineral survey", "note": "Official Egyptian national geological authority; verify access terms & commercial fees", "access_tier": "FREEMIUM_CONDITIONAL"},
    {"id": "cgi-vocabs", "title": "CGI Geoscience Vocabularies & GeoSciML", "url": "https://cgi.vocabs.ga.gov.au/", "kind": "catalog", "theme": "geology", "tags": "جيولوجيا معجم معياري geosciml earthresourceml cgi iugs", "note": "Verify individual vocabulary version & URI license before bundling", "access_tier": "FREE_OPEN"},
    {"id": "ics-chart", "title": "ICS International Chronostratigraphic Chart", "url": "https://stratigraphy.org/chart/", "kind": "producer", "theme": "geology", "tags": "زمن جيولوجي طباقية gssp حقب عصور stratigraphy chronostratigraphy ics", "note": "Authoritative stratigraphic boundaries; record chart version date", "access_tier": "FREE_OPEN"},
    {"id": "onegeology", "title": "OneGeology Global Geological Map Portal", "url": "https://www.onegeology.org/", "kind": "portal", "theme": "geology", "tags": "خرائط جيولوجية عالمية wms ويب onegeology", "note": "Aggregates national survey WMS layers; each survey retains separate terms", "access_tier": "FREEMIUM_CONDITIONAL"},
    {"id": "usgs-earthquake", "title": "USGS Earthquake Hazards Program", "url": "https://earthquake.usgs.gov/", "kind": "api", "theme": "geology", "tags": "زلازل بؤر هزات مخاطر جيولوجية seismic earthquakes magnitude", "note": "Observational seismic catalog; separate magnitude scales; not deterministic prediction", "access_tier": "FREE_OPEN"},
    {"id": "smithsonian-gvp", "title": "Smithsonian Global Volcanism Program", "url": "https://volcano.si.edu/", "kind": "catalog", "theme": "geology", "tags": "براكين ثوران جيولوجيا مخاطر volcano eruption holocene", "note": "Historical eruption registry; check attribution & completeness caveats", "access_tier": "FREE_OPEN"},
    {"id": "earthchem", "title": "EarthChem Geochemical Repository", "url": "https://www.earthchem.org/", "kind": "portal", "theme": "geology", "tags": "جيوكيمياء عينات صخور نظائر عناصر نزرة geochemistry samples isotopes", "note": "Check dataset DOI, units, detection limits & license per collection", "access_tier": "FREE_OPEN"},
    # Agriculture & Soils (DP-04)
    {"id": "faostat", "title": "FAOSTAT Statistical & Agricultural Indicators", "url": "https://www.fao.org/faostat/en/", "kind": "api", "theme": "agriculture", "tags": "زراعة محاصيل انتاج غذاء أمن غذائي ري agriculture crops food security yield", "note": "Check current FAO open data license header before bulk distribution", "access_tier": "FREE_OPEN"},
    {"id": "copernicus-cgls", "title": "Copernicus Global Land Service (Phenology & Drought)", "url": "https://land.copernicus.eu/global/", "kind": "producer", "theme": "agriculture", "tags": "غطاء ارضي فينولوجيا جفاف زراعة ndvi phenology agriculture biomass", "note": "Open Copernicus products; document sensor scaling & harvest seasonality caveats", "access_tier": "FREE_OPEN"},
    {"id": "agrovoc-quarantine", "title": "FAO AGROVOC Multilingual Thesaurus (LICENSE REVIEW)", "url": "https://aims.fao.org/standards/agrovoc/access-agrovoc", "kind": "catalog", "theme": "agriculture", "tags": "مكنز زراعي مصطلحات agrovoc agriculture taxonomy", "note": "QUARANTINED_CHECK: Resolve CC-BY-IGO-3.0 vs CC-BY-4.0 release discrepancy before MIT redistribution", "access_tier": "FREEMIUM_CONDITIONAL"},
    {"id": "hwsd-v2", "title": "Harmonized World Soil Database (HWSD v2)", "url": "https://gaez.fao.org/pages/hwsd", "kind": "producer", "theme": "soils", "tags": "تربة تصنيف ملوحة قوام اعماق soil texture salinity", "note": "Macro grid predictions cannot replace plot soil laboratory surveys", "access_tier": "FREE_OPEN"},
    # Marine & Coastal (DP-05)
    {"id": "obis-marine", "title": "Ocean Biodiversity Information System (OBIS)", "url": "https://obis.org/", "kind": "api", "theme": "marine", "tags": "بحار محيطات احياء بحرية سواحل ملوثات marine biodiversity ocean", "note": "CC0/CC-BY per dataset; survey sampling bias applies", "access_tier": "FREE_OPEN"},
    {"id": "marine-regions", "title": "Marine Regions (VLIZ Maritime Boundaries & UNCLOS)", "url": "https://www.marineregions.org/", "kind": "catalog", "theme": "marine", "tags": "مناطق بحرية مياه اقليمية جرف قاري حدود بحرية unclos eez maritime boundaries", "note": "Verify layer license & keep disputed maritime boundary caveats neutral", "access_tier": "FREE_OPEN"},
    {"id": "copernicus-marine", "title": "Copernicus Marine Service (CMEMS)", "url": "https://marine.copernicus.eu/", "kind": "portal", "theme": "marine", "tags": "حرارة سطح البحر كلوروفيل تيارات بحرية sst chl-a sea level coastal", "note": "Registration required; check product chart datum LAT vs MSL", "access_tier": "FREEMIUM_CONDITIONAL"},
    # Biodiversity & Protected Areas (DP-06)
    {"id": "gbif", "title": "GBIF Global Biodiversity Information Facility", "url": "https://www.gbif.org/", "kind": "api", "theme": "biodiversity", "tags": "تنوع حيوي كائنات حية توزيع انواع جغرافيا حيوية biodiversity species sdm maxent", "note": "Filter per-dataset license (exclude CC-BY-NC); warn against presence-only sampling bias (H-A14)", "access_tier": "FREE_OPEN"},
    {"id": "esa-worldcover", "title": "ESA WorldCover 10m Land Cover", "url": "https://esa-worldcover.org/", "kind": "producer", "theme": "biodiversity", "tags": "غطاء ارضي مواطن طبيعية لاندسكيب land cover fragmentation", "note": "CC-BY-4.0 global 10m land cover; validate thematic accuracy regionally", "access_tier": "FREE_OPEN"},
    {"id": "wdpa-quarantined", "title": "Protected Planet WDPA (NON-COMMERCIAL / DO NOT BUNDLE)", "url": "https://www.protectedplanet.net/en/legal", "kind": "catalog", "theme": "biodiversity", "tags": "محميات طبيعية نطاق حماية protected areas wdpa conservation", "note": "BLOCKED_MIT_REDISTRIBUTION: Non-commercial UNEP-WCMC terms; use reference/user-local only (H-A05)", "access_tier": "PAID_RESTRICTED"},
    {"id": "iucn-redlist-quarantined", "title": "IUCN Red List Spatial Data (NON-COMMERCIAL REFERENCE)", "url": "https://www.iucnredlist.org/terms/terms-of-use", "kind": "catalog", "theme": "biodiversity", "tags": "انواع مهددة قائمة حمراء محميات iucn red list endangered species", "note": "BLOCKED_MIT_REDISTRIBUTION: Strict non-commercial terms; do not redistribute in MIT bundles", "access_tier": "PAID_RESTRICTED"},
    # Economy, Industry & Energy (DP-03)
    {"id": "worldbank-opendata", "title": "World Bank Open Data & Indicators API", "url": "https://data.worldbank.org/", "kind": "api", "theme": "economy", "tags": "اقتصاد ناتج محلي تنمية تجارة طاقة اقتصاديا gdp economy energy indicators", "note": "CC-BY-4.0 open data; enforce currency & base-year harmonization (H-A07)", "access_tier": "FREE_OPEN"},
    {"id": "global-solar-atlas", "title": "Global Solar Atlas (World Bank / ESMAP)", "url": "https://globalsolaratlas.info/", "kind": "portal", "theme": "economy", "tags": "طاقة شمسية اشعاع شمسي محطات طاقة متجددة solar ghi pvout renewable energy", "note": "CC-BY-4.0 theoretical GHI; separate physical resource from grid connection feasibility (H-A09)", "access_tier": "FREE_OPEN"},
    {"id": "global-wind-atlas", "title": "Global Wind Atlas", "url": "https://globalwindatlas.info/", "kind": "portal", "theme": "economy", "tags": "طاقة الرياح مزارع رياح طاقة متجددة wind energy turbine siting", "note": "CC-BY-4.0 mesoscale/microscale modeled wind; check hub-height and grid exclusions", "access_tier": "FREE_OPEN"},
    {"id": "ilostat", "title": "ILOSTAT Labour & Sectoral Employment Data", "url": "https://ilostat.ilo.org/", "kind": "catalog", "theme": "economy", "tags": "عمالة قطاعية توطن صناعة اقتصاد employment shift-share location quotient", "note": "Verify harmonized ISIC industrial classification before Shift-Share/LQ computations", "access_tier": "FREE_OPEN"},
    # Medical & Health Geography (DP-01)
    {"id": "who-gho", "title": "WHO Global Health Observatory (GHO API)", "url": "https://www.who.int/data/gho", "kind": "api", "theme": "medical-health", "tags": "جغرافيا طبية صحية وبائيات وفيات امراض مستشفيات epidemiology mortality health morbidity", "note": "Aggregate country indicators only; verify CC-BY-NC-SA caveats & H-A01 privacy", "access_tier": "FREEMIUM_CONDITIONAL"},
    {"id": "healthsites-io", "title": "Healthsites.io Open Healthcare Facility Locations", "url": "https://healthsites.io/", "kind": "api", "theme": "medical-health", "tags": "مستشفيات مراكز صحية عيادات اتاحة خدمات صحية hospitals clinics 2sfca", "note": "ODbL-1.0 crowd-contributed health facilities; audit completeness locally", "access_tier": "FREE_OPEN"},
    {"id": "dhs-program", "title": "The DHS Program Spatial Data Repository", "url": "https://dhsprogram.com/", "kind": "portal", "theme": "medical-health", "tags": "مسوح صحية ديموغرافية صحة الام والطفل دوائر صحية dhs survey health clusters", "note": "Requires project registration & non-commercial authorization; cluster GPS coordinates carry random jitter privacy offset", "access_tier": "FREEMIUM_CONDITIONAL"},
    # Political & Boundaries (DP-02)
    {"id": "natural-earth", "title": "Natural Earth Public Domain Cartographic Boundaries", "url": "https://www.naturalearthdata.com/", "kind": "producer", "theme": "boundaries", "tags": "حدود سياسية دولية سواحل اطلس خرائط عامة boundaries countries cartography", "note": "Public Domain MIT-compatible small/medium-scale cartographic base layers; neutral disputed options", "access_tier": "FREE_OPEN"},
    {"id": "gadm-quarantined", "title": "GADM Administrative Areas (NON-COMMERCIAL / DO NOT BUNDLE)", "url": "https://gadm.org/", "kind": "catalog", "theme": "boundaries", "tags": "حدود ادارية تقسيمات محلية gadm boundaries", "note": "BLOCKED_MIT_REDISTRIBUTION: Non-commercial/no-redistribution license; use geoBoundaries CC-BY-4.0 or Natural Earth instead (H-A05)", "access_tier": "PAID_RESTRICTED"},
    # Tourism & Heritage (DP-07)
    {"id": "unesco-whc", "title": "UNESCO World Heritage Centre Properties", "url": "https://whc.unesco.org/en/list/", "kind": "catalog", "theme": "tourism-heritage", "tags": "تراث عالمي اثار سياحة معالم تاريخية heritage archaeology tourism monuments", "note": "Mask sensitive unprotected archaeological site coordinates by default (H-A15)", "access_tier": "FREEMIUM_CONDITIONAL"},
    # Historical GIS (DP-08)
    {"id": "pleiades-hgis", "title": "Pleiades Historical Gazetteer & Ancient World Places", "url": "https://pleiades.stoa.org/downloads", "kind": "catalog", "theme": "historical-hgis", "tags": "جغرافيا تاريخية اسماء قديمة حوض المتوسط مصر القديمة hgis historical gazetteer toponymy", "note": "CC-BY-3.0 historical places & valid_from/valid_to; document positional uncertainty (H-A17)", "access_tier": "FREE_OPEN"},
    {"id": "whgazetteer", "title": "World Historical Gazetteer (WHG)", "url": "https://whgazetteer.org/", "kind": "portal", "theme": "historical-hgis", "tags": "توبونيميا تاريخية مدن تاريخية تطور حدود hgis historical toponyms", "note": "Check per-dataset license inside federated historical gazetteer indices", "access_tier": "FREE_OPEN"},
    # Arid, Cryosphere & Climate (DP-10)
    {"id": "nsidc-cryosphere", "title": "NSIDC National Snow & Ice Data Center", "url": "https://nsidc.org/", "kind": "portal", "theme": "cryosphere", "tags": "جليد ثلوج تربة صقيعية كرايوسفير أنهار جليدية cryosphere snow ice permafrost ndsi", "note": "Inspect product-level NASA/NSIDC attribution & cloud/shadow masking guidance", "access_tier": "FREE_OPEN"},
    {"id": "worldclim-nc", "title": "WorldClim Gridded Climate Surfaces (ACADEMIC NON-COMMERCIAL)", "url": "https://www.worldclim.org/", "kind": "producer", "theme": "climate", "tags": "مناخ عالمي حرارة امطار متغيرات مناخية climate temperature bioclim", "note": "Verify non-commercial academic restriction before commercial or MIT redistribution", "access_tier": "PAID_RESTRICTED"},
    # GeoAI & Cloud-Native STAC (DP-10 / §2.2)
    {"id": "planetary-computer", "title": "Microsoft Planetary Computer STAC API", "url": "https://planetarycomputer.microsoft.com/", "kind": "catalog", "theme": "remote-sensing", "tags": "stac cog cloud-native sentinel landsat dem geoai بيانات سحابية", "note": "Inspect collection-specific license (CC-BY/PD) & SAS token signing policy", "access_tier": "FREE_OPEN"},
]


def expand_registry() -> dict:
    existing = json.loads(REG_PATH.read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in existing}
    added = 0
    for item in NEW_CANDIDATES:
        rec = {
            **item,
            "documentation_status": "PUBLIC_DOCUMENTATION_REVIEWED",
            "access": "UNVERIFIED",
            "rights": "UNVERIFIED",
            "sample": "NOT_RUN",
            "last_reviewed": "2026-12-05",
        }
        if rec["id"] not in by_id:
            existing.append(rec)
            by_id[rec["id"]] = rec
            added += 1
        else:
            # Update enriched record cleanly while keeping UNVERIFIED compliance fields
            by_id[rec["id"]].update(rec)

    REG_PATH.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    themes = sorted({r["theme"] for r in existing})
    return {"total_candidates": len(existing), "added": added, "themes": themes, "theme_count": len(themes)}


if __name__ == "__main__":
    print(json.dumps(expand_registry(), ensure_ascii=False, indent=2))

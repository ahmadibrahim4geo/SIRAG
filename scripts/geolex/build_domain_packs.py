"""Build and validate SIRAG v4.0 Lazy Domain Packs (DP-01..DP-10) and 14 Geoscience Tracks."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.governance import validate_record_against_contract

DOMAIN_PACKS = [
    {
        "pack_id": "DP-01",
        "schema_version": "1.0.0",
        "title_ar": "الجغرافيا الطبية والصحية والوبائية",
        "title_en": "Medical, Health & Spatial Epidemiology Geography",
        "primary_domain": "medical_health_geography",
        "subdomains": ["spatial-epidemiology", "healthcare-accessibility", "environmental-health"],
        "core_indicators": [
            "Standardized Mortality Ratio (SMR)",
            "Age-standardized rate",
            "Empirical Bayes smoothed rate",
            "Two-Step Floating Catchment Area (2SFCA / E2SFCA)",
            "Spatial disease cluster detection (Getis-Ord Gi* / SaTScan)"
        ],
        "equation_ids": ["smr-standardized-mortality", "two-step-floating-catchment", "service-per-thousand"],
        "method_ids": ["getis_ord_gi_star", "moran_i", "kde", "nearest_school"],
        "workflow_ids": ["HG-W01"],
        "critical_constraints": {
            "scientific": [
                "Small-number instability warning required whenever observed cases O < 20.",
                "Distinguish raw crude rates from age-standardized and Empirical Bayes smoothed rates.",
                "Block ecological fallacy: never infer individual patient risk solely from aggregate polygon rates."
            ],
            "privacy_and_licensing": [
                "H-A01: Strictly forbid displaying, exporting, or storing individual patient residential coordinates.",
                "Quarantine/verify CC-BY-NC health survey datasets (e.g., DHS Program) before redistribution."
            ]
        },
        "gate_ids": ["H-A01", "H-A02", "H-A03"],
        "recommended_skills": ["spatial-statistics", "network-analysis", "statistical-analysis", "scientific-cartography"],
        "terminology_seeds": ["SMR", "age-standardization", "Empirical Bayes smoothing", "2SFCA", "ecological fallacy"],
        "source_candidates": [
            {"source_id": "who-gho", "license": "CC-BY-NC-SA-3.0-IGO", "disposition": "REFERENCE", "url": "https://www.who.int/data/gho"},
            {"source_id": "icd-11", "license": "WHO-ICD-11-Terms", "disposition": "REFERENCE", "url": "https://icd.who.int/"},
            {"source_id": "healthsites", "license": "ODbL-1.0", "disposition": "LOCAL_OPTIONAL", "url": "https://healthsites.io/"},
            {"source_id": "dhs-program", "license": "Registration-NonCommercial", "disposition": "LOCAL_OPTIONAL", "url": "https://dhsprogram.com/"}
        ],
        "routing_keywords_ar": ["الجغرافيا الطبية", "الصحية", "الوبائية", "الوبائيات", "الأمراض", "الوفيات", "المستشفيات", "الرعاية الصحية", "إتاحة الخدمات الصحية", "مرضى", "عدوى", "تطعيم"],
        "routing_keywords_en": ["medical geography", "health geography", "epidemiology", "smr", "2sfca", "disease cluster", "hospital accessibility", "morbidity", "mortality"]
    },
    {
        "pack_id": "DP-02",
        "schema_version": "1.0.0",
        "title_ar": "الجغرافيا السياسية والجيوبوليتيك والانتخابية",
        "title_en": "Political, Geopolitical & Electoral Geography",
        "primary_domain": "political_electoral_geography",
        "subdomains": ["electoral-geography", "boundaries-delimitation", "maritime-jurisdiction-unclos"],
        "core_indicators": [
            "Modifiable Areal Unit Problem (MAUP) sensitivity",
            "Polsby-Popper district compactness",
            "Efficiency gap & gerrymandering screening",
            "UNCLOS maritime zones (Territorial Sea, Contiguous Zone, EEZ)",
            "Temporal administrative boundary harmonization"
        ],
        "equation_ids": ["polsby-popper-compactness", "circularity-ratio", "area-percent"],
        "method_ids": ["moran_i", "spatial_overlay", "buffer"],
        "workflow_ids": ["HG-W02"],
        "critical_constraints": {
            "scientific": [
                "H-A04: Require MAUP scale/zoning sensitivity check before attributing electoral bias.",
                "H-A06: Maintain strict scientific neutrality on disputed borders and document coexisting names.",
                "Never conflate Territorial Sea (12 NM) with Exclusive Economic Zone (200 NM EEZ)."
            ],
            "privacy_and_licensing": [
                "H-A05: Forbid bundling GADM inside MIT packages; substitute geoBoundaries (CC-BY-4.0) or Natural Earth (PD)."
            ]
        },
        "gate_ids": ["H-A04", "H-A05", "H-A06"],
        "recommended_skills": ["spatial-analysis", "scientific-cartography", "source-verification", "thesis-consistency"],
        "terminology_seeds": ["MAUP", "gerrymandering", "Polsby-Popper", "EEZ", "UNCLOS", "delimitation"],
        "source_candidates": [
            {"source_id": "geoboundaries", "license": "CC-BY-4.0", "disposition": "IMPORT", "url": "https://www.geoboundaries.org/"},
            {"source_id": "natural-earth", "license": "Public Domain", "disposition": "IMPORT", "url": "https://www.naturalearthdata.com/"},
            {"source_id": "marine-regions", "license": "CC-BY-4.0", "disposition": "LOCAL_OPTIONAL", "url": "https://www.marineregions.org/"},
            {"source_id": "gadm", "license": "Non-Commercial-No-Redistribution", "disposition": "BLOCKED", "url": "https://gadm.org/license.html"}
        ],
        "routing_keywords_ar": ["الجغرافيا السياسية", "الانتخابية", "الدوائر الانتخابية", "الحدود السياسية", "المتنازع عليها", "الجيوبوليتيك", "المنطقة الاقتصادية الخالصة", "المياه الإقليمية", "الترسيم"],
        "routing_keywords_en": ["political geography", "electoral geography", "gerrymandering", "maup", "polsby-popper", "unclos", "eez", "disputed boundary", "geopolitics"]
    },
    {
        "pack_id": "DP-03",
        "schema_version": "1.0.0",
        "title_ar": "الجغرافيا الاقتصادية والتجارية والصناعية والطاقة",
        "title_en": "Economic, Trade, Industrial & Energy Geography",
        "primary_domain": "economic_industrial_energy",
        "subdomains": ["industrial-localization", "retail-gravity", "renewable-energy-siting", "supply-chains"],
        "core_indicators": [
            "Location Quotient (LQ)",
            "Herfindahl-Hirschman Index (HHI)",
            "Huff retail gravity probability",
            "Shift-Share regional decomposition",
            "Solar GHI / Wind CF suitability with grid & exclusion constraints"
        ],
        "equation_ids": ["location-quotient", "herfindahl-hirschman-index", "huff-retail-probability", "gdp-per-capita"],
        "method_ids": ["weighted_overlay", "topsis", "ahp", "network_cost"],
        "workflow_ids": ["HG-W03", "HG-W04"],
        "critical_constraints": {
            "scientific": [
                "H-A07: Refuse GDP/output comparisons across unharmonized currencies or missing base years.",
                "H-A08: Stop LQ calculation on input contradiction when regional sector exceeds national sector.",
                "H-A09: Separate theoretical solar/wind resource (GHI/CF) from grid connection capacity and exclusion masks."
            ],
            "privacy_and_licensing": [
                "Preserve OSM ODbL-1.0 share-alike attribution separately from MIT; attribute World Bank & Global Solar/Wind Atlas CC-BY-4.0."
            ]
        },
        "gate_ids": ["H-A07", "H-A08", "H-A09"],
        "recommended_skills": ["multicriteria-analysis", "network-analysis", "statistical-analysis", "geographic-analysis"],
        "terminology_seeds": ["location quotient", "HHI", "shift-share", "Huff gravity model", "industrial siting"],
        "source_candidates": [
            {"source_id": "worldbank-opendata", "license": "CC-BY-4.0", "disposition": "IMPORT", "url": "https://data.worldbank.org/"},
            {"source_id": "ilostat", "license": "ILO-Open-Data", "disposition": "REFERENCE", "url": "https://ilostat.ilo.org/"},
            {"source_id": "global-solar-wind-atlas", "license": "CC-BY-4.0", "disposition": "LOCAL_OPTIONAL", "url": "https://globalsolaratlas.info/"},
            {"source_id": "osm", "license": "ODbL-1.0", "disposition": "LOCAL_OPTIONAL", "url": "https://www.openstreetmap.org/"}
        ],
        "routing_keywords_ar": ["الجغرافيا الاقتصادية", "الصناعية", "التجارية", "الطاقة المتجددة", "الطاقة الشمسية", "الرياح", "معامل التوطن", "نموذج هف", "جاذبية تجارية", "سلاسل الإمداد", "الناتج المحلي"],
        "routing_keywords_en": ["economic geography", "industrial geography", "location quotient", "hhi", "huff gravity", "shift-share", "solar siting", "wind energy", "supply chain", "gdp per capita"]
    },
    {
        "pack_id": "DP-04",
        "schema_version": "1.0.0",
        "title_ar": "الجغرافيا الزراعية والريفية والأمن الغذائي",
        "title_en": "Agricultural, Rural & Food Security Geography",
        "primary_domain": "agricultural_rural_geography",
        "subdomains": ["agro-ecological-zones", "crop-phenology", "crop-water-productivity", "urban-encroachment"],
        "core_indicators": [
            "FAO Agro-Ecological Zones (AEZ)",
            "Vegetation Condition Index (VCI) & Vegetation Health Index (VHI)",
            "Crop Water Productivity (CWP = Y / W)",
            "Multi-seasonal phenology (NDVI/EVI/NDWI)",
            "Agricultural land loss transition matrix"
        ],
        "equation_ids": ["crop-water-productivity", "vegetation-condition-index", "ndvi"],
        "method_ids": ["ndvi", "categorical_change", "weighted_overlay"],
        "workflow_ids": ["HG-W05"],
        "critical_constraints": {
            "scientific": [
                "H-A10: Never interpret single harvest-month NDVI drop as permanent agricultural collapse or desertification.",
                "H-A11: Strictly separate ET_a from applied irrigation water in the CWP denominator.",
                "Do not generalize coarse soil suitability grids (e.g., 250m SoilGrids) as plot-scale laboratory soil fertility."
            ],
            "privacy_and_licensing": [
                "Quarantine FAO AGROVOC bulk redistribution until CC-BY-IGO-3.0 vs CC-BY-4.0 release header conflict is resolved."
            ]
        },
        "gate_ids": ["H-A10", "H-A11"],
        "recommended_skills": ["remote-sensing-analysis", "spatial-analysis", "data-source-discovery", "field-research"],
        "terminology_seeds": ["AEZ", "phenology", "VCI", "VHI", "crop water productivity", "urban encroachment"],
        "source_candidates": [
            {"source_id": "faostat", "license": "CC-BY-4.0-Verify", "disposition": "LOCAL_OPTIONAL", "url": "https://www.fao.org/faostat/"},
            {"source_id": "isric-soilgrids", "license": "CC-BY-4.0", "disposition": "LOCAL_OPTIONAL", "url": "https://soilgrids.org/"},
            {"source_id": "copernicus-cgls", "license": "Copernicus-Open", "disposition": "LOCAL_OPTIONAL", "url": "https://land.copernicus.eu/"},
            {"source_id": "agrovoc", "license": "CONFLICT_CC-BY-IGO-3.0_VS_CC-BY-4.0", "disposition": "BLOCKED", "url": "https://aims.fao.org/standards/agrovoc/access-agrovoc"}
        ],
        "routing_keywords_ar": ["الجغرافيا الزراعية", "الريفية", "الأمن الغذائي", "المحاصيل", "القمح", "زحف العمران", "الأراضي الزراعية", "إنتاجية المياه", "الري", "صحة النبات", "الفينولوجيا"],
        "routing_keywords_en": ["agricultural geography", "rural geography", "food security", "crop suitability", "phenology", "vci", "vhi", "crop water productivity", "aez", "farmland loss"]
    },
    {
        "pack_id": "DP-05",
        "schema_version": "1.0.0",
        "title_ar": "الجغرافيا البحرية والساحلية والمحيطات",
        "title_en": "Marine, Coastal & Ocean Geography",
        "primary_domain": "marine_coastal_geography",
        "subdomains": ["shoreline-dynamics", "coastal-vulnerability", "bathymetry-chart-datum", "marine-spatial-planning"],
        "core_indicators": [
            "Shoreline End Point Rate (EPR), Linear Regression Rate (LRR), Net Shoreline Movement (NSM)",
            "Coastal Vulnerability Index (CVI)",
            "Chart Datum (LAT) vs Mean Sea Level (MSL) vertical datum separation",
            "Sea Surface Temperature (SST) & Chlorophyll-a (Chl-a) anomalies",
            "Marine Spatial Planning (MSP) & UNCLOS maritime boundaries"
        ],
        "equation_ids": ["shoreline-epr-rate", "coastal-vulnerability-index"],
        "method_ids": ["categorical_change", "trend_analysis", "slope"],
        "workflow_ids": ["HG-W06", "GEO-W12"],
        "critical_constraints": {
            "scientific": [
                "H-A12: Block direct merging of LAT bathymetric depths with MSL land elevations without datum separation.",
                "H-A13: Issue uncertainty warning when cumulative shoreline change falls inside combined georeferencing RMSE.",
                "Separate instantaneous tidal stage fluctuation from long-term coastal erosion or accretion."
            ],
            "privacy_and_licensing": [
                "Attribute GEBCO, OBIS, NOAA NCEI, and Marine Regions per dataset; verify IHO chart copyrights."
            ]
        },
        "gate_ids": ["H-A12", "H-A13"],
        "recommended_skills": ["remote-sensing-analysis", "terrain-analysis", "scientific-cartography", "spatial-analysis"],
        "terminology_seeds": ["bathymetry", "chart datum", "LAT", "EPR", "LRR", "CVI", "marine spatial planning"],
        "source_candidates": [
            {"source_id": "gebco", "license": "GEBCO-Public-Attribution", "disposition": "LOCAL_OPTIONAL", "url": "https://www.gebco.net/"},
            {"source_id": "obis", "license": "CC0-CC-BY-Per-Dataset", "disposition": "LOCAL_OPTIONAL", "url": "https://obis.org/"},
            {"source_id": "noaa-ncei", "license": "US-Gov-Public-Domain", "disposition": "LOCAL_OPTIONAL", "url": "https://www.ncei.noaa.gov/"},
            {"source_id": "marine-regions", "license": "CC-BY-4.0", "disposition": "LOCAL_OPTIONAL", "url": "https://www.marineregions.org/"}
        ],
        "routing_keywords_ar": ["الجغرافيا البحرية", "الساحلية", "خط الساحل", "الباثيمتريا", "الأعماق البحرية", "الهشاشة الساحلية", "التآكل الساحلي", "المد والجزر", "المحيطات", "المرجع الملاحي"],
        "routing_keywords_en": ["marine geography", "coastal geography", "shoreline", "dsas", "epr", "lrr", "cvi", "bathymetry", "chart datum", "lat vs msl", "msp", "sst"]
    },
    {
        "pack_id": "DP-06",
        "schema_version": "1.0.0",
        "title_ar": "الجغرافيا الحيوية والإيكولوجية والمحميات",
        "title_en": "Biogeography, Ecology & Conservation Geography",
        "primary_domain": "biogeography_conservation",
        "subdomains": ["species-distribution-modeling", "landscape-metrics", "habitat-fragmentation", "protected-areas"],
        "core_indicators": [
            "Shannon Landscape Diversity Index (H')",
            "Patch density, edge density & habitat connectivity",
            "Species Distribution Modeling (SDM / MaxEnt) bias & spatial cross-validation",
            "IUCN Protected Area categories"
        ],
        "equation_ids": ["shannon-landscape-diversity"],
        "method_ids": ["landscape_patches", "spatial_cv", "categorical_change"],
        "workflow_ids": ["HG-W07"],
        "critical_constraints": {
            "scientific": [
                "H-A14: Warn against interpreting presence-only GBIF records without survey effort as true species density or absolute absence.",
                "Handle single-class landscape H' = 0 safely without computing ln(0)."
            ],
            "privacy_and_licensing": [
                "H-A05: Prohibit bundling WDPA or IUCN Red List data in MIT archives due to non-commercial restrictions (REFERENCE / LOCAL_OPTIONAL only).",
                "Filter out CC-BY-NC subsets inside GBIF before commercial reuse."
            ]
        },
        "gate_ids": ["H-A05", "H-A14"],
        "recommended_skills": ["spatial-analysis", "remote-sensing-analysis", "statistical-analysis", "publication-ethics"],
        "terminology_seeds": ["species distribution modeling", "MaxEnt", "presence-only bias", "habitat fragmentation", "Shannon diversity"],
        "source_candidates": [
            {"source_id": "gbif", "license": "Per-Dataset-CC0-CC-BY-CC-BY-NC", "disposition": "LOCAL_OPTIONAL", "url": "https://www.gbif.org/"},
            {"source_id": "esa-worldcover", "license": "CC-BY-4.0", "disposition": "LOCAL_OPTIONAL", "url": "https://esa-worldcover.org/"},
            {"source_id": "wdpa", "license": "UNEP-WCMC-Non-Commercial", "disposition": "BLOCKED", "url": "https://www.protectedplanet.net/en/legal"},
            {"source_id": "iucn-redlist", "license": "IUCN-Non-Commercial", "disposition": "BLOCKED", "url": "https://www.iucnredlist.org/terms/terms-of-use"}
        ],
        "routing_keywords_ar": ["الجغرافيا الحيوية", "الإيكولوجية", "المحميات", "التنوع الحيوي", "توزيع الأنواع", "تجزئة المواطن", "اللاندسكيب", "الغطاء النباتي الطبيعي"],
        "routing_keywords_en": ["biogeography", "biodiversity", "conservation", "protected areas", "sdm", "maxent", "habitat fragmentation", "shannon diversity", "gbif", "wdpa"]
    },
    {
        "pack_id": "DP-07",
        "schema_version": "1.0.0",
        "title_ar": "جغرافية السياحة والترويح والتراث",
        "title_en": "Tourism, Recreation & Heritage Geography",
        "primary_domain": "tourism_heritage_geography",
        "subdomains": ["carrying-capacity", "seasonality-concentration", "heritage-viewshed-protection"],
        "core_indicators": [
            "Physical / Real / Effective Carrying Capacity (PCC / RCC / ECC)",
            "Monthly tourism seasonality & Gini/HHI concentration",
            "Viewshed visual sensitivity & archaeological buffer zones"
        ],
        "equation_ids": ["tourism-carrying-capacity", "herfindahl-hirschman-index", "huff-retail-probability"],
        "method_ids": ["viewshed", "buffer", "multicriteria"],
        "workflow_ids": ["HG-W08"],
        "critical_constraints": {
            "scientific": [
                "Never present Physical Carrying Capacity (PCC) as an absolute constant without declaring area-per-visitor A_u and rotation factor R_f assumptions."
            ],
            "privacy_and_licensing": [
                "H-A15: Mask/obfuscate exact coordinates of unprotected or loot-vulnerable archaeological heritage sites by default.",
                "Treat UNWTO publications as REFERENCE only; never redistribute restricted UNWTO tables in MIT bundles."
            ]
        },
        "gate_ids": ["H-A15"],
        "recommended_skills": ["multicriteria-analysis", "field-research", "scientific-cartography", "spatial-analysis"],
        "terminology_seeds": ["carrying capacity", "seasonality", "viewshed", "heritage buffer", "destination attractiveness"],
        "source_candidates": [
            {"source_id": "unesco-whc", "license": "UNESCO-Public-Reference", "disposition": "REFERENCE", "url": "https://whc.unesco.org/en/list/"},
            {"source_id": "wikidata", "license": "CC0-1.0", "disposition": "IMPORT", "url": "https://www.wikidata.org/"},
            {"source_id": "natural-earth", "license": "Public Domain", "disposition": "IMPORT", "url": "https://www.naturalearthdata.com/"},
            {"source_id": "unwto", "license": "Restricted-Statistical-Access", "disposition": "BLOCKED", "url": "https://www.unwto.org/"}
        ],
        "routing_keywords_ar": ["جغرافية السياحة", "الترويح", "التراث", "المواقع الأثرية", "الآثار", "الطاقة الاستيعابية", "الموسمية السياحية", "نطاق الرؤية", "حرم الموقع الأثري"],
        "routing_keywords_en": ["tourism geography", "recreation", "heritage geography", "archaeological site", "carrying capacity", "pcc", "seasonality", "viewshed"]
    },
    {
        "pack_id": "DP-08",
        "schema_version": "1.0.0",
        "title_ar": "الجغرافيا التاريخية ونظم المعلومات الجغرافية التاريخية (HGIS)",
        "title_en": "Historical Geography & Historical GIS (HGIS)",
        "primary_domain": "historical_cultural_regional",
        "subdomains": ["historical-map-georeferencing", "temporal-boundaries-toponyms", "areal-dasymetric-interpolation"],
        "core_indicators": [
            "Historical map georeferencing RMSE & Thin-Plate Spline (TPS) distortion",
            "Temporal validity intervals (valid_from / valid_to) & historic toponyms",
            "Areal & Dasymetric census harmonization across changing boundaries"
        ],
        "equation_ids": ["area-percent", "population-density"],
        "method_ids": ["dasymetric", "reproject", "georeferencing"],
        "workflow_ids": ["HG-W09"],
        "critical_constraints": {
            "scientific": [
                "H-A16: Declare homogeneous-density assumption on simple areal interpolation and recommend dasymetric refinement when ancillary land cover exists.",
                "H-A17: Attach uncertainty bounds to pre-digital historical map georeferencing without RMSE/original CRS; never force modern borders onto historic polities."
            ],
            "privacy_and_licensing": [
                "Attribute Pleiades (CC-BY-3.0) and verify Public Domain vs copyrighted archival scanned maps."
            ]
        },
        "gate_ids": ["H-A16", "H-A17"],
        "recommended_skills": ["cartographic-symbolization", "geospatial-data-inspection", "map-analysis", "source-verification"],
        "terminology_seeds": ["HGIS", "georeferencing", "areal interpolation", "dasymetric mapping", "toponymy", "valid_from"],
        "source_candidates": [
            {"source_id": "pleiades", "license": "CC-BY-3.0", "disposition": "IMPORT", "url": "https://pleiades.stoa.org/downloads"},
            {"source_id": "world-historical-gazetteer", "license": "CC-BY-SA-Verify", "disposition": "REFERENCE", "url": "https://whgazetteer.org/"},
            {"source_id": "wikidata", "license": "CC0-1.0", "disposition": "IMPORT", "url": "https://www.wikidata.org/"}
        ],
        "routing_keywords_ar": ["الجغرافيا التاريخية", "الخرائط التاريخية", "تطور الحدود", "التوبونيميا", "أسماء الأماكن التاريخية", "الاستيفاء المساحي", "التمثيل الداسيمتري", "التعداد القديم"],
        "routing_keywords_en": ["historical geography", "hgis", "historical map", "areal interpolation", "dasymetric", "toponymy", "boundary evolution", "pleiades"]
    },
    {
        "pack_id": "DP-09",
        "schema_version": "1.0.0",
        "title_ar": "الجغرافيا الثقافية والاجتماعية والحضرية السلوكية والخدمات",
        "title_en": "Cultural, Social, Urban Behavioral & Services Geography",
        "primary_domain": "urban_population_services",
        "subdomains": ["residential-segregation", "spatial-environmental-justice", "urban-heat-island", "pgis-toponymy"],
        "core_indicators": [
            "Duncan Dissimilarity Index & Theil Entropy Index",
            "Spatial & environmental justice service gap",
            "Surface UHI (SUHI from LST) vs Canopy Air UHI (CLUHI) & UTCI",
            "Participatory GIS (PGIS) & linguistic/cultural toponymy"
        ],
        "equation_ids": ["dissimilarity-index", "two-step-floating-catchment", "population-density", "dependency-ratio"],
        "method_ids": ["urban_growth", "service_coverage", "equity_groups", "nearest_school"],
        "workflow_ids": ["HG-W10", "HG-W11"],
        "critical_constraints": {
            "scientific": [
                "H-A18: Strictly distinguish satellite Land Surface Temperature (LST / SUHI) from pedestrian ambient air temperature (CLUHI) or UTCI.",
                "Report MAUP unit-size sensitivity alongside segregation and equity indices."
            ],
            "privacy_and_licensing": [
                "Protect PGIS, questionnaire, and minority community identities; check WorldPop & CAPMAS terms before bundling."
            ]
        },
        "gate_ids": ["H-A03", "H-A18"],
        "recommended_skills": ["spatial-statistics", "remote-sensing-analysis", "field-research", "arabic-geographic-academic-writing"],
        "terminology_seeds": ["dissimilarity index", "spatial justice", "SUHI", "CLUHI", "UTCI", "PGIS", "segregation"],
        "source_candidates": [
            {"source_id": "capmas", "license": "National-Official-Portal-Terms", "disposition": "REFERENCE", "url": "https://www.capmas.gov.eg/"},
            {"source_id": "hdx", "license": "Per-Dataset-Open", "disposition": "LOCAL_OPTIONAL", "url": "https://data.humdata.org/"},
            {"source_id": "ghsl-jrc", "license": "CC-BY-4.0", "disposition": "LOCAL_OPTIONAL", "url": "https://human-settlement.emergency.copernicus.eu/"},
            {"source_id": "worldpop", "license": "CC-BY-4.0-Per-Layer", "disposition": "LOCAL_OPTIONAL", "url": "https://www.worldpop.org/"}
        ],
        "routing_keywords_ar": ["الجغرافيا الحضرية", "الاجتماعية", "الثقافية", "العزل السكني", "العدالة المكانية", "العدالة البيئية", "الجزيرة الحرارية الحضرية", "حرارة سطح الأرض", "الخدمات", "التخطيط الحضري"],
        "routing_keywords_en": ["urban geography", "social geography", "cultural geography", "segregation", "dissimilarity index", "spatial justice", "suhi", "cluhi", "urban heat island", "pgis"]
    },
    {
        "pack_id": "DP-10",
        "schema_version": "1.0.0",
        "title_ar": "النقل والطيران والبيئات المتخصصة والإقليمية التكاملية",
        "title_en": "Transport, Aviation, Arid/Cryosphere & Integrated Regional Geography",
        "primary_domain": "transport_aviation_mobility",
        "subdomains": ["transport-networks-gtfs", "aviation-airac-adsb", "arid-desertification", "cryosphere-snow", "regional-synthesis"],
        "core_indicators": [
            "Network topology Alpha, Beta, Gamma & Detour Index",
            "GTFS transit schedules & travel-time isochrones",
            "Aviation airspace (FIR/TMA/AIRAC vs crowdsourced ADS-B)",
            "UNESCO Aridity Index (AI = P/PET) & SPI/SPEI",
            "Normalized Difference Snow Index (NDSI) & Permafrost"
        ],
        "equation_ids": ["transport-detour-index", "network-gamma-connectivity", "aridity-index-unesco", "ndsi-snow-index"],
        "method_ids": ["network_cost", "weak_components", "shortest_path", "daily_climate"],
        "workflow_ids": ["HG-W12", "HG-W13", "HG-W14", "HG-W15", "HG-W16"],
        "critical_constraints": {
            "scientific": [
                "H-A19: Abstain from computing travel-time isochrones on speedless road networks unless explicit assumed speeds are declared.",
                "H-A20: Separate volunteer/academic aviation feeds (OurAirports/OpenSky) from official certified AIRAC navigation bulletins.",
                "H-A21: Require cloud and topographic shadow masking before NDSI snow/ice mapping in mountains.",
                "H-A22: Reject environmental determinism in regional geography; require measurable interactive socioeconomic & physical explanations."
            ],
            "privacy_and_licensing": [
                "Isolate non-commercial openAIP (CC-BY-NC-SA), OpenSky academic, and WorldClim non-commercial datasets from MIT archives."
            ]
        },
        "gate_ids": ["H-A19", "H-A20", "H-A21", "H-A22"],
        "recommended_skills": ["network-analysis", "remote-sensing-analysis", "data-source-discovery", "research-planning"],
        "terminology_seeds": ["Detour index", "Gamma index", "isochrone", "AIRAC", "Aridity index", "NDSI", "permafrost", "environmental determinism"],
        "source_candidates": [
            {"source_id": "ourairports", "license": "CC0-1.0", "disposition": "IMPORT", "url": "https://ourairports.com/data/"},
            {"source_id": "faa-nasr", "license": "Public Domain", "disposition": "LOCAL_OPTIONAL", "url": "https://www.faa.gov/"},
            {"source_id": "nsidc", "license": "NSIDC-Data-Policies", "disposition": "LOCAL_OPTIONAL", "url": "https://nsidc.org/"},
            {"source_id": "openaip", "license": "CC-BY-NC-SA", "disposition": "LOCAL_OPTIONAL", "url": "https://www.openaip.net/"}
        ],
        "routing_keywords_ar": ["النقل", "شبكة الطرق", "الطيران", "المطارات", "المجال الجوي", "إيزوكرون", "البيئات الجافة", "التصحر", "القحولة", "الجليد", "الكرايوسفير", "الثلوج", "الجغرافيا الإقليمية", "الحتمية البيئية"],
        "routing_keywords_en": ["transport geography", "aviation", "airspace", "airac", "ads-b", "gtfs", "isochrone", "detour index", "arid", "aridity index", "cryosphere", "ndsi", "permafrost", "regional geography", "environmental determinism"]
    }
]

GEOSCIENCE_TRACKS = [
    {"track_id": "G-01", "name_ar": "علم المعادن والبلورات", "name_en": "Mineralogy & Crystallography", "extended_target": 650, "workflows": ["GEO-W06", "GEO-W09"], "core_topics": ["crystal systems", "cleavage", "Mohs hardness", "silicates", "XRD/optical properties"]},
    {"track_id": "G-02", "name_ar": "علم الصخور والوصف الصخري", "name_en": "Petrology & Petrography", "extended_target": 750, "workflows": ["GEO-W02", "GEO-W05"], "core_topics": ["igneous", "sedimentary", "metamorphic", "facies", "thin sections", "fabric"]},
    {"track_id": "G-03", "name_ar": "الجيولوجيا التركيبية والتكتونية", "name_en": "Structural Geology & Tectonics", "extended_target": 650, "workflows": ["GEO-W03", "GEO-W04", "GEO-W05"], "core_topics": ["faults", "folds", "joints", "stress/strain", "strike/dip/plunge", "plate tectonics"]},
    {"track_id": "G-04", "name_ar": "الطباقية والتأريخ الجيولوجي", "name_en": "Stratigraphy & Geochronology", "extended_target": 650, "workflows": ["GEO-W11"], "core_topics": ["lithostratigraphy", "chronostratigraphy", "unconformities", "correlation", "radiometric dating", "ICS GSSP"]},
    {"track_id": "G-05", "name_ar": "الرسوبيات وتحليل الأحواض", "name_en": "Sedimentology & Basin Analysis", "extended_target": 450, "workflows": ["GEO-W11"], "core_topics": ["sedimentary facies", "grain size/sorting", "depositional environments", "diagenesis", "basin subsidence"]},
    {"track_id": "G-06", "name_ar": "الحفريات والجيولوجيا التاريخية", "name_en": "Paleontology & Historical Geology", "extended_target": 300, "workflows": ["GEO-W11"], "core_topics": ["index fossils", "biostratigraphy", "paleoecology", "paleogeography"]},
    {"track_id": "G-07", "name_ar": "الجيولوجيا الاقتصادية والمعدنية والبترولية", "name_en": "Economic, Mineral & Petroleum Geology", "extended_target": 550, "workflows": ["GEO-W06", "GEO-W13"], "core_topics": ["mineralization", "ore systems", "prospectivity", "CRIRSCO resource vs reserve", "source/reservoir/cap rock"]},
    {"track_id": "G-08", "name_ar": "الجيولوجيا الهندسية والجيوتقنية", "name_en": "Engineering & Geotechnical Geology", "extended_target": 400, "workflows": ["GEO-W07", "GEO-W15"], "core_topics": ["RQD", "rock mass classification", "slope instability", "discontinuities", "borehole geotechnics"]},
    {"track_id": "G-09", "name_ar": "الهيدروجيولوجيا", "name_en": "Hydrogeology", "extended_target": 450, "workflows": ["GEO-W08"], "core_topics": ["confined/unconfined aquifers", "hydraulic head", "porosity vs permeability", "transmissivity", "pumping tests"]},
    {"track_id": "G-10", "name_ar": "الجيوفيزياء", "name_en": "Geophysics", "extended_target": 450, "workflows": ["GEO-W10"], "core_topics": ["seismic reflection/refraction", "gravity", "magnetics", "ERT", "GPR", "inversion"]},
    {"track_id": "G-11", "name_ar": "الجيوكيمياء", "name_en": "Geochemistry", "extended_target": 400, "workflows": ["GEO-W09"], "core_topics": ["trace elements", "isotopes", "XRD/XRF/ICP-MS", "LOD/LOQ QA/QC", "geochemical anomaly"]},
    {"track_id": "G-12", "name_ar": "الجيولوجيا البيئية والمخاطر", "name_en": "Environmental Geology & Geohazards", "extended_target": 400, "workflows": ["GEO-W07", "GEO-W14", "GEO-W17"], "core_topics": ["earthquakes", "volcanoes", "landslides", "subsidence", "karst/sinkholes", "contamination"]},
    {"track_id": "G-13", "name_ar": "الجيولوجيا البحرية والساحلية والرباعية", "name_en": "Marine, Coastal & Quaternary Geology", "extended_target": 350, "workflows": ["GEO-W12", "GEO-W16"], "core_topics": ["marine terraces", "Quaternary sediments", "sea-level change", "alluvial fans", "coastal tectonics"]},
    {"track_id": "G-14", "name_ar": "الجيولوجيا الرقمية والاستشعار والتكامل مع GIS", "name_en": "Digital Geology, Spectral RS & GIS Integration", "extended_target": 550, "workflows": ["GEO-W01", "GEO-W02", "GEO-W03", "GEO-W06", "GEO-W18"], "core_topics": ["GeoSciML", "GeMS", "lineaments", "spectral unmixing", "3D geological modeling"]}
]


def main() -> dict:
    existing_skills = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir() and (p / "SKILL.md").is_file()}
    dom_dir = ROOT / "knowledge/domains"
    dom_dir.mkdir(parents=True, exist_ok=True)
    registry_entries = []

    for pack in DOMAIN_PACKS:
        errs = validate_record_against_contract(pack, "domain-pack.schema.json")
        if errs:
            raise ValueError(f"{pack['pack_id']} schema validation failed: {errs}")
        bad_skills = [s for s in pack["recommended_skills"] if s not in existing_skills]
        if bad_skills:
            raise ValueError(f"{pack['pack_id']} references unknown skills: {bad_skills}")

        file_rel = f"knowledge/domains/{pack['pack_id']}.json"
        (ROOT / file_rel).write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        registry_entries.append({
            "pack_id": pack["pack_id"],
            "title_ar": pack["title_ar"],
            "title_en": pack["title_en"],
            "primary_domain": pack["primary_domain"],
            "file_path": file_rel,
            "equation_ids": pack["equation_ids"],
            "workflow_ids": pack["workflow_ids"],
            "gate_ids": pack["gate_ids"],
            "recommended_skills": pack["recommended_skills"],
            "routing_keywords_ar": pack["routing_keywords_ar"],
            "routing_keywords_en": pack["routing_keywords_en"],
        })

    registry = {
        "schema_version": "1.0.0",
        "lazy_loading_policy": "Load only matched DP-xx or G-xx pack on demand; never bulk-inject unrelated packs into prompt context.",
        "domain_packs_count": len(registry_entries),
        "packs": registry_entries,
    }
    (dom_dir / "domain-registry.json").write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    geo_dir = ROOT / "knowledge/geoscience"
    geo_dir.mkdir(parents=True, exist_ok=True)
    tracks_payload = {
        "schema_version": "1.0.0",
        "extended_total_target": sum(t["extended_target"] for t in GEOSCIENCE_TRACKS),
        "tracks_count": len(GEOSCIENCE_TRACKS),
        "tracks": GEOSCIENCE_TRACKS,
    }
    (geo_dir / "tracks.json").write_text(json.dumps(tracks_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "domain_packs_built": len(registry_entries),
        "geoscience_tracks_built": len(GEOSCIENCE_TRACKS),
        "geoscience_extended_target": tracks_payload["extended_total_target"],
    }


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))

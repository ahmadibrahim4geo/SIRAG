# -*- coding: utf-8 -*-
"""Expand unified GeoLex, acronyms, non-equivalent relations, and shared glossary with v2.0 concepts (§4.3, §11.1, §11.2)."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.governance import check_license_gate, validate_record_against_contract

CONCEPTS_PATH = ROOT / "knowledge/geolex/concepts.jsonl"
ACRONYMS_PATH = ROOT / "knowledge/geolex/acronyms.json"
RELATIONS_PATH = ROOT / "knowledge/geolex/relations.json"
SUMMARY_PATH = ROOT / "knowledge/geolex/summary.json"
GLOSSARY_PATH = ROOT / "knowledge/translation/shared_glossary.json"

# (slug, primary_domain, subdomain, en, ar, evidence_status, source_id, locator, license_status, units, formula, not_eq, extra_langs, notes)
V2_CONCEPTS = [
    # §11.2 Direct Verified UNESCO Thesaurus Entries (CC BY-SA 3.0 IGO)
    ("hydrogeology", "geology_earth_sciences", "groundwater_hydrogeology", "Hydrogeology", "علم المياه الجوفية",
     "OFFICIAL_DIRECT", "unesco-thesaurus", "https://vocabularies.unesco.org/unesco/ar/page/concept11444", "redistributable",
     None, None, ["sirag:geolex:hydrology", "sirag:geolex:hydraulics"],
     {"fr": "hydrogéologie", "es": "hidrogeología", "de": "Hydrogeologie"},
     "Direct verified UNESCO Thesaurus Arabic label (CC BY-SA 3.0 IGO, verified 2026-12-05)."),
    ("groundwater", "hydrology_water_resources", "groundwater_hydrogeology", "Groundwater", "مياه جوفية",
     "OFFICIAL_DIRECT", "unesco-thesaurus", "https://vocabularies.unesco.org/unesco/ar/page/concept1888", "redistributable",
     None, None, ["sirag:geolex:surface-water"],
     {"fr": "eaux souterraines", "es": "aguas subterráneas", "de": "Grundwasser"},
     "Direct verified UNESCO Thesaurus Arabic label (CC BY-SA 3.0 IGO, verified 2026-12-05). Note academic prose article 'المياه الجوفية'."),
    ("hydrology", "hydrology_water_resources", "surface_hydrology", "Hydrology", "علم المياه",
     "OFFICIAL_DIRECT", "unesco-thesaurus", "https://vocabularies.unesco.org/unesco/ar/page/concept188", "redistributable",
     None, None, ["sirag:geolex:hydraulics", "sirag:geolex:hydrogeology"],
     {"fr": "hydrologie", "es": "hidrología", "de": "Hydrologie"},
     "Direct verified UNESCO Thesaurus Arabic label (CC BY-SA 3.0 IGO, verified 2026-12-05). Distinct from hydraulics."),

    # §4.3 & §11.1 GeoAI, ML & IoT Concepts (SIRAG_PREFERRED / PROVISIONAL — never labeled OFFICIAL_DIRECT)
    ("geoai-v2", "geocomputing_geoai", "geoai", "GeoAI", "الذكاء الاصطناعي الجيومكاني",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Also acceptable: الذكاء الاصطناعي الجغرافي المكاني."),
    ("foundation-model", "geocomputing_geoai", "geoai", "Foundation model", "نموذج تأسيسي",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:baseline-model"], {}, "Distinguish from task-specific baseline."),
    ("vector-embedding", "geocomputing_geoai", "geoai", "Embedding", "التضمين (التمثيل المتجهي)",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Vector representation; do not translate as data integration without context."),
    ("spatial-cross-validation", "geocomputing_geoai", "spatial_validation", "Spatial cross-validation", "التحقق المتقاطع المكاني",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:random-split"], {}, "CV in spatial ML is never curriculum vitae."),
    ("spatial-leakage", "geocomputing_geoai", "spatial_validation", "Spatial leakage", "تسرّب المعلومات المكاني",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Occurs when spatial autocorrelation leaks between train and test splits."),
    ("explainability-xai", "geocomputing_geoai", "xai", "Explainability", "قابلية التفسير",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, ["sirag:geolex:causal-inference"], {}, "Model feature attribution is not causal proof."),
    ("provenance-lineage", "spatial_db_webgis", "lineage", "Data provenance and lineage", "منشأ البيانات الموثق وتتبع مسارها",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Keep provenance and transformation lineage distinct."),
    ("aiot-spatial", "geocomputing_geoai", "iot_aiot", "AIoT", "الذكاء الاصطناعي للأشياء",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:internet-of-things"], {}, "Distinct from base IoT infrastructure."),
    ("ogc-datastream-observation", "spatial_db_webgis", "iot_sensorthings", "Datastream / Observation", "تدفق بيانات / رصدة رصدية",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Per OGC SensorThings conceptual model."),
    ("prompt-injection", "geocomputing_geoai", "agent_security", "Prompt injection", "حقن التعليمات",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Untrusted instructions embedded in retrieved documents or payloads."),
    ("knowledge-graph-geo", "geocomputing_geoai", "geo_nlp", "Knowledge graph", "رسم بياني معرفي",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Entities, typed relations, and source provenance."),

    # §4.3 & §11.1 Groundwater & Hydrogeology
    ("aquitard-v2", "hydrology_water_resources", "groundwater_hydrogeology", "Aquitard", "طبقة ضعيفة النفاذية مائية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:aquifer"], {}, "Low-permeability confining/retarding unit; avoid literal calque."),
    ("water-table-unconfined", "hydrology_water_resources", "groundwater_hydrogeology", "Water table", "سطح المياه الجوفية الحر",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "m", None, ["sirag:geolex:potentiometric-surface"], {}, "Free water surface; distinct from potentiometric surface of a confined aquifer."),
    ("potentiometric-surface", "hydrology_water_resources", "groundwater_hydrogeology", "Potentiometric surface", "سطح الجهد الهيدروليكي / السطح البيزومتري",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", "m", None, ["sirag:geolex:water-table-unconfined"], {}, "Distinct from unconfined water table."),
    ("hydraulic-head", "hydrology_water_resources", "groundwater_hydrogeology", "Hydraulic head", "الرأس الهيدروليكي / المنسوب الهيدروليكي",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "m", "h = z + p/(rho*g)", [], {}, "Measured relative to explicit vertical datum; distinct from depth-to-water."),
    ("hydraulic-conductivity", "hydrology_water_resources", "groundwater_hydrogeology", "Hydraulic conductivity", "التوصيلية الهيدروليكية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "m/s (L/T)", "q = -K * dh/dl", ["sirag:geolex:intrinsic-permeability"], {}, "Fluid- and medium-dependent L/T; distinct from intrinsic permeability L^2."),
    ("intrinsic-permeability", "geology_earth_sciences", "hydrogeology", "Intrinsic permeability", "النفاذية الجوهرية",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", "m^2 (L^2)", None, ["sirag:geolex:hydraulic-conductivity"], {}, "Rock-matrix property L^2, independent of fluid viscosity/density."),
    ("transmissivity-gw", "hydrology_water_resources", "groundwater_hydrogeology", "Transmissivity", "معامل الناقلية المائية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "m^2/day (L^2/T)", "T = K * b", [], {}, "Integrated hydraulic conductivity over saturated thickness b."),
    ("storativity-gw", "hydrology_water_resources", "groundwater_hydrogeology", "Storativity", "معامل التخزين",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "dimensionless", "S = Ss * b", ["sirag:geolex:specific-yield"], {}, "Confined storage coefficient."),
    ("specific-yield", "hydrology_water_resources", "groundwater_hydrogeology", "Specific yield", "العطاء النوعي",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "dimensionless", None, ["sirag:geolex:specific-storage"], {}, "Drainable porosity of an unconfined aquifer."),
    ("specific-storage", "hydrology_water_resources", "groundwater_hydrogeology", "Specific storage", "التخزين النوعي",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "1/m (1/L)", None, ["sirag:geolex:specific-yield"], {}, "Elastic storage per unit aquifer volume per unit head decline."),
    ("drawdown-gw", "hydrology_water_resources", "groundwater_hydrogeology", "Drawdown", "الهبوط في المنسوب",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "m", "s = h0 - h(t)", ["sirag:geolex:land-subsidence"], {}, "Head decline relative to baseline; distinct from land subsidence."),
    ("pumping-test", "hydrology_water_resources", "groundwater_hydrogeology", "Pumping test", "اختبار الضخ",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Distinguish constant-rate, step-drawdown, and recovery tests."),
    ("well-screen", "hydrology_water_resources", "groundwater_hydrogeology", "Well screen", "مصفاة البئر",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", "m", None, [], {}, "Slotted intake interval of a borehole."),
    ("saltwater-intrusion", "hydrology_water_resources", "groundwater_hydrogeology", "Saltwater intrusion", "تداخل المياه المالحة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:soil-salinity"], {}, "Coastal saline wedge movement; distinct from general soil salinization."),
    ("dewatering-gw", "hydrology_water_resources", "groundwater_hydrogeology", "Dewatering", "نزح المياه الجوفية",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:stormwater-drainage"], {}, "Temporary groundwater lowering for excavation; distinct from stormwater drainage."),
    ("confined-aquifer", "hydrology_water_resources", "groundwater_hydrogeology", "Confined aquifer", "خزان جوفي محصور",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, ["sirag:geolex:unconfined-aquifer", "sirag:geolex:perched-aquifer"], {}, "Bounded above and below by low-permeability beds under pressure."),
    ("unconfined-aquifer", "hydrology_water_resources", "groundwater_hydrogeology", "Unconfined aquifer", "خزان جوفي غير محصور (حر)",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, ["sirag:geolex:confined-aquifer"], {}, "Bounded at top by a free water table."),
    ("perched-aquifer", "hydrology_water_resources", "groundwater_hydrogeology", "Perched aquifer", "خزان جوفي معلق",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, ["sirag:geolex:confined-aquifer"], {}, "Localized saturated zone separated from regional water table."),
    ("effective-porosity", "geology_earth_sciences", "hydrogeology", "Effective porosity", "المسامية الفعالة",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", "dimensionless", None, [], {}, "Interconnected void fraction participating in fluid flow."),
    ("hydraulic-gradient", "hydrology_water_resources", "groundwater_hydrogeology", "Hydraulic gradient", "التدرج الهيدروليكي",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "dimensionless (m/m)", "i = dh/dl", [], {}, "Change in hydraulic head per unit flow distance."),
    ("specific-capacity", "hydrology_water_resources", "groundwater_hydrogeology", "Specific capacity", "السعة النوعية للبئر",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", "m^2/day", "Sc = Q / s", ["sirag:geolex:specific-yield"], {}, "Well yield per unit drawdown; distinct from aquifer specific yield."),
    ("cone-of-depression", "hydrology_water_resources", "groundwater_hydrogeology", "Cone of depression", "مخروط الهبوط",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Radial head-lowering surface around a pumping well."),
    ("groundwater-depletion", "hydrology_water_resources", "groundwater_hydrogeology", "Groundwater depletion", "استنزاف المياه الجوفية",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Persistent storage loss where discharge exceeds recharge."),
    ("managed-aquifer-recharge", "hydrology_water_resources", "groundwater_hydrogeology", "Managed aquifer recharge (MAR)", "التغذية المدارة للخزانات الجوفية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Intentional recharge requiring water quality and hydraulic monitoring."),
    ("groundwater-vulnerability", "hydrology_water_resources", "groundwater_hydrogeology", "Groundwater vulnerability", "قابلية المياه الجوفية للتلوث / هشاشتها",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Index susceptibility (e.g. DRASTIC) is not proof of contamination."),
    ("solute-transport", "hydrology_water_resources", "groundwater_hydrogeology", "Solute transport", "انتقال المذاب",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", "mg/L", None, [], {}, "Advection, mechanical dispersion, diffusion, and reaction."),
    ("hydraulic-anisotropy", "hydrology_water_resources", "groundwater_hydrogeology", "Hydraulic anisotropy", "تباين الخواص الهيدروليكية بحسب الاتجاه",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Directional dependence of hydraulic conductivity tensor K."),
    ("hydrogeochemistry", "geology_earth_sciences", "geochemistry", "Hydrogeochemistry", "الهيدروجيوكيمياء / الكيمياء الجيولوجية للمياه",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Water-rock chemical interactions, major ions, and redox."),
    ("residence-time-gw", "hydrology_water_resources", "groundwater_hydrogeology", "Residence time", "زمن المكوث",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", "years", None, [], {}, "Modeled subsurface water age dependent on tracer assumptions."),
    ("environmental-tracer", "hydrology_water_resources", "groundwater_hydrogeology", "Environmental tracer", "متتبع بيئي",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Isotopes or dissolved gases used to infer recharge/flow paths."),
    ("transboundary-aquifer", "political_electoral_geography", "water_governance", "Transboundary aquifer", "خزان جوفي عابر للحدود",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Hydrogeological extent across borders does not imply legal allocation."),
    ("land-subsidence", "soils_environment_hazards", "geohazards", "Land subsidence", "الهبوط الأرضي",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "mm/yr", None, ["sirag:geolex:drawdown-gw"], {}, "Compaction of aquitards/surface elevation drop; distinct from water drawdown."),
    ("conceptual-model-hydro", "hydrology_water_resources", "groundwater_hydrogeology", "Conceptual model", "النموذج المفاهيمي",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Explicit hydrostratigraphic boundaries, sources, sinks, and uncertainty."),
    ("parameter-identifiability", "statistics_research_methods", "calibration", "Parameter identifiability", "قابلية تعيين المعلمات",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Addresses equifinality and non-uniqueness in model calibration."),

    # §4.3 & §11.1 Surface Hydrology, Hydraulics & Drainage
    ("hydraulics-engineering", "hydrology_water_resources", "hydraulics", "Hydraulics", "علم حركة الموائع / الهيدروليكا",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:hydrology"], {}, "Distinct from catchment hydrology."),
    ("idf-curve", "hydrology_water_resources", "surface_hydrology", "IDF curve", "منحنى الشدة–المدة–التكرار",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "mm/h vs min", None, [], {}, "Must preserve station, record period, and jurisdiction."),
    ("return-period-aep", "hydrology_water_resources", "surface_hydrology", "Return period / AEP", "فترة التكرار / احتمال التجاوز السنوي",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "years / probability", "P(AEP) = 1 / T", [], {}, "Stationarity assumption; never promise an event every T years."),
    ("hydrograph-hyetograph", "hydrology_water_resources", "surface_hydrology", "Hydrograph / Hyetograph", "منحنى التصريف الزمني / مخطط المطر الزمني",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "m^3/s vs mm/h", None, [], {}, "Discharge time series vs rainfall intensity/depth time series."),
    ("time-of-concentration", "hydrology_water_resources", "surface_hydrology", "Time of concentration", "زمن التركّز",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "min or h", None, [], {}, "Report empirical method (Kirpich, SCS) and parameters."),
    ("curve-number-cn", "hydrology_water_resources", "surface_hydrology", "Curve number (CN)", "رقم المنحنى (CN)",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "dimensionless (0-100)", "S = 25400/CN - 254", ["sirag:geolex:rational-runoff-c"], {}, "Never equate NRCS Curve Number CN with Rational coefficient C."),
    ("culvert-structure", "hydrology_water_resources", "hydraulics", "Culvert", "عبّارة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Box or circular conduit under road/embankment; check inlet/outlet control."),
    ("stormwater-drainage", "hydrology_water_resources", "hydraulics", "Stormwater drainage", "تصريف مياه الأمطار",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:sanitary-sewer"], {}, "Distinct from sanitary wastewater network."),
    ("invert-level-crown", "hydrology_water_resources", "hydraulics", "Invert level / Crown", "منسوب قاع الأنبوب الداخلي / تاج الأنبوب",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "m (vertical datum)", None, [], {}, "Requires unified vertical datum."),
    ("hgl-egl", "hydrology_water_resources", "hydraulics", "HGL / EGL", "خط الميل الهيدروليكي / خط الطاقة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "m", "EGL = HGL + v^2/(2g)", [], {}, "Never confuse hydraulic grade line with ground elevation."),
    ("freeboard-hydraulics", "hydrology_water_resources", "hydraulics", "Freeboard", "الخلوص الرأسي الآمن",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "m", None, [], {}, "Governed by applicable local code edition; no universal default."),
    ("detention-retention", "hydrology_water_resources", "hydraulics", "Detention / Retention", "احتجاز مؤقت / استبقاء أو تخزين",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", "m^3", None, [], {}, "Verify exact jurisdictional terminology before design."),
    ("flood-hazard-vs-risk", "soils_environment_hazards", "floods", "Flood hazard / Flood risk", "خطر الفيضان / مخاطر الفيضان",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, ["sirag:geolex:flow-accumulation"], {}, "Hazard != Risk (exposure + vulnerability); DEM flow accumulation is neither."),
    ("suds-lid", "hydrology_water_resources", "hydraulics", "SuDS / LID", "نظم التصريف المستدام / التنمية منخفضة الأثر",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Nature-based urban stormwater interventions."),
    ("backwater-surcharge", "hydrology_water_resources", "hydraulics", "Backwater / Surcharge", "تأثير المياه الراجعة / جريان مضغوط",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Downstream boundary control and pressurized pipe surcharge."),

    # §11.1 Human, Physical, Geology & Research Integrity Concepts
    ("spatial-epidemiology", "medical_health_geography", "epidemiology", "Spatial epidemiology", "علم الوبائيات المكاني",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Distinct from broader health service geography."),
    ("age-standardized-rate", "medical_health_geography", "epidemiology", "Age-standardized rate", "معدل موحد حسب العمر",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", "per 100,000", None, [], {}, "Specify standard reference population."),
    ("crime-geography", "urban_population_services", "crime_geography", "Crime geography", "جغرافية الجريمة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Aggregate spatial patterns; never infer individual criminality or target individuals."),
    ("underreporting-bias", "statistics_research_methods", "bias", "Underreporting bias", "انحياز نقص الإبلاغ",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Distinguish recorded incidents from true incidence."),
    ("spatial-justice", "urban_population_services", "social_geography", "Spatial justice", "العدالة المكانية",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Equitable spatial distribution of services, burdens, and opportunities."),
    ("deprivation-index", "urban_population_services", "social_geography", "Deprivation index", "مؤشر الحرمان",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Composite index requiring transparent weights and indicators."),
    ("catchment-area-services", "urban_population_services", "services", "Service catchment area", "نطاق خدمة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, ["sirag:geolex:watershed-delineation"], {}, "Service market/access area; distinct from natural drainage watershed."),
    ("network-impedance", "transport_aviation_mobility", "networks", "Network impedance", "ممانعة الشبكة / تكلفة اجتيازها",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", "min or m", None, [], {}, "Travel time, distance, or generalized cost along directed edges."),
    ("relative-sea-level-rise", "marine_coastal_geography", "coastal", "Relative sea-level rise", "ارتفاع مستوى سطح البحر النسبي",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", "mm/yr", None, [], {}, "Combines eustatic sea-level rise and local vertical land motion."),
    ("uncertainty-scientific", "statistics_research_methods", "uncertainty", "Uncertainty", "عدم اليقين",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {"fr": "incertitude", "es": "incertidumbre", "de": "Unsicherheit"}, "Broader than known measurement error alone."),
    ("remote-sensing-v2", "remote_sensing", "earth_observation", "Remote sensing", "الاستشعار عن بُعد",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {"fr": "télédétection", "es": "teledetección", "de": "Fernerkundung"}, "Distinct from in-situ field surveying alone."),
    ("research-gap", "statistics_research_methods", "methodology", "Research gap", "فجوة بحثية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Requires multi-source literature evidence; never inferred from zero hits in one search."),
    ("claim-evidence-ledger", "statistics_research_methods", "integrity", "Claim–evidence ledger", "سجل الادعاءات والأدلة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Maps every material claim to exact source locator and verification status."),

    # Additional §4.3 & §11.1 missing distinct terms & short-form disambiguations
    ("internet-of-things-v2", "geocomputing_geoai", "iot_aiot", "IoT", "إنترنت الأشياء",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:aiot-spatial"], {}, "Connected sensing devices without autonomous edge/AI inference; distinct from AIoT."),
    ("sensorthings-ogc", "spatial_db_webgis", "iot_sensorthings", "SensorThings", "واجهة SensorThings لرصد المستشعرات",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "OGC SensorThings API v1.x/v2.x read-only Thing/Datastream/Observation data model."),
    ("alphaearth-foundations", "geocomputing_geoai", "geoai_embeddings", "AlphaEarth", "تمثيلات AlphaEarth التأسيسية",
     "PROVISIONAL", "sirag-original", "v2.0 §8.2", "redistributable", None, None, [], {}, "64-D annual Earth embeddings quantized int8 using exact sign(q)*(q/127.5)^2 dequantization and -128 mask."),
    ("spatial-cv-alias", "geocomputing_geoai", "spatial_validation", "Spatial CV", "التحقق المتقاطع المكاني (Spatial CV)",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:random-split"], {}, "Spatial block/buffer cross-validation; CV never means curriculum vitae."),
    ("data-lineage-v2", "spatial_db_webgis", "lineage", "Lineage", "تتبع مسار البيانات وتحولاتها",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, ["sirag:geolex:provenance-lineage"], {}, "Records processing transforms, CRS/unit conversions, and script provenance."),
    ("ogc-datastream", "spatial_db_webgis", "iot_sensorthings", "Datastream", "تدفق بيانات رصدية",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "OGC SensorThings grouping of Observations by ObservedProperty, Sensor, and UnitOfMeasurement."),
    ("gazetteer-places", "gis_spatial_analysis", "gazetteer", "Gazetteer", "معجم الأسماء الجغرافية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Binds toponyms to coordinates, temporal validity, and feature types; never confuse with geology units (G-A04)."),
    ("stormwater-outfall", "hydrology_water_resources", "hydraulics", "Outfall", "مصب تصريف",
     "PROVISIONAL", "sirag-original", "v2.0 §4.3", "redistributable", None, None, [], {}, "Downstream discharge boundary requiring tailwater/tidal boundary condition verification."),
    ("storm-sewer-network", "hydrology_water_resources", "hydraulics", "Storm sewer", "شبكة تصريف مياه الأمطار",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, ["sirag:geolex:sanitary-sewer"], {}, "Dedicated rainwater conveyance network; distinct from sanitary sewer."),
    ("design-storm-hydro", "hydrology_water_resources", "surface_hydrology", "Design storm", "العاصفة المطرية التصميمية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "mm", None, [], {}, "Synthetic/IDF hyetograph defined by local authority temporal distribution and return period."),
    ("roughness-manning-n", "hydrology_water_resources", "hydraulics", "Roughness coefficient", "معامل الخشونة (مانينغ)",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "s/m^(1/3)", "v = (1/n) * R^(2/3) * S^(1/2)", [], {}, "Declare formula (Manning/Darcy-Weisbach), units, and calibration basis."),
    ("watershed-delineation", "hydrology_water_resources", "surface_hydrology", "Watershed delineation", "تحديد حدود حوض التصريف",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, ["sirag:geolex:catchment-area-services"], {}, "Requires hydrologically conditioned DEM, verified CRS, and declared outlet pour point."),
    ("drainage-basin-v2", "hydrology_water_resources", "surface_hydrology", "Drainage basin", "حوض تصريف طبيعي",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §4.3", "redistributable", "km^2", None, ["sirag:geolex:catchment-area-services"], {}, "Natural topographic catchment draining toward a surface outlet."),
    ("stream-order-strahler", "geomorphology_terrain", "fluvial_morphometry", "Stream order", "رتبة المجرى",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "ordinal integer", None, [], {}, "Specify Strahler or Shreve ordering method and DEM accumulation threshold."),
    ("drainage-density-morph", "geomorphology_terrain", "fluvial_morphometry", "Drainage density", "كثافة التصريف",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "km/km^2", "Dd = sum(L) / A", [], {}, "Total stream channel length divided by drainage basin area."),
    ("basin-relief-morph", "geomorphology_terrain", "fluvial_morphometry", "Basin relief", "التضرس الحوضي",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", "m", "H = Z_max - Z_min", [], {}, "Maximum-to-outlet elevation difference across unified vertical datum."),
    ("alluvial-fan-geom", "geomorphology_terrain", "fluvial_morphometry", "Alluvial fan", "مروحة فيضية",
     "PROVISIONAL", "sirag-original", "v2.0 §5.1", "redistributable", None, None, [], {}, "Cone-shaped sediment deposit at mountain-front gradient break; active avulsion/flash-flood hazard."),
    ("baseflow-gw-surf", "hydrology_water_resources", "surface_hydrology", "Baseflow", "الجريان الأساسي (القاعدي)",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §6.3", "redistributable", "m^3/s", None, [], {}, "Sustained dry-weather streamflow supplied by groundwater discharge."),
    ("recharge-area-gw", "hydrology_water_resources", "groundwater_hydrogeology", "Recharge area", "منطقة تغذية الخزان الجوفي",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Verify with head/isotope measurements rather than unweighted overlay suitability maps alone."),
    ("sustainable-gw-mgmt", "hydrology_water_resources", "groundwater_hydrogeology", "Sustainable groundwater management", "الإدارة المستدامة للمياه الجوفية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Natural recharge rate does not automatically equal safe yield or sustainable abstraction."),
    ("mass-balance-hydro", "hydrology_water_resources", "water_balance", "Mass balance", "ميزان الكتلة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "m^3/year", "Inflow - Outflow = dS/dt", [], {}, "Verify closed control volume, matching units, and time step."),
    ("medical-geography", "medical_health_geography", "health_systems", "Medical geography", "الجغرافيا الطبية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Broad study of disease ecology, care access, and hazards; protect patient privacy (H-A01)."),
    ("health-geography", "medical_health_geography", "health_systems", "Health geography", "الجغرافيا الصحية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Emphasizes healthcare accessibility, place well-being, and social determinants beyond pathology."),
    ("disease-cluster", "medical_health_geography", "epidemiology", "Disease cluster", "تجمع مكاني لحالات مرضية",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Statistical spatial excess is exploratory; not causal proof without exposure and denominator control."),
    ("crime-hotspot", "urban_population_services", "crime_geography", "Crime hotspot", "بؤرة تركز الجرائم المسجلة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Depends on population at risk and reporting bias; never stigmatize neighborhoods."),
    ("crime-rate", "urban_population_services", "crime_geography", "Crime rate", "معدل الجريمة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "per 100,000", "Rate = Count / Population_at_risk * 100000", [], {}, "Requires explicit denominator, time window, and UNODC ICCS offense definition."),
    ("routine-activity-theory", "urban_population_services", "crime_geography", "Routine activity theory", "نظرية النشاط الروتيني",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Environmental criminology framework; macro/situational, never individual prediction."),
    ("spatial-segregation", "urban_population_services", "social_geography", "Spatial segregation", "الفصل المكاني",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Declare Dissimilarity or Isolation index formula and tract/census scale (MAUP)."),
    ("population-projection", "urban_population_services", "demography", "Population projection", "إسقاط سكاني",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "persons", None, [], {}, "Conditional demographic scenario (cohort-component); distinct from deterministic forecast."),
    ("location-quotient", "economic_industrial_energy", "regional_economics", "Location quotient", "معامل التوطن",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "ratio", "LQ = (E_ir/E_r)/(E_in/E_n)", [], {}, "Relative regional sectoral specialization; sensitive to reference region choice."),
    ("od-matrix-transport", "transport_aviation_mobility", "networks", "Origin–destination matrix", "مصفوفة المنشأ والوجهة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "trips or min", None, [], {}, "Requires directed network topology, turn/speed rules, and zone centroid handling."),
    ("urban-sprawl", "urban_population_services", "urban_geography", "Urban sprawl", "الزحف العمراني",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Declare explicit sprawl metric (Shannon entropy, leapfrog index, density gradient)."),
    ("urban-heat-island", "climate_arid_cryosphere", "urban_climate", "Urban heat island", "الجزيرة الحرارية الحضرية",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "degC or K", None, [], {}, "Distinguish Satellite Surface UHI (LST) from Canopy Layer Air UHI (weather stations)."),
    ("food-security", "agricultural_rural_geography", "food_systems", "Food security", "الأمن الغذائي",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Multidimensional availability, access, utilization, and stability; not crop yield alone."),
    ("soil-texture-v2", "soils_environment_hazards", "soil_science", "Soil texture", "قوام التربة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "% sand/silt/clay", None, [], {}, "Mineral particle-size fractions; distinct from soil structure (aggregation)."),
    ("soil-salinity-v2", "soils_environment_hazards", "soil_science", "Soil salinity", "ملوحة التربة",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "dS/m", None, [], {}, "Electrical conductivity ECe with specified saturation paste extract and 25 degC basis."),
    ("species-distribution-model", "biogeography_conservation", "sdm", "Species distribution model", "نموذج توزيع الأنواع",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Requires sampling-bias correction (e.g. GBIF road bias) and spatial block CV."),
    ("ecosystem-services", "biogeography_conservation", "ecology", "Ecosystem services", "خدمات النظم البيئية",
     "PROVISIONAL", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Declare valuation scope, biophysical boundary, and beneficiaries."),
    ("shoreline-retreat", "marine_coastal_geography", "coastal", "Shoreline retreat", "تراجع خط الشاطئ",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", "m/yr", None, [], {}, "Requires tidal datum (MHW/LAT), shoreline proxy, and image coregistration uncertainty."),
    ("mass-movement", "geomorphology_terrain", "slope_hazards", "Mass movement", "حركة المواد على المنحدرات",
     "SIRAG_PREFERRED", "sirag-original", "v2.0 §11.1", "redistributable", None, None, [], {}, "Classify mechanism (fall, slide, flow, creep); factor-of-safety depends on pore pressure."),
]

NEW_ACRONYMS = [
    {"acronym": "AEP", "expanded_en": "Annual Exceedance Probability", "expanded_ar": "احتمال التجاوز السنوي", "concept_id": "sirag:geolex:return-period-aep", "primary_domain": "hydrology_water_resources", "type": "initialism", "language": "en", "possible_meanings": ["P = 1/T under stationarity"], "disambiguation_note": "Preferred probabilistic complement to return period T.", "display_policy": "En + AR on first mention", "protected_span": True},
    {"acronym": "IDF", "expanded_en": "Intensity–Duration–Frequency", "expanded_ar": "منحنى الشدة–المدة–التكرار", "concept_id": "sirag:geolex:idf-curve", "primary_domain": "hydrology_water_resources", "type": "initialism", "language": "en", "possible_meanings": ["Rainfall IDF curve", "Inverse Document Frequency (NLP)"], "disambiguation_note": "Disambiguate rainfall hydrology vs NLP TF-IDF.", "display_policy": "Context-disambiguated", "protected_span": True},
    {"acronym": "CN", "expanded_en": "NRCS Runoff Curve Number", "expanded_ar": "رقم المنحنى للجريان السطحي", "concept_id": "sirag:geolex:curve-number-cn", "primary_domain": "hydrology_water_resources", "type": "initialism", "language": "en", "possible_meanings": ["Soil/landcover runoff index (0-100)"], "disambiguation_note": "Never equate with Rational runoff coefficient C.", "display_policy": "En + AR", "protected_span": True},
    {"acronym": "HGL", "expanded_en": "Hydraulic Grade Line", "expanded_ar": "خط الميل الهيدروليكي", "concept_id": "sirag:geolex:hgl-egl", "primary_domain": "hydrology_water_resources", "type": "initialism", "language": "en", "possible_meanings": ["Elevation + pressure head"], "disambiguation_note": "Distinct from Energy Grade Line (EGL) and ground surface.", "display_policy": "Protect Latin letters", "protected_span": True},
    {"acronym": "EGL", "expanded_en": "Energy Grade Line", "expanded_ar": "خط الطاقة الهيدروليكية", "concept_id": "sirag:geolex:hgl-egl", "primary_domain": "hydrology_water_resources", "type": "initialism", "language": "en", "possible_meanings": ["HGL + velocity head v^2/(2g)"], "disambiguation_note": "Always >= HGL.", "display_policy": "Protect Latin letters", "protected_span": True},
    {"acronym": "SuDS", "expanded_en": "Sustainable Drainage Systems", "expanded_ar": "نظم التصريف المستدام", "concept_id": "sirag:geolex:suds-lid", "primary_domain": "hydrology_water_resources", "type": "acronym", "language": "en", "possible_meanings": ["UK/European stormwater standard"], "disambiguation_note": "Compare regulatory definitions with LID.", "display_policy": "En + AR", "protected_span": True},
    {"acronym": "LID", "expanded_en": "Low Impact Development", "expanded_ar": "التنمية منخفضة الأثر", "concept_id": "sirag:geolex:suds-lid", "primary_domain": "hydrology_water_resources", "type": "initialism", "language": "en", "possible_meanings": ["Stormwater source controls"], "disambiguation_note": "North American stormwater paradigm; verify jurisdictional rules.", "display_policy": "En + AR", "protected_span": True},
    {"acronym": "MAR", "expanded_en": "Managed Aquifer Recharge", "expanded_ar": "التغذية المدارة للخزانات الجوفية", "concept_id": "sirag:geolex:managed-aquifer-recharge", "primary_domain": "hydrology_water_resources", "type": "initialism", "language": "en", "possible_meanings": ["Intentional groundwater replenishment"], "disambiguation_note": "Requires water quality and piezometric monitoring.", "display_policy": "En + AR", "protected_span": True},
    {"acronym": "GFM", "expanded_en": "Geospatial Foundation Model", "expanded_ar": "النموذج التأسيسي الجيومكاني", "concept_id": "sirag:geolex:foundation-model", "primary_domain": "geocomputing_geoai", "type": "initialism", "language": "en", "possible_meanings": ["Prithvi-EO-2.0, Clay, TerraMind, SatCLIP, AlphaEarth"], "disambiguation_note": "Never deploy without baseline ML comparison and license check.", "display_policy": "En + AR", "protected_span": True},
    {"acronym": "XAI", "expanded_en": "Explainable Artificial Intelligence", "expanded_ar": "الذكاء الاصطناعي القابل للتفسير", "concept_id": "sirag:geolex:explainability-xai", "primary_domain": "geocomputing_geoai", "type": "initialism", "language": "en", "possible_meanings": ["SHAP, permutation importance"], "disambiguation_note": "Attribution does not imply causal mechanism.", "display_policy": "En + AR", "protected_span": True},
    {"acronym": "ICCS", "expanded_en": "International Classification of Crime for Statistical Purposes", "expanded_ar": "التصنيف الدولي للجريمة للأغراض الإحصائية", "concept_id": "sirag:geolex:crime-geography", "primary_domain": "urban_population_services", "type": "initialism", "language": "en", "possible_meanings": ["UNODC crime taxonomy"], "disambiguation_note": "Aggregate statistical classification only.", "display_policy": "En + AR", "protected_span": True},
    {"acronym": "WRB", "expanded_en": "World Reference Base for Soil Resources", "expanded_ar": "القاعدة المرجعية العالمية لموارد التربة", "concept_id": "sirag:geolex:soil-taxonomy", "primary_domain": "soils_environment_hazards", "type": "initialism", "language": "en", "possible_meanings": ["IUSS/FAO soil classification"], "disambiguation_note": "Distinguish from USDA Soil Taxonomy.", "display_policy": "En + AR", "protected_span": True},
    {"acronym": "EPR", "expanded_en": "End Point Rate", "expanded_ar": "معدل التغير بين نقطتي النهاية", "concept_id": "sirag:geolex:relative-sea-level-rise", "primary_domain": "marine_coastal_geography", "type": "initialism", "language": "en", "possible_meanings": ["Shoreline rate (DSAS)", "Electron Paramagnetic Resonance"], "disambiguation_note": "In coastal studies, net shoreline movement divided by elapsed time.", "display_policy": "Context-disambiguated", "protected_span": True},
    {"acronym": "IoT", "expanded_en": "Internet of Things", "expanded_ar": "إنترنت الأشياء", "concept_id": "sirag:geolex:internet-of-things-v2", "primary_domain": "geocomputing_geoai", "type": "initialism", "language": "en", "possible_meanings": ["OGC SensorThings / field telemetry"], "disambiguation_note": "Read-only environmental sensing; separate from AIoT edge/cloud inference.", "display_policy": "En + AR", "protected_span": True},
    {"acronym": "UHI", "expanded_en": "Urban Heat Island", "expanded_ar": "الجزيرة الحرارية الحضرية", "concept_id": "sirag:geolex:urban-heat-island", "primary_domain": "climate_arid_cryosphere", "type": "initialism", "language": "en", "possible_meanings": ["SUHI (surface LST)", "CLUHI (canopy air)"], "disambiguation_note": "Never equate satellite LST SUHI with air temperature CLUHI.", "display_policy": "Context-disambiguated", "protected_span": True},
    {"acronym": "SDM", "expanded_en": "Species Distribution Model", "expanded_ar": "نموذج توزيع الأنواع", "concept_id": "sirag:geolex:species-distribution-model", "primary_domain": "biogeography_conservation", "type": "initialism", "language": "en", "possible_meanings": ["MaxEnt, Boosted Regression Trees"], "disambiguation_note": "Must control occurrence bias and spatial autocorrelation.", "display_policy": "En + AR", "protected_span": True},
    {"acronym": "OD", "expanded_en": "Origin–Destination Matrix", "expanded_ar": "مصفوفة المنشأ والوجهة", "concept_id": "sirag:geolex:od-matrix-transport", "primary_domain": "transport_aviation_mobility", "type": "initialism", "language": "en", "possible_meanings": ["Transport OD travel-time matrix"], "disambiguation_note": "Requires directed network topology and explicit impedance units.", "display_policy": "En + AR", "protected_span": True},
]


def expand_all() -> dict:
    # 1. Load existing concepts and index by concept_id
    existing_lines = [line for line in CONCEPTS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    concepts_by_id = {}
    order = []
    for line in existing_lines:
        rec = json.loads(line)
        concepts_by_id[rec["concept_id"]] = rec
        order.append(rec["concept_id"])

    added = 0
    updated = 0
    for row in V2_CONCEPTS:
        slug, pdom, subdom, en, ar, ev_st, src_id, loc, lic_st, units, formula, not_eq, extra_langs, notes = row
        cid = f"sirag:geolex:{slug}"
        is_official = ev_st == "OFFICIAL_DIRECT"
        term_status = "source_imported" if is_official else "proposed"
        terms = {
            "en": {"preferred": en},
            "ar": {"preferred": ar, "term_status": term_status},
        }
        for lk, lv in extra_langs.items():
            terms[lk] = {"preferred": lv}
        rec = {
            "concept_id": cid,
            "sense_id": f"v2-{slug}",
            "schema_version": "2.0.0",
            "primary_domain": pdom,
            "subdomain": subdom,
            "terms": terms,
            "definitions": {"en": {"text": f"{en} ({subdom}): {notes}", "authorship": "licensed_import" if is_official else "original_draft"}},
            "relations": {"not_equivalent": not_eq},
            "usage": {"contexts": [subdom], "notes": notes},
            "sources": [{"source_id": src_id, "locator": loc, "verification_status": "verified" if is_official else "reference_only", "license_status": lic_st}],
            "review": {"scientific": "pending", "linguistic": "pending", "diacritization": "pending", "license": "verified"},
            "license_status": lic_st,
            "release_status": "approved_for_suggestion",
            "evidence_status": ev_st,
            "units": units,
            "formula": formula,
            "exact_locator": loc,
            "retrieved_at": "2026-12-06",
            "regional_usage": {"ar-EG": ar, "ar-SA": ar},
        }
        ok, msg = check_license_gate(rec)
        assert ok, msg
        errs = validate_record_against_contract(rec, "geolex-concept.schema.json")
        assert not errs, f"{cid}: {errs}"
        if cid in concepts_by_id:
            concepts_by_id[cid] = rec
            updated += 1
        else:
            concepts_by_id[cid] = rec
            order.append(cid)
            added += 1

    with CONCEPTS_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for cid in order:
            fh.write(json.dumps(concepts_by_id[cid], ensure_ascii=False) + "\n")

    # 2. Expand acronyms safely without duplicating existing keys
    acro_doc = json.loads(ACRONYMS_PATH.read_text(encoding="utf-8"))
    acro_existing = {e["acronym"] for e in acro_doc["entries"]}
    acro_added = 0
    for item in NEW_ACRONYMS:
        if item["acronym"] not in acro_existing:
            acro_doc["entries"].append(item)
            acro_existing.add(item["acronym"])
            acro_added += 1
    acro_doc["acronym_count"] = len(acro_doc["entries"])
    ACRONYMS_PATH.write_text(json.dumps(acro_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 3. Expand non-equivalent edges in relations.json
    rel_doc = json.loads(RELATIONS_PATH.read_text(encoding="utf-8"))
    edge_keys = {(e["from"], e["type"], e["to"]) for e in rel_doc["edges"]}
    rel_added = 0
    for cid in order:
        rec = concepts_by_id[cid]
        for target in (rec.get("relations") or {}).get("not_equivalent") or []:
            key = (cid, "not_equivalent", target)
            if key not in edge_keys:
                rel_doc["edges"].append({"from": cid, "type": "not_equivalent", "to": target})
                edge_keys.add(key)
                rel_added += 1
    rel_doc["edge_count"] = len(rel_doc["edges"])
    RELATIONS_PATH.write_text(json.dumps(rel_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 4. Expand shared_glossary.json with §11.1 multilingual candidates (keeping LOCKED untouched)
    gloss_doc = json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))
    entries = gloss_doc.get("entries", [])
    existing_lemmas = {(e.get("lemma", "").lower(), e.get("source_language"), e.get("target_language")) for e in entries}
    gloss_added = 0
    next_num = len(entries) + 1
    for row in V2_CONCEPTS:
        slug, pdom, subdom, en, ar, ev_st, src_id, loc, lic_st, units, formula, not_eq, extra_langs, notes = row
        if (en.lower(), "en", "ar") not in existing_lemmas:
            entries.append({
                "term_id": f"CON-V2-{next_num:04d}",
                "source_language": "en",
                "target_language": "ar",
                "lemma": en,
                "sense_id": f"v2-{slug}",
                "domain": subdom,
                "approved_forms": [ar],
                "forbidden_forms": [],
                "definition": notes,
                "evidence_status": ev_st,
                "translations": {**extra_langs, "ar": ar, "en": en},
                "lock_status": "CANDIDATE" if ev_st != "OFFICIAL_DIRECT" else "SOURCE_ATTESTED",
                "source": loc,
            })
            existing_lemmas.add((en.lower(), "en", "ar"))
            next_num += 1
            gloss_added += 1
    gloss_doc["entries"] = entries
    gloss_doc["entry_count"] = len(entries)
    GLOSSARY_PATH.write_text(json.dumps(gloss_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 5. Refresh summary.json
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    dom_counts = Counter(concepts_by_id[c]["primary_domain"] for c in order)
    summary["total_unique_concepts"] = len(order)
    summary["acronyms_count"] = acro_doc["acronym_count"]
    summary["relations_count"] = rel_doc["edge_count"]
    summary["shared_glossary_entries"] = gloss_doc["entry_count"]
    summary["concepts_jsonl_size_mb"] = round(CONCEPTS_PATH.stat().st_size / (1024 * 1024), 2)
    summary["by_primary_domain"] = dict(sorted(dom_counts.items()))
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "total_concepts": len(order),
        "added_concepts": added,
        "updated_concepts": updated,
        "acronyms_count": acro_doc["acronym_count"],
        "acronyms_added": acro_added,
        "relations_count": rel_doc["edge_count"],
        "relations_added": rel_added,
        "glossary_count": gloss_doc["entry_count"],
        "glossary_added": gloss_added,
        "concepts_size_mb": summary["concepts_jsonl_size_mb"],
    }


if __name__ == "__main__":
    print(json.dumps(expand_all(), ensure_ascii=False, indent=2))

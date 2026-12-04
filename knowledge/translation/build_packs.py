"""Build the 7 SIRAG translation language packs (en, fr, es, de, ru, zh, t3_experimental) with >=40 pitfalls each."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent / "packs"

COMMON_SCIENCE_PITFALLS = [
    ("PIT-01", "Causation vs correlation", "Translate 'associated with'/'correlated' as يرتبط بـ, NEVER تسبب في.", "CRITICAL"),
    ("PIT-02", "Statistical significance", "Distinguish 'statistically significant' (دال إحصائيًا) from 'practically important' (مهم عمليًا).", "CRITICAL"),
    ("PIT-03", "Null result hedging", "Translate 'no evidence was found' as لم يُعثر على دليل, NEVER نفيًا قاطعًا لوجود الظاهرة.", "CRITICAL"),
    ("PIT-04", "Modal certainty", "Keep may/might/suggests hedged (قد/يُحتمل/تشير); forbid يثبت قطعًا/يؤكد.", "CRITICAL"),
    ("PIT-05", "Scope quantifiers", "Preserve only/limited to/in this sample (فقط/مقتصر على/في هذه العينة); never generalize to جميع/كافة.", "CRITICAL"),
    ("PIT-06", "Spatial resolution vs accuracy", "Keep spatial resolution (التمييز/الاستبانة المكانية) distinct from positional accuracy (الدقة الموضعية).", "MAJOR"),
    ("PIT-07", "Accuracy vs precision", "Distinguish accuracy (صحة/دقة القرب من الحقيقة) from precision (إحكام/تكرر القياس).", "MAJOR"),
    ("PIT-08", "Datum vs projection vs CRS", "Do not collapse geodetic datum (الإسناد الجيوديسي) with projection (المسقط) or full CRS.", "MAJOR"),
    ("PIT-09", "Land cover vs land use", "Keep land cover (غطاء الأرض الفيزيائي) distinct from land use (استخدامات الأرض الوظيفية).", "MAJOR"),
    ("PIT-10", "Hazard vs risk vs susceptibility vs exposure", "Maintain strict UNDRR distinction: خطر vs مخاطر vs قابلية الحدوث vs تعرّض.", "CRITICAL"),
    ("PIT-11", "Percent vs percentage points", "Differentiate relative % change from absolute percentage points (نقطة مئوية).", "MAJOR"),
    ("PIT-12", "NoData vs zero", "Never translate NoData/NA/missing values as صفر (0).", "CRITICAL"),
    ("PIT-13", "Euclidean vs network distance", "Never translate Euclidean straight-line distance as زمن وصول أو مسافة طرق فعلية.", "CRITICAL"),
    ("PIT-14", "DEM vs DTM vs DSM", "Preserve distinction between bare-earth DTM/DEM and first-surface DSM.", "MAJOR"),
    ("PIT-15", "LST vs air temperature", "Do not render satellite Land Surface Temperature (LST) as ambient 2m air temperature.", "MAJOR"),
    ("PIT-16", "Flow accumulation vs runoff volume", "Do not translate upslope flow accumulation count as hydraulic flood discharge volume.", "MAJOR"),
    ("PIT-17", "Interpolation vs extrapolation", "Distinguish within-hull interpolation (استيفاء) from beyond-hull extrapolation (استقراء خارج النطاق).", "MAJOR"),
    ("PIT-18", "Trend vs variability", "Keep long-term trend (اتجاه عام) distinct from short-term variability (تذبذب/تباين).", "MAJOR"),
    ("PIT-19", "Catchment vs basin vs watershed", "Keep locked project choice among حوض تصريف / حوض نهر / مستجمع مائي consistently.", "MINOR"),
    ("PIT-20", "Mean vs median", "Never swap mean/average (المتوسط الحسابي) with median (الوسيط).", "MAJOR"),
    ("PIT-21", "Effect size vs p-value", "Preserve both p-value and effect-size magnitude; never equate small p with large effect.", "CRITICAL"),
    ("PIT-22", "Confidence interval misinterpretation", "Do not state '95% probability true parameter is in this single realized interval'.", "MAJOR"),
    ("PIT-23", "Ecological fallacy & MAUP", "Keep aggregate census findings bound to the areal unit scale.", "MAJOR"),
    ("PIT-24", "Nearest-neighbor vs bilinear resampling", "Preserve categorical vs continuous resampling method names without swapping.", "MAJOR"),
    ("PIT-25", "Hillshade vs calculated slope", "Hillshade is shaded relief visualization only, not quantitative slope angle.", "MAJOR"),
    ("PIT-26", "Orthorectification vs affine shift", "Distinguish terrain-corrected orthorectification (التقويم الفوتوغرامتري) from planar georeferencing.", "MAJOR"),
    ("PIT-27", "Weather vs climate", "Preserve WMO >=30-year climate normal scope vs short-term weather.", "MAJOR"),
    ("PIT-28", "Reanalysis vs station gauge", "Do not present ERA5 grid reanalysis cells as direct point rain-gauge observations.", "MAJOR"),
    ("PIT-29", "Unauthorized unit conversion", "Never silently convert °C↔°F, km²↔hectare, m↔ft without explicit request and dual display.", "MAJOR"),
    ("PIT-30", "Entity-value swap", "Bind every numeric value to its exact city/station/variable/year; never rely on number bag equality.", "CRITICAL"),
    ("PIT-31", "EPSG/CRS codes", "Never translate, localize digits in, or alter integer EPSG codes (e.g. EPSG:32636).", "CRITICAL"),
    ("PIT-32", "DOIs, URLs, ORCIDs", "Keep DOIs, HTTP/S URLs, and ORCID identifiers byte-identical.", "CRITICAL"),
    ("PIT-33", "LaTeX math & symbols", "Keep $...$ equations, Greek symbols, ±, CI, and inequality signs exact.", "CRITICAL"),
    ("PIT-34", "BiDi directional overrides", "Isolate LTR codes/coordinates inside RTL prose safely without corrupting visual/logical order.", "MAJOR"),
    ("PIT-35", "Decimal/thousand separators", "Normalize European/CJK/Arabic-Indic comma/point carefully without shifting 10^3 orders of magnitude.", "CRITICAL"),
    ("PIT-36", "Negative signs & exponents", "Check minus sign (- / −) and scientific exponents carefully across LTR↔RTL boundaries.", "CRITICAL"),
    ("PIT-37", "Direct quotes & Scripture", "Never silently paraphrase literal quotations «...» or sacred texts; preserve source citation.", "CRITICAL"),
    ("PIT-38", "Author & toponym consistency", "Preserve author spellings as published and follow UNGEGN/accepted Arabic-Latin forms.", "MAJOR"),
    ("PIT-39", "TM blind fuzzy copy", "Never blindly paste a fuzzy TM match with different study year, sensor, or significance status.", "MAJOR"),
    ("PIT-40", "Implicit English pivot", "NEVER translate T2↔AR through an undisclosed hidden English pivot; mark experimental fallback if forced.", "MAJOR"),
]

PACK_META = {
    "en": {
        "language_code": "en",
        "language_name": "English",
        "tier": "T1",
        "directions": ["en-ar", "ar-en"],
        "max_supported_assurance": "L3_CANDIDATE_PENDING_HUMAN_GATE",
        "gold_gate_status": "BLOCKED (requires >=500 reviewed L2 / >=1,000 reviewed L3 per direction)",
        "punctuation_and_bidi": "Decimals use '.' (keep identical); wrap LTR technical codes cleanly; use Western digits uniformly when required by journal style.",
        "extra_pitfalls": [
            ("PIT-EN-41", "Nominal stack ambiguity", "Unpack multi-noun English GIS phrases (e.g. 'land surface temperature anomaly trend') preserving head modifier order."),
            ("PIT-EN-42", "Passive voice agency", "Disambiguate Arabic passive يُعَدّ / رُصِدَ via S1b before translating into English active/passive."),
            ("PIT-EN-43", "Since / while polysemy", "Distinguish temporal vs causal 'since' and contrastive vs temporal 'while' explicitly."),
            ("PIT-EN-44", "Respective mapping", "Verify 'A and B were 12 and 24 respectively' preserves parallel pairing in Arabic."),
        ],
        "sources": [
            {"id": "SRC-EN-01", "name": "UNTERM Arabic-English", "url": "https://unterm.un.org/", "license_note": "Public intergovernmental terminology reference"},
            {"id": "SRC-EN-02", "name": "IPCC Glossary", "url": "https://www.ipcc.ch/", "license_note": "Attribution required; check page license"},
            {"id": "SRC-EN-03", "name": "GEMET (EEA)", "url": "https://www.eionet.europa.eu/gemet/", "license_note": "CC-BY-4.0"},
        ],
        "limits": "T1 diagnostic checks and synthetic planted-error suites pass locally; independent human Gold evaluation for TR-G1/G3 remains BLOCKED.",
    },
    "fr": {
        "language_code": "fr",
        "language_name": "French",
        "tier": "T2",
        "directions": ["fr-ar", "ar-fr"],
        "max_supported_assurance": "L2_CANDIDATE_PENDING_HUMAN_GATE",
        "gold_gate_status": "BLOCKED (requires >=200 reviewed per direction for TR-G2)",
        "punctuation_and_bidi": "French uses decimal comma (0,21) and non-breaking spaces before ':'/';'/'?'/«»; normalize decimal comma reliably on numeric parity checks.",
        "extra_pitfalls": [
            ("PIT-FR-41", "Ne...pas/aucune negation", "Detect bipartite ne...pas, ne...aucun(e), sans negation unambiguously before rendering into Arabic."),
            ("PIT-FR-42", "False friends (actuellement, éventuellement, sensibilité)", "Never translate 'éventuellement' as نهائيًا/حتماً; it means possibly/potentially (محتملاً)."),
            ("PIT-FR-43", "Decimal comma vs separator", "Convert 'p = 0,21' decimal comma without losing fractional digit precision."),
            ("PIT-FR-44", "Télédétection / Système d'information géographique", "Map SIG/Télédétection acronyms cleanly without English-only distortion."),
        ],
        "sources": [
            {"id": "SRC-FR-01", "name": "UNTERM French-Arabic", "url": "https://unterm.un.org/", "license_note": "Public UN terminology"},
            {"id": "SRC-FR-02", "name": "GEMET Multilingual", "url": "https://www.eionet.europa.eu/gemet/", "license_note": "CC-BY-4.0"},
            {"id": "SRC-FR-03", "name": "WMO / OMM Meteoterm", "url": "https://wmo.int/", "license_note": "Documented UN WMO usage"},
        ],
        "limits": "Direct FR↔AR auditing is supported for deterministic checks; L2/L3 certification requires native FR+AR specialist review (BLOCKED).",
    },
    "es": {
        "language_code": "es",
        "language_name": "Spanish",
        "tier": "T2",
        "directions": ["es-ar", "ar-es"],
        "max_supported_assurance": "L2_CANDIDATE_PENDING_HUMAN_GATE",
        "gold_gate_status": "BLOCKED (requires >=200 reviewed per direction for TR-G2)",
        "punctuation_and_bidi": "Preserve Spanish decimal comma/point conventions per region and inverted ¿/¡ when quoting literals.",
        "extra_pitfalls": [
            ("PIT-ES-41", "Se passive / impersonal se", "Distinguish 'no se encontró evidencia' (passive/impersonal) accurately in Arabic."),
            ("PIT-ES-42", "Datos / metadatos / resolución espacial", "Preserve IDE/SIG Spanish geospatial terminology accurately."),
            ("PIT-ES-43", "False friends (soportar, realizar, actualmente)", "Translate 'actualmente' as حاليًا, never فعليًا."),
            ("PIT-ES-44", "Subjunctive hedging", "Preserve uncertainty conveyed by Spanish subjunctive clauses (pueda indicar)."),
        ],
        "sources": [
            {"id": "SRC-ES-01", "name": "UNTERM Spanish-Arabic", "url": "https://unterm.un.org/", "license_note": "Public UN terminology"},
            {"id": "SRC-ES-02", "name": "GEMET Spanish", "url": "https://www.eionet.europa.eu/gemet/", "license_note": "CC-BY-4.0"},
            {"id": "SRC-ES-03", "name": "OGC Spanish Definitions", "url": "https://www.ogc.org/", "license_note": "OGC public standards attribution"},
        ],
        "limits": "Requires independent Spanish-Arabic bilingual reviewer verification before L2/L3 release.",
    },
    "de": {
        "language_code": "de",
        "language_name": "German",
        "tier": "T2",
        "directions": ["de-ar", "ar-de"],
        "max_supported_assurance": "L2_CANDIDATE_PENDING_HUMAN_GATE",
        "gold_gate_status": "BLOCKED (requires >=200 reviewed per direction for TR-G2)",
        "punctuation_and_bidi": "German uses decimal comma (2,4 mm) and compound nouns; preserve nested subordinate clause verbs.",
        "extra_pitfalls": [
            ("PIT-DE-41", "Long compound nouns (Komposita)", "Decompose compound technical nouns (e.g. Bodenfeuchtemessung) without dropping modifiers."),
            ("PIT-DE-42", "Kein / nicht negation placement", "Verify late verb-final/kein negation before rendering causal Arabic sentences."),
            ("PIT-DE-43", "Konjunktiv I indirect reporting", "Preserve attribution distancing in German scientific reported findings."),
            ("PIT-DE-44", "Koordinatenbezugssystem (KBS) / Räumliche Auflösung", "Keep KBS/EPSG codes untouched and aligned to Arabic lock glossary."),
        ],
        "sources": [
            {"id": "SRC-DE-01", "name": "GEMET German", "url": "https://www.eionet.europa.eu/gemet/", "license_note": "CC-BY-4.0"},
            {"id": "SRC-DE-02", "name": "DIN/OGC Geoinformation terms", "url": "https://www.ogc.org/", "license_note": "Public standards references"},
            {"id": "SRC-DE-03", "name": "WMO German Climate Glossary", "url": "https://wmo.int/", "license_note": "Institutional reference"},
        ],
        "limits": "Requires independent German-Arabic domain evaluation before L2/L3 claim.",
    },
    "ru": {
        "language_code": "ru",
        "language_name": "Russian",
        "tier": "T2",
        "directions": ["ru-ar", "ar-ru"],
        "max_supported_assurance": "L2_CANDIDATE_PENDING_HUMAN_GATE",
        "gold_gate_status": "BLOCKED (requires >=200 reviewed per direction for TR-G2)",
        "punctuation_and_bidi": "Russian scientific prose uses decimal comma and em-dash copula; Cyrillic acronyms (ГИС, ДЗЗ) map explicitly.",
        "extra_pitfalls": [
            ("PIT-RU-41", "Cyrillic geoscience acronyms (ГИС/ДЗЗ/ЦМР)", "Map ДЗЗ (remote sensing) and ЦМР (DEM) cleanly to Arabic locked glossary."),
            ("PIT-RU-42", "Не / нет / отсутствует negation", "Detect negative existential нет/не выявлено accurately."),
            ("PIT-RU-43", "Genitive case numerical agreement", "Verify units like 'мм/год' do not lose time denominator."),
            ("PIT-RU-44", "Aspect (совершенный/несовершенный)", "Reflect completed measured observation vs ongoing trend accurately."),
        ],
        "sources": [
            {"id": "SRC-RU-01", "name": "UNTERM Russian-Arabic", "url": "https://unterm.un.org/", "license_note": "Public UN terminology"},
            {"id": "SRC-RU-02", "name": "WMO Russian Terminology", "url": "https://wmo.int/", "license_note": "Public UN reference"},
            {"id": "SRC-RU-03", "name": "IPCC Russian Glossary", "url": "https://www.ipcc.ch/", "license_note": "Attribution required"},
        ],
        "limits": "Direct RU↔AR audit works for deterministic invariants; human specialist Gold verification remains BLOCKED.",
    },
    "zh": {
        "language_code": "zh",
        "language_name": "Chinese (Simplified/Traditional)",
        "tier": "T2",
        "directions": ["zh-ar", "ar-zh"],
        "max_supported_assurance": "L2_CANDIDATE_PENDING_HUMAN_GATE",
        "gold_gate_status": "BLOCKED (requires >=200 reviewed per direction for TR-G2)",
        "tokenization_policy": "MANDATORY: Normalize MQM rate and chrF/density using CJK character units (1 CJK char vs whitespace words) declared explicitly in every report.",
        "punctuation_and_bidi": "Handle full-width punctuation (，。％) and mixed ASCII digits/EPSG codes without dropping full-width numbers.",
        "extra_pitfalls": [
            ("PIT-ZH-41", "Zero-space segmentation & MQM denominator", "Declare CJK character denominator explicitly so MQM per-1,000 rates are never distorted."),
            ("PIT-ZH-42", "没有 / 未 / 非 negation", "Detect Chinese preverbal negation 没有/未/非 without misreading aspect particle 了."),
            ("PIT-ZH-43", "Full-width numeric & percent characters", "Convert or preserve full-width numbers/％ cleanly during numeric parity verification."),
            ("PIT-ZH-44", "显著正相关 / 无显著性差异", "Preserve statistical significance qualifiers (显著 vs 无显著) accurately."),
        ],
        "sources": [
            {"id": "SRC-ZH-01", "name": "UNTERM Chinese-Arabic", "url": "https://unterm.un.org/", "license_note": "Public UN terminology"},
            {"id": "SRC-ZH-02", "name": "WMO Chinese Glossary", "url": "https://wmo.int/", "license_note": "Public UN reference"},
            {"id": "SRC-ZH-03", "name": "IPCC Chinese Assessment Glossary", "url": "https://www.ipcc.ch/", "license_note": "Attribution required"},
        ],
        "limits": "CJK character-unit normalization is enforced in evaluator; independent ZH↔AR specialist review remains BLOCKED.",
    },
    "t3_experimental": {
        "language_code": "t3",
        "language_name": "Experimental T3 Languages (tr, fa, ur, ja, pt)",
        "tier": "T3_EXPERIMENTAL",
        "directions": ["tr-ar", "ar-tr", "fa-ar", "ar-fa", "ur-ar", "ar-ur", "ja-ar", "ar-ja", "pt-ar", "ar-pt"],
        "max_supported_assurance": "L1_EXPERIMENTAL_ONLY",
        "gold_gate_status": "BLOCKED (owner authorization + dedicated human Gold dataset required before L2/L3)",
        "punctuation_and_bidi": "Mixed Perso-Arabic script (fa/ur) requires explicit script/orthography isolation (ک/ی vs ك/ي) so Persian/Urdu text is never silently normalized into Arabic.",
        "extra_pitfalls": [
            ("PIT-T3-41", "Hard L1 assurance cap", "Refuse L2/L3 certification on T3 pairs regardless of overall B4 synthetic scale numbers."),
            ("PIT-T3-42", "fa/ur vs ar character conflation", "Preserve Unicode code points for Persian/Urdu ک/ی/ہ separately from Arabic."),
            ("PIT-T3-43", "Japanese zero-space tokenization", "Apply CJK character denominator on ja pairs identically to zh."),
            ("PIT-T3-44", "Turkish agglutinative negation (-mA/-mIş)", "Inspect negative verb suffixes accurately against Arabic target."),
        ],
        "sources": [
            {"id": "SRC-T3-01", "name": "UNTERM Public Core", "url": "https://unterm.un.org/", "license_note": "Reference only where listed"},
            {"id": "SRC-T3-02", "name": "OGC Core Terms", "url": "https://www.ogc.org/", "license_note": "Public standards attribution"},
            {"id": "SRC-T3-03", "name": "SIRAG Geographic Concept Ledger", "url": "knowledge/arabic-academic/terminology/concepts.jsonl", "license_note": "MIT (SIRAG repo)"},
        ],
        "limits": "Strictly capped at L0/L1 experimental working drafts; L2/L3 requires explicit owner approval and independent qualified evaluators.",
    },
}


def main():
    for lang, meta in PACK_META.items():
        d = BASE / lang
        d.mkdir(parents=True, exist_ok=True)
        pitfalls = [
            {"id": item[0], "topic": item[1], "rule": item[2], "severity": item[3] if len(item) > 3 else "MAJOR"}
            for item in (COMMON_SCIENCE_PITFALLS + meta["extra_pitfalls"])
        ]
        pack = {
            "version": "1.0.0",
            **{k: v for k, v in meta.items() if k != "extra_pitfalls"},
            "pitfall_count": len(pitfalls),
            "pitfalls": pitfalls,
        }
        (d / "pack.json").write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(PACK_META)} translation language packs (>=44 pitfalls each).")


if __name__ == "__main__":
    main()

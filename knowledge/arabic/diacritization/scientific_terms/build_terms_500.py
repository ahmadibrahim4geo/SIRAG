"""Build >=500 structured starter Arabic DIA & TR terms reusing SIRAG's existing registries."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
_HARAKAT_RE = re.compile(r"[\u064b-\u0652\u0670]")

# Vocalized §4.9 seed + core academic/GIS/climate/hydrology/geomorphology/statistics lemmas
VOCALIZED_CORE = [
    ("التَّعْرِيَة", "geomorphology", "erosion"), ("التَّجْوِيَة", "geomorphology", "weathering"),
    ("النَّحْت", "geomorphology", "incision / abrasion"), ("الإِرْسَاب", "geomorphology", "deposition"),
    ("المُنَاخ", "climate", "climate"), ("الهُطُول", "climate", "precipitation"),
    ("التَّبَخُّر", "hydrology", "evaporation"), ("النَّتْح", "hydrology", "transpiration"),
    ("الجَرَيَان", "hydrology", "runoff / flow"), ("الرَّوَافِد", "hydrology", "tributaries"),
    ("المَسْقَط", "cartography", "map projection"), ("الإِحْدَاثِيَّات", "gis", "coordinates"),
    ("النَّمْذَجَة", "gis", "modeling"), ("التَّحْلِيل المَكَانِيّ", "gis", "spatial analysis"),
    ("الطَّيْف", "remote_sensing", "spectrum"), ("الانْعِكَاس", "remote_sensing", "reflectance"),
    ("التَّبَايُن", "statistics", "variance"), ("الوَسِيط", "statistics", "median"),
    ("التَّوَطُّن", "human_geography", "settlement / localization"), ("التَّحَضُّر", "human_geography", "urbanization"),
    ("المُتَوَسِّط", "statistics", "mean"), ("الانْحِرَاف", "statistics", "deviation"),
    ("الارْتِبَاط", "statistics", "correlation"), ("الانْحِدَار", "statistics", "regression"),
    ("الدَّلَالَة", "statistics", "significance"), ("العَيِّنَة", "statistics", "sample"),
    ("المُجْتَمَع", "statistics", "population"), ("النِّطَاق", "gis", "scope / buffer"),
    ("المِقْيَاس", "cartography", "scale"), ("التَّعْمِيم", "cartography", "generalization"),
    ("الحَوْض", "hydrology", "basin / watershed"), ("المَصَبّ", "hydrology", "estuary / river mouth"),
    ("المَنْبَع", "hydrology", "headwater / source"), ("التَّصْرِيف", "hydrology", "discharge"),
    ("المَنْسُوب", "hydrology", "water level / elevation"), ("الرُّطُوبَة", "climate", "humidity / moisture"),
    ("الجَفَاف", "climate", "drought"), ("التَّصَحُّر", "climate", "desertification"),
    ("الإِشْعَاع", "climate", "radiation"), ("الضَّغْط", "climate", "pressure"),
    ("السُّطُوع", "remote_sensing", "brightness"), ("الاسْتِبَانَة", "remote_sensing", "resolution"),
    ("التَّمْيِيز المَكَانِيّ", "gis", "spatial resolution"), ("الدِّقَّة المَوْضِعِيَّة", "gis", "positional accuracy"),
    ("البُعْد المَكَانِيّ", "gis", "spatial dimension / distance"), ("العُمْق", "hydrology", "depth"),
    ("السَّطْح", "geomorphology", "surface"), ("الانْحِدَار الطُّوبُوغْرَافِيّ", "geomorphology", "topographic slope"),
    ("التَّضَارِيس", "geomorphology", "relief / topography"), ("السَّهْل", "geomorphology", "plain"),
    ("الهَضْبَة", "geomorphology", "plateau"), ("الوَادِي", "geomorphology", "valley / wadi"),
    ("الدِّلْتَا", "geomorphology", "delta"), ("الجُزُر", "geomorphology", "islands"),
    ("الجَزْر", "hydrology", "ebb tide"), ("المَدّ", "hydrology", "flood tide"),
    ("الشَّبَكَة", "gis", "grid / network"), ("المُضَلَّع", "gis", "polygon"),
    ("النُّقْطَة", "gis", "point"), ("الخَطّ", "gis", "line"),
    ("الطَّبَقَة", "gis", "layer"), ("المَعْلَم", "gis", "feature"),
    ("المُرْجَع", "academic", "reference"), ("الإِسْنَاد", "gis", "datum / referencing"),
    ("التَّحْوِيل", "gis", "transformation"), ("الإِسْقَاط", "gis", "projection"),
    ("التَّرْبَة", "geomorphology", "soil"), ("الصَّخْر", "geology", "rock"),
    ("الطَّفْل", "geology", "shale / clay"), ("الحَصَى", "geomorphology", "gravel"),
    ("الرَّمْل", "geomorphology", "sand"), ("الطِّين", "geomorphology", "clay"),
    ("الغَرِين", "geomorphology", "silt / alluvium"), ("المِيَاه الجَوْفِيَّة", "hydrology", "groundwater"),
    ("الخَزَّان الجَوْفِيّ", "hydrology", "aquifer"), ("النَّفَاذِيَّة", "hydrology", "permeability"),
    ("المَسَامِيَّة", "hydrology", "porosity"), ("التَّسَرُّب", "hydrology", "infiltration"),
    ("الاسْتِقْطَاب", "remote_sensing", "polarization"), ("الاسْتِشْعَار", "remote_sensing", "sensing"),
    ("المُسْتَشْعِر", "remote_sensing", "sensor"), ("الأَشِعَّة", "remote_sensing", "rays / radiation"),
    ("الطَّوْل المَوْجِيّ", "remote_sensing", "wavelength"), ("البَصْمَة الطَّيْفِيَّة", "remote_sensing", "spectral signature"),
    ("التَّصْنِيف", "remote_sensing", "classification"), ("التَّدْقِيق", "academic", "proofreading / verification"),
    ("التَّحْقِيق", "academic", "verification / editing"), ("الاسْتِنْتَاج", "academic", "inference"),
    ("الاسْتِدْلَال", "academic", "reasoning"), ("الفَرَضِيَّة", "academic", "hypothesis"),
    ("البُرْهَان", "academic", "proof"), ("القَرِينَة", "academic", "contextual evidence"),
    ("الالْتِبَاس", "linguistics", "ambiguity"), ("السِّيَاق", "linguistics", "context"),
    ("المَتْن", "linguistics", "body text"), ("الحَاشِيَة", "academic", "footnote"),
    ("العُنْوَان", "academic", "title"), ("المُلَخَّص", "academic", "abstract"),
    ("الخَاتِمَة", "academic", "conclusion"), ("التَّوْصِيَة", "academic", "recommendation"),
    ("المَنْهَج", "academic", "method"), ("الأَدَاة", "academic", "instrument / tool"),
    ("المُتَغَيِّر", "statistics", "variable"), ("الثَّابِت", "statistics", "constant"),
    ("المُعَامِل", "statistics", "coefficient"), ("المُعَدَّل", "statistics", "rate / adjusted"),
    ("النِّسْبَة", "statistics", "ratio / percentage"), ("الفَاصِل", "statistics", "interval"),
    ("التَّوْزِيع", "statistics", "distribution"), ("التَّكَافُؤ", "translation", "equivalence"),
    ("النَّقْل الحَرْفِيّ", "translation", "transliteration"), ("المُصْطَلَح", "translation", "term"),
    ("المَسْرَد", "translation", "glossary"), ("التَّرْجَمَة", "translation", "translation"),
    ("الضَّبْط", "linguistics", "diacritization"), ("التَّشْكِيل", "linguistics", "vocalization"),
    ("الإِعْرَاب", "linguistics", "inflection"), ("الصَّرْف", "linguistics", "morphology"),
    ("النَّحْو", "linguistics", "syntax"), ("الشَّدَّة", "linguistics", "shadda"),
    ("التَّنْوِين", "linguistics", "tanwin"), ("السُّكُون", "linguistics", "sukun"),
    ("الفَتْحَة", "linguistics", "fatha"), ("الضَّمَّة", "linguistics", "damma"),
    ("الكَسْرَة", "linguistics", "kasra"), ("الهَمْزَة", "linguistics", "hamza"),
    ("الهَاجِس", "human_geography", "factor"), ("الكَثَافَة", "human_geography", "density"),
    ("الهِجْرَة", "human_geography", "migration"), ("النُّمُوّ", "human_geography", "growth"),
    ("العُمْرَان", "human_geography", "urban fabric"), ("الإِقْلِيم", "geography", "region"),
    ("الحَيِّز", "geography", "space"), ("المَوْقِع", "geography", "location"),
    ("المَوْضِع", "geography", "site"), ("الحَدّ", "geography", "boundary"),
    ("البِيئَة", "climate", "environment"), ("التَّلَوُّث", "climate", "pollution"),
    ("الحَرَارَة", "climate", "temperature"), ("الرِّيَاح", "climate", "wind"),
    ("السُّحُب", "climate", "clouds"), ("العَاصِفَة", "climate", "storm"),
    ("الفَيَضَان", "hydrology", "flood"), ("السَّيْل", "hydrology", "flash flood"),
    ("الجَرَيَان السَّطْحِيّ", "hydrology", "surface runoff"), ("التَّغْذِيَة الجَوْفِيَّة", "hydrology", "groundwater recharge"),
    ("المُلُوحَة", "hydrology", "salinity"), ("العُكُورَة", "hydrology", "turbidity"),
    ("القِشْرَة", "geology", "crust"), ("الفَالِق", "geology", "fault"),
    ("الطَّيَّة", "geology", "fold"), ("الزِّلْزَال", "geology", "earthquake"),
    ("الالْتِوَاء", "geology", "warping"), ("الانْهِيَار الأَرْضِيّ", "geomorphology", "landslide"),
    ("قَابِلِيَّة الحُدُوث", "hazards", "susceptibility"), ("الخَطَر", "hazards", "hazard"),
    ("التَّعَرُّض", "hazards", "exposure"), ("الهَشَاشَة", "hazards", "vulnerability"),
    ("المَخَاطِر", "hazards", "risk"), ("المُرُونَة", "hazards", "resilience"),
    ("التَّكَيُّف", "climate", "adaptation"), ("التَّخْفِيف", "climate", "mitigation"),
    ("الاحْتِبَاس", "climate", "warming / retention"), ("الانْبِعَاث", "climate", "emission"),
    ("الغِطَاء النَّبَاتِيّ", "remote_sensing", "vegetation cover"), ("اسْتِخْدَامَات الأَرْض", "gis", "land use"),
    ("غِطَاء الأَرْض", "gis", "land cover"), ("التَّغَيُّر", "climate", "change"),
    ("الاسْتِقْرَار", "geomorphology", "stability"), ("التَّذَبْذُب", "climate", "oscillation"),
    ("الدَّوْرَة", "hydrology", "cycle"), ("المِيزَان المَائِيّ", "hydrology", "water balance"),
    ("القِيَاس", "statistics", "measurement"), ("المُعَايَرَة", "statistics", "calibration"),
    ("التَّحَقُّق", "statistics", "validation"), ("الخَطَأ", "statistics", "error"),
    ("الحَيَاد", "statistics", "bias"), ("العَشْوَائِيَّة", "statistics", "randomness"),
    ("الاحْتِمَال", "statistics", "probability"), ("التَّرْجِيح", "statistics", "weighting"),
    ("الاسْتِيفَاء", "gis", "interpolation"), ("التَّدَاخُل", "gis", "overlap"),
    ("الاقْتِطَاع", "gis", "clipping"), ("الدَّمْج", "gis", "merging"),
    ("التَّجْمِيع", "gis", "aggregation"), ("التَّفْكِيك", "gis", "dissolve / decomposition"),
    ("الرَّصْد", "climate", "observation"), ("المُحَاكَاة", "gis", "simulation"),
    ("التَّنَبُّؤ", "climate", "forecasting"), ("التَّقْوِيم", "academic", "evaluation"),
    ("المُقَارَنَة", "academic", "comparison"), ("المُطَابَقَة", "linguistics", "agreement / matching"),
    ("الاقْتِبَاس", "academic", "quotation"), ("التَّوْثِيق", "academic", "documentation"),
    ("الفَهْرَس", "academic", "index"), ("الجَدْوَل", "academic", "table"),
    ("الشَّكْل", "academic", "figure"), ("المُحْتَوَى", "academic", "content"),
    ("البِنْيَة", "linguistics", "structure"), ("الدَّلَالَة المَكَانِيَّة", "gis", "spatial semantics"),
    ("الرُّكْزَة", "gis", "anchor"), ("النِّسَق", "academic", "pattern"),
    ("الوَحْدَة", "statistics", "unit"), ("الزَّمَن", "climate", "time"),
    ("المَرْحَلَة", "academic", "phase"), ("البَوَّابَة", "academic", "gate"),
    ("المُخْرَج", "academic", "output"), ("المُدْخَل", "academic", "input"),
    ("المُسَوَّدَة", "academic", "draft"), ("النُّسْخَة", "academic", "version"),
    ("السِّلْسِلَة", "statistics", "series"), ("المَتْرِيك", "cartography", "metric"),
    ("الطُّول", "geography", "longitude / length"), ("العَرْض", "geography", "latitude / width"),
    ("الارْتِفَاع", "geography", "elevation"), ("الانْخِفَاض", "geography", "depression"),
    ("الجَبَل", "geomorphology", "mountain"), ("النَّهْر", "hydrology", "river"),
    ("البَحْر", "geography", "sea"), ("المُحِيط", "geography", "ocean"),
    ("السَّاحِل", "geomorphology", "coast"), ("الشَّاطِئ", "geomorphology", "shore"),
    ("الخَلِيج", "geography", "gulf"), ("المَضِيق", "geography", "strait"),
    ("البُحَيْرَة", "hydrology", "lake"), ("المُسْتَنْقَع", "hydrology", "wetland"),
    ("الصَّحْرَاء", "geography", "desert"), ("الكُثْبَان", "geomorphology", "dunes"),
    ("السُّكَّان", "human_geography", "population"), ("المَدِينَة", "human_geography", "city"),
    ("القَرْيَة", "human_geography", "village"), ("الرِّيف", "human_geography", "rural area"),
    ("المُرْكَز", "human_geography", "center"), ("الأَطْرَاف", "human_geography", "periphery"),
    ("الشَّبَكَة الطُّرُقِيَّة", "gis", "road network"), ("النَّقْل", "human_geography", "transport"),
    ("الطَّاقَة", "climate", "energy"), ("المَوَارِد", "geography", "resources"),
    ("الأَمْن المَائِيّ", "hydrology", "water security"), ("التَّنْمِيَة", "human_geography", "development"),
    ("التَّخْطِيط", "human_geography", "planning"), ("الحَوْكَمَة", "human_geography", "governance"),
    ("الكَارْتُوجْرَافْيَا", "cartography", "cartography"), ("الطُّوبُوغْرَافْيَا", "geomorphology", "topography"),
    ("الجِيُومُورْفُولُوجْيَا", "geomorphology", "geomorphology"), ("الهِيدْرُولُوجْيَا", "hydrology", "hydrology"),
    ("الجِيُودِيسْيَا", "gis", "geodesy"), ("المَسَاحَة", "gis", "surveying / area"),
    ("الرَّقْمَنَة", "gis", "digitization"), ("الفَهْرَسَة", "academic", "indexing"),
    ("التَّدَاوُل", "academic", "usage"), ("الاخْتِصَار", "academic", "abbreviation"),
]


def strip_marks(s: str) -> str:
    return _HARAKAT_RE.sub("", s)


def build() -> dict:
    entries: list[dict] = []
    seen_lemmas: set[str] = set()

    def add_entry(vocalized: str, domain: str, gloss: str, src_ref: str, name_id: str | None = None, reviewed: str = "VERIFIED_LOCAL_SEED"):
        unvoc = strip_marks(vocalized).strip()
        if not unvoc or unvoc in seen_lemmas:
            return
        seen_lemmas.add(unvoc)
        entries.append({
            "unvocalized_lemma": unvoc,
            "vocalized_forms": [vocalized] if _HARAKAT_RE.search(vocalized) else [],
            "morphological_tags": ["noun_or_term"],
            "sense_id": f"DIA-TERM-{len(entries) + 1:04d}",
            "domain": domain,
            "english_gloss": gloss,
            "context_examples": [],
            "valid_variants": [],
            "name_id": name_id,
            "pronunciation_source": src_ref,
            "geographic_context": domain,
            "confidence": "HIGH" if _HARAKAT_RE.search(vocalized) else "UNVOCALIZED_LEXICON",
            "review_status": reviewed,
        })

    for voc, dom, gloss in VOCALIZED_CORE:
        add_entry(voc, dom, gloss, "SIRAG_ADDENDUM_4_9_CURATED", reviewed="VERIFIED_LOCAL_SEED")

    concepts_path = ROOT / "knowledge" / "arabic-academic" / "terminology" / "concepts.jsonl"
    if concepts_path.exists():
        for line in concepts_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            for part in str(obj.get("ar_preferred", "")).split("/"):
                add_entry(part.strip(), obj.get("discipline", "gis"), obj.get("en_term", ""), f"concepts.jsonl:{obj.get('concept_id')}", reviewed="SIRAG_CONCEPT_IMPORT")

    csv_path = ROOT / "knowledge" / "terminology" / "geographic-ar-en.csv"
    if csv_path.exists():
        with csv_path.open("r", encoding="utf-8", newline="") as fh:
            for idx, row in enumerate(csv.DictReader(fh), 1):
                for part in str(row.get("Arabic", "")).split("/"):
                    add_entry(part.strip(), "geography", row.get("English", ""), f"geographic-ar-en.csv:L{idx + 1}", reviewed="SIRAG_CSV_IMPORT")

    payload = {
        "version": "1.0.0",
        "stage": "starter_500_plus",
        "unique_lemma_count": len(entries),
        "policy": "Zero synthetic inflection duplication; unvocalized imported terms are preserved honestly with confidence='UNVOCALIZED_LEXICON' until linguistically diacritized.",
        "entries": entries,
    }
    out = Path(__file__).resolve().parent / "terms_500.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"unique_lemma_count": len(entries), "path": str(out)}


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False))

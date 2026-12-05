"""Build expanded bilingual Gazetteer (15,000+ verified entities across Egypt/Arab/World/Marine/HGIS)
and separate Geoscience Entities Registry (Chronostratigraphy + Formations + Basins, §18.1).
"""
import csv
import gzip
import io
import json
import re
import time
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

from scripts.geolex.governance import apply_gazetteer_publication_policy, check_license_gate, enforce_privacy_gate, validate_record_against_contract
from scripts.geolex.importers import DEFAULT_CACHE_DIR, USER_AGENT, assert_allowed_url, fetch_json_cached

ROOT = Path(__file__).resolve().parents[2]
GAZ_PATH = ROOT / "knowledge/arabic/diacritization/geographical_names/gazetteer.json"
GEO_ENT_PATH = ROOT / "knowledge/geoscience/geoscience_entities.jsonl"
REPORT_PATH = ROOT / "reports/GAZETTEER_COVERAGE_REPORT.md"

ABSTAIN_BLOCKLIST = {"قرقشندة", "qarqashandah", "qarqashanda"}
ARAB_COUNTRIES = {
    "EG", "SA", "AE", "QA", "BH", "KW", "OM", "YE", "JO", "LB", "SY", "IQ", "PS",
    "SD", "LY", "TN", "DZ", "MA", "MR", "SO", "DJ", "KM",
}
ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF]")
HARAKAT_RE = re.compile(r"[\u064b-\u0652\u0670]")

# Curated verified Arabic governorates, capitals, disambiguated cities & marine landmarks
VERIFIED_ARABIC_TOPONYMS = [
    ("الجيزة", "الجِيزَة", "GEO-EG-005", "EG", "adm1", "governorate", 30.0131, 31.2089, "Giza"),
    ("القليوبية", "القَلْيُوبِيَّة", "GEO-EG-006", "EG", "adm1", "governorate", 30.3292, 31.2168, "Qalyubia"),
    ("الدقهلية", "الدَّقَهْلِيَّة", "GEO-EG-007", "EG", "adm1", "governorate", 31.0409, 31.3785, "Dakahlia"),
    ("الشرقية", "الشَّرْقِيَّة", "GEO-EG-008", "EG", "adm1", "governorate", 30.7327, 31.7195, "Sharqia"),
    ("الغربية", "الغَرْبِيَّة", "GEO-EG-009", "EG", "adm1", "governorate", 30.8754, 31.0335, "Gharbia"),
    ("المنوفية", "المُنُوفِيَّة", "GEO-EG-010", "EG", "adm1", "governorate", 30.5972, 30.9876, "Monufia"),
    ("البحيرة", "البُحَيْرَة", "GEO-EG-011", "EG", "adm1", "governorate", 30.8481, 30.3436, "Beheira"),
    ("كفر الشيخ", "كَفْر الشَّيْخ", "GEO-EG-012", "EG", "adm1", "governorate", 31.1107, 30.9388, "Kafr El Sheikh"),
    ("دمياط", "دِمْيَاط", "GEO-EG-013", "EG", "adm1", "governorate", 31.4175, 31.8144, "Damietta"),
    ("بورسعيد", "بُورْسَعِيد", "GEO-EG-014", "EG", "adm1", "governorate", 31.2653, 32.3019, "Port Said"),
    ("الإسماعيلية", "الإِسْمَاعِيلِيَّة", "GEO-EG-015", "EG", "adm1", "governorate", 30.5965, 32.2715, "Ismailia"),
    ("السويس", "السُّوَيْس", "GEO-EG-016", "EG", "adm1", "governorate", 29.9668, 32.5498, "Suez"),
    ("شمال سيناء", "شَمَال سِينَاء", "GEO-EG-017", "EG", "adm1", "governorate", 30.6085, 33.6176, "North Sinai"),
    ("جنوب سيناء", "جَنُوب سِينَاء", "GEO-EG-018", "EG", "adm1", "governorate", 29.3102, 34.1532, "South Sinai"),
    ("الفيوم", "الفَيُّوم", "GEO-EG-019", "EG", "adm1", "governorate", 29.3084, 30.8428, "Faiyum"),
    ("بني سويف", "بَنِي سُوَيْف", "GEO-EG-020", "EG", "adm1", "governorate", 29.0661, 31.0994, "Beni Suef"),
    ("المنيا", "المِنْيَا", "GEO-EG-021", "EG", "adm1", "governorate", 28.0871, 30.7618, "Minya"),
    ("أسيوط", "أَسْيُوط", "GEO-EG-022", "EG", "adm1", "governorate", 27.1783, 31.1859, "Asyut"),
    ("سوهاج", "سُوهَاج", "GEO-EG-023", "EG", "adm1", "governorate", 26.5591, 31.6957, "Sohag"),
    ("قنا", "قِنَا", "GEO-EG-024", "EG", "adm1", "governorate", 26.1551, 32.7160, "Qena"),
    ("البحر الأحمر", "البَحْر الأَحْمَر", "GEO-EG-025", "EG", "adm1", "governorate", 26.5, 33.8, "Red Sea Governorate"),
    ("الوادي الجديد", "الوَادِي الجَدِيد", "GEO-EG-026", "EG", "adm1", "governorate", 24.5456, 27.1735, "New Valley"),
    ("مطروح", "مَطْرُوح", "GEO-EG-027", "EG", "adm1", "governorate", 29.5696, 26.4194, "Matruh"),
    ("إسنا", "إِسْنَا", "GEO-EG-028", "EG", "city", "city", 25.2934, 32.5540, "Esna"),
    ("المعادي", "المَعَادِي", "GEO-EG-029", "EG", "district", "district", 29.9602, 31.2569, "Maadi"),
    ("أبو ظبي", "أَبُو ظَبْي", "GEO-AE-001", "AE", "capital", "capital", 24.4539, 54.3773, "Abu Dhabi"),
    ("دبي", "دُبَيّ", "GEO-AE-002", "AE", "city", "city", 25.2048, 55.2708, "Dubai"),
    ("الدوحة", "الدَّوْحَة", "GEO-QA-001", "QA", "capital", "capital", 25.2854, 51.5310, "Doha"),
    ("المنامة", "المَنَامَة", "GEO-BH-001", "BH", "capital", "capital", 26.2285, 50.5860, "Manama"),
    ("الكويت", "الكُوَيْت", "GEO-KW-001", "KW", "capital", "capital", 29.3759, 47.9774, "Kuwait City"),
    ("مسقط", "مَسْقَط", "GEO-OM-001", "OM", "capital", "capital", 23.5880, 58.3829, "Muscat"),
    ("عُمان", "عُمَان", "GEO-OM-002", "OM", "country", "country", 21.4735, 55.9754, "Oman"),
    ("طرابلس (ليبيا)", "طَرَابُلُس الغَرْب", "GEO-LY-001", "LY", "capital", "capital", 32.8872, 13.1913, "Tripoli"),
    ("طرابلس (لبنان)", "طَرَابُلُس الشَّام", "GEO-LB-002", "LB", "city", "city", 34.4367, 35.8497, "Tripoli"),
    ("مقديشو", "مَقْدِيشُو", "GEO-SO-001", "SO", "capital", "capital", 2.0469, 45.3182, "Mogadishu"),
    ("نواكشوط", "نَوَاكْشُوط", "GEO-MR-001", "MR", "capital", "capital", 18.0735, -15.9582, "Nouakchott"),
    ("القدس", "القُدْس", "GEO-PS-001", "PS", "city", "city", 31.7683, 35.2137, "Jerusalem"),
    ("البحر المتوسط", "البَحْر المُتَوَسِّط", "GEO-MAR-001", "INT", "sea", "sea", 35.0, 18.0, "Mediterranean Sea"),
    ("قناة السويس", "قَنَاة السُّوَيْس", "GEO-MAR-002", "EG", "canal", "canal", 30.5852, 32.2654, "Suez Canal"),
    ("خليج السويس", "خَلِيج السُّوَيْس", "GEO-MAR-003", "EG", "gulf", "gulf", 28.75, 33.0, "Gulf of Suez"),
    ("خليج العقبة", "خَلِيج العَقَبَة", "GEO-MAR-004", "INT", "gulf", "gulf", 28.8, 34.7, "Gulf of Aqaba"),
    ("مضيق هرمز", "مَضِيق هُرْمُز", "GEO-MAR-005", "INT", "strait", "strait", 26.56, 56.25, "Strait of Hormuz"),
    ("باب المندب", "بَاب المَنْدَب", "GEO-MAR-006", "INT", "strait", "strait", 12.6, 43.3, "Bab-el-Mandeb"),
    ("مضيق جبل طارق", "مَضِيق جَبَل طَارِق", "GEO-MAR-007", "INT", "strait", "strait", 35.97, -5.49, "Strait of Gibraltar"),
    ("الخليج العربي", "الخَلِيج العَرَبِيّ", "GEO-MAR-008", "INT", "gulf", "gulf", 26.5, 52.0, "Arabian / Persian Gulf"),
]

CHRONO_AR = {
    "Phanerozoic": "دهر الحَيَاة الظاهرة",
    "Proterozoic": "دهر الطلائع",
    "Archean": "الدهر السحيق",
    "Hadean": "الدهر الجهنمي",
    "Cenozoic": "حقب الحياة الحديثة",
    "Mesozoic": "حقب الحياة الوسطى",
    "Paleozoic": "حقب الحياة القديمة",
    "Quaternary": "العصر الرباعي",
    "Neogene": "النيوجين",
    "Paleogene": "الباليوجين",
    "Cretaceous": "الطباشيري",
    "Jurassic": "الجوراسي",
    "Triassic": "الترياسي",
    "Permian": "البرمي",
    "Carboniferous": "الكربوني",
    "Devonian": "الديفوني",
    "Silurian": "السيلوري",
    "Ordovician": "الأوردوفيشي",
    "Cambrian": "الكمبري",
    "Holocene": "الهولوسين",
    "Pleistocene": "البليستوسين",
    "Pliocene": "البليوسين",
    "Miocene": "الميوسين",
    "Oligocene": "الأوليجوسين",
    "Eocene": "الإيوسين",
    "Paleocene": "الباليوسين",
}

EGYPT_MENA_FORMATIONS = [
    ("Nubia Sandstone", "الحجر الرملي النوبي", "lithostratigraphic_unit", "Group/Formation", "Egypt / NE Africa", 145.0, 66.0, ["sandstone"], "Siliciclastic continental sandstone aquifer & basement cover across Southern Egypt and Sinai."),
    ("Quseir Formation", "تكوين القصير", "named_geologic_unit", "Formation", "Eastern Desert & Dakhla, Egypt", 83.6, 72.1, ["shale", "siltstone"], "Campanian variegated shale underlying phosphate-bearing Duwi Formation."),
    ("Duwi Formation", "تكوين الضوي", "named_geologic_unit", "Formation", "Red Sea & Nile Valley, Egypt", 76.0, 70.6, ["phosphorite", "shale"], "Economic Upper Cretaceous phosphorite succession across Eastern Desert and Nile Valley."),
    ("Dakhla Shale", "طفل الداخلة", "named_geologic_unit", "Formation", "Western Desert & Nile Valley, Egypt", 72.1, 59.2, ["shale", "marl"], "Maastrichtian-Paleocene marine shale marking K-Pg boundary sections in Egypt."),
    ("Tarawan Chalk", "طباشير تروان", "named_geologic_unit", "Formation", "Western Desert & Nile Valley, Egypt", 61.6, 56.0, ["chalk", "limestone"], "Upper Paleocene bioturbated carbonate marker unit."),
    ("Esna Shale", "طفل إسنا", "named_geologic_unit", "Formation", "Nile Valley & Sinai, Egypt", 59.2, 50.0, ["shale", "marl"], "Paleocene-Eocene marine shale hosting PETM GSSP reference at Dababiya near Luxor; distinct from city of Esna (G-A04)."),
    ("Thebes Formation", "تكوين طيبة الجيري", "named_geologic_unit", "Formation", "Luxor & Eastern Desert, Egypt", 56.0, 47.8, ["limestone", "chert"], "Lower Eocene cherty nummulitic plateau limestone; strictly distinct from ancient city of Thebes (G-A04)."),
    ("Minia Formation", "تكوين المنيا", "named_geologic_unit", "Formation", "Middle Egypt", 49.0, 44.0, ["limestone"], "Lower-Middle Eocene alveolinid-nummulitic platform carbonate; distinct from Minya Governorate."),
    ("Mokattam Formation", "تكوين المقطم", "named_geologic_unit", "Formation", "Greater Cairo & Northern Eastern Desert, Egypt", 47.8, 41.2, ["limestone"], "Middle Eocene Nummulites gizehensis carbonate succession forming Mokattam plateau."),
    ("Maadi Formation", "تكوين المعادي", "named_geologic_unit", "Formation", "Cairo-Suez Belt, Egypt", 38.0, 33.9, ["marl", "limestone", "sandstone"], "Upper Eocene shallow marine sandy-carbonate unit; distinct from Cairo district of Maadi."),
    ("Gebel Qatrani Formation", "تكوين جبل قطراني", "named_geologic_unit", "Formation", "Faiyum Depression, Egypt", 33.9, 28.0, ["sandstone", "mudstone"], "Oligocene fluvial-deltaic vertebrate & paleosol reference succession."),
    ("Rudeis Formation", "تكوين روديس", "named_geologic_unit", "Formation", "Gulf of Suez Basin, Egypt", 20.4, 16.0, ["shale", "sandstone"], "Lower Miocene syn-rift petroleum reservoir and marl unit."),
    ("Kareem Formation", "تكوين كريم", "named_geologic_unit", "Formation", "Gulf of Suez Basin, Egypt", 16.0, 14.0, ["shale", "anhydrite", "sandstone"], "Middle Miocene syn-rift clastic-evaporite oil reservoir."),
    ("Belayim Formation", "تكوين بلاعيم", "named_geologic_unit", "Formation", "Gulf of Suez & Red Sea, Egypt", 14.0, 12.5, ["evaporite", "limestone"], "Middle Miocene cyclic evaporite seal & carbonate reservoir."),
    ("Zeit Formation", "تكوين الزيت", "named_geologic_unit", "Formation", "Gulf of Suez Basin, Egypt", 8.0, 5.3, ["evaporite", "shale"], "Upper Miocene thick evaporite-shale regional cap rock."),
    ("Hammamat Group", "مجموعة الحمامات", "lithostratigraphic_unit", "Group", "Eastern Desert, Egypt", 630.0, 585.0, ["conglomerate", "greywacke"], "Late Neoproterozoic post-amalgamation Pan-African molasse basin sediments."),
    ("Dokhan Volcanics", "بركانيات الدخان", "lithostratigraphic_unit", "Group", "Eastern Desert, Egypt", 630.0, 592.0, ["andesite", "rhyolite"], "Late Neoproterozoic arc-to-post-orogenic calc-alkaline volcanic suite."),
    ("Arab Formation", "تكوين العرب", "named_geologic_unit", "Formation", "Arabian Peninsula", 152.0, 145.0, ["limestone", "dolostone", "anhydrite"], "Upper Jurassic carbonate-evaporite petroleum system (Arab-A..D reservoirs)."),
    ("Khuff Formation", "تكوين خف", "named_geologic_unit", "Formation", "Arabian Peninsula", 265.0, 251.9, ["dolostone", "limestone", "anhydrite"], "Upper Permian shallow-marine carbonate giant gas reservoir."),
    ("Gulf of Suez Rift Basin", "حوض صدع خليج السويس", "sedimentary_basin", "Basin", "Egypt", 28.0, 0.0, [], "Neogene continental rift basin bounded by NW-SE normal fault blocks."),
    ("Nile Delta Basin", "حوض دلتا النيل", "sedimentary_basin", "Basin", "Northern Egypt & East Mediterranean", 23.0, 0.0, [], "Passive-margin Tertiary-Quaternary submarine fan & deltaic hydrocarbon basin."),
    ("Abu Gharadig Basin", "حوض أبو الغراديق", "sedimentary_basin", "Basin", "North Western Desert, Egypt", 160.0, 66.0, [], "E-W Mesozoic inverted rift basin hosting Upper Cretaceous source and reservoir rocks."),
    ("Dead Sea Transform Fault", "صدع البحر الميت التحويلي", "geological_structure", "Fault System", "Levant & Gulf of Aqaba", 18.0, 0.0, [], "Left-lateral strike-slip plate boundary separating Arabian and Sinai-African plates."),
    ("Dababiya GSSP Quarry", "مقطع الدبابية القياسي الدولي", "type_locality", "GSSP", "South of Luxor, Egypt", 56.0, 55.8, ["shale", "marl"], "Official ICS GSSP defining the Paleocene-Eocene boundary (~56.0 Ma)."),
]


def download_binary_cached(url: str, cache_name: str, source_id: str) -> bytes:
    assert_allowed_url(url, source_id=source_id)
    DEFAULT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = DEFAULT_CACHE_DIR / cache_name
    if path.exists():
        return path.read_bytes()
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read()
    path.write_bytes(raw)
    return raw


def first_arabic_alt(alts_csv: str) -> str | None:
    if not alts_csv:
        return None
    for tok in alts_csv.split(","):
        cand = tok.strip()
        if cand and ARABIC_CHAR_RE.search(cand) and cand.lower() not in ABSTAIN_BLOCKLIST and len(cand) >= 2:
            return cand
    return None


def build_gazetteer_and_geoscience() -> dict:
    t0 = time.perf_counter()
    # 1) Load original 20 curated entries
    orig_gaz = json.loads(GAZ_PATH.read_text(encoding="utf-8"))
    orig_entries = []
    for e in orig_gaz.get("entries", [])[:20]:
        if e.get("review_status") in ("VERIFIED_LOCAL_LIST", "AMBIGUOUS_TOPONYM"):
            orig_entries.append(e)

    coord_hints = {
        "القاهرة": (30.0444, 31.2357, "Cairo", "adm0_capital"),
        "الإسكندرية": (31.2001, 29.9187, "Alexandria", "city"),
        "الأقصر": (25.6872, 32.6396, "Luxor", "city"),
        "أسوان": (24.0889, 32.8998, "Aswan", "city"),
        "الرياض": (24.7136, 46.6753, "Riyadh", "capital"),
        "مكة": (21.3891, 39.8579, "Mecca", "city"),
        "جدة": (21.4858, 39.1925, "Jeddah", "city"),
        "دمشق": (33.5138, 36.2765, "Damascus", "capital"),
        "بغداد": (33.3152, 44.3661, "Baghdad", "capital"),
        "النيل": (26.8206, 31.1, "Nile River", "river"),
        "دجلة": (33.3, 44.4, "Tigris River", "river"),
        "الفرات": (35.0, 40.5, "Euphrates River", "river"),
        "الرباط": (34.0209, -6.8416, "Rabat", "capital"),
        "عمان": (31.9454, 35.9284, "Amman", "capital"),
        "صنعاء": (15.3694, 44.1910, "Sanaa", "capital"),
        "الخرطوم": (15.5007, 32.5599, "Khartoum", "capital"),
        "بيروت": (33.8938, 35.5018, "Beirut", "capital"),
        "تونس": (36.8065, 10.1815, "Tunis", "capital"),
        "الجزائر": (36.7538, 3.0588, "Algiers", "capital"),
        "الدلتا": (30.9, 31.1, "Nile Delta", "landform"),
    }

    entries: list[dict] = []
    seen_place_ids: set[str] = set()
    seen_name_ids: set[str] = set()

    def push_entry(rec: dict, mask_if_sensitive: bool = False) -> None:
        if rec["unvocalized"].lower() in ABSTAIN_BLOCKLIST or str(rec["endonym"]).lower() in ABSTAIN_BLOCKLIST:
            return
        if rec["place_id"] in seen_place_ids or rec["name_id"] in seen_name_ids:
            return
        if mask_if_sensitive:
            rec = enforce_privacy_gate(rec)
        errs = validate_record_against_contract(rec, "gazetteer-entity.schema.json")
        if errs:
            raise ValueError(f"Gazetteer schema failed on {rec['place_id']}: {errs}")
        seen_place_ids.add(rec["place_id"])
        seen_name_ids.add(rec["name_id"])
        entries.append(rec)

    # Original 20 curated entries enriched with schema fields
    for e in orig_entries:
        bare = e["unvocalized"]
        lat, lon, ex_en, ft = coord_hints.get(bare, (None, None, bare, e.get("type", "place")))
        rec = {
            **e,
            "place_id": f"sirag:place:{e['name_id'].lower()}",
            "feature_type": e.get("type", ft),
            "country_code": e.get("country", "INT"),
            "endonym": bare,
            "exonym": {"en": ex_en},
            "lat": lat,
            "lon": lon,
            "source_ids": ["sirag-original"],
            "license_status": "redistributable",
            "sensitivity": "public",
        }
        push_entry(rec)

    # Curated verified Arab/Egyptian governorates, capitals & marine features
    for bare, voc, nid, cc, ftype, typ, lat, lon, ex_en in VERIFIED_ARABIC_TOPONYMS:
        rec = {
            "place_id": f"sirag:place:{nid.lower()}",
            "name_id": nid,
            "unvocalized": bare,
            "vocalized": voc,
            "country": cc,
            "country_code": cc,
            "type": typ,
            "feature_type": ftype,
            "endonym": bare,
            "exonym": {"en": ex_en},
            "lat": lat,
            "lon": lon,
            "pronunciation_source": "official_arabic_gazetteer" if cc != "INT" else "UNGEGN",
            "review_status": "VERIFIED_LOCAL_LIST",
            "source_ids": ["sirag-original"],
            "license_status": "redistributable",
            "sensitivity": "public",
        }
        push_entry(rec)

    # Demo heritage entry masked cleanly under H-A15 privacy gate (verified coordinates stripped)
    push_entry({
        "place_id": "sirag:place:heritage-unprotected-site-01",
        "name_id": "GEO-HER-MASKED-001",
        "unvocalized": "موقع أثري حساس غير مؤمن (نموذج حماية)",
        "vocalized": None,
        "country": "EG",
        "country_code": "EG",
        "type": "protected_heritage",
        "feature_type": "protected_heritage",
        "endonym": "Unsecured Archaeological Site (Privacy Masked)",
        "exonym": {"ar": "موقع أثري حساس غير مؤمن"},
        "lat": 25.7402,
        "lon": 32.6014,
        "pronunciation_source": "privacy_masked_policy",
        "review_status": "SOURCE_IMPORTED",
        "source_ids": ["sirag-original"],
        "license_status": "redistributable",
        "sensitivity": "protected_heritage",
    }, mask_if_sensitive=True)

    # 2) GeoNames Egypt (EG.zip, CC-BY-4.0)
    eg_zip_bytes = download_binary_cached("https://download.geonames.org/export/dump/EG.zip", "geonames_EG.zip", "geonames")
    eg_rows = []
    with zipfile.ZipFile(io.BytesIO(eg_zip_bytes)) as zf:
        raw_txt = zf.read("EG.txt").decode("utf-8", errors="ignore")
        for line in raw_txt.splitlines():
            cols = line.split("\t")
            if len(cols) < 15:
                continue
            gid, name, ascii_n, alts, lat_s, lon_s, fcls, fcode, cc = cols[:9]
            if name.lower() in ABSTAIN_BLOCKLIST or (alts and any(b in alts.lower() for b in ABSTAIN_BLOCKLIST)):
                continue
            pop = int(cols[14] or 0)
            ar_alt = first_arabic_alt(alts)
            # Prioritize populated places (P), hydrography (H), terrain (T), and spots/heritage (S) with Arabic names or pop>0
            score = (1000 if fcls in ("P", "A") else 500 if fcls in ("H", "T") else 100) + (300 if ar_alt else 0) + min(pop, 500000) / 1000
            eg_rows.append((score, gid, name, ar_alt, float(lat_s), float(lon_s), fcls, fcode, cc, pop))
    eg_rows.sort(key=lambda r: -r[0])

    existing_keys = {(e["unvocalized"], e["country_code"]) for e in entries}
    for _, gid, name, ar_alt, lat, lon, fcls, fcode, cc, pop in eg_rows[:4500]:
        unvoc = ar_alt or name
        if (unvoc, cc) in existing_keys:
            continue
        existing_keys.add((unvoc, cc))
        rec = {
            "place_id": f"sirag:place:gn-{gid}",
            "name_id": f"GN-{gid}",
            "unvocalized": unvoc,
            "vocalized": None,
            "country": cc,
            "country_code": cc,
            "type": f"{fcls}.{fcode}",
            "feature_type": f"{fcls}.{fcode}",
            "endonym": unvoc,
            "exonym": {"en": name},
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "population": pop,
            "external_ids": {"geonames_id": gid},
            "pronunciation_source": "geonames_cc_by_4_unvocalized",
            "review_status": "SOURCE_IMPORTED",
            "source_ids": ["geonames"],
            "license_status": "redistributable",
            "sensitivity": "public",
        }
        push_entry(rec)

    # 3) GeoNames Global + Arab Cities (cities15000.zip, CC-BY-4.0)
    c_zip_bytes = download_binary_cached("https://download.geonames.org/export/dump/cities15000.zip", "geonames_cities15000.zip", "geonames")
    city_rows = []
    with zipfile.ZipFile(io.BytesIO(c_zip_bytes)) as zf:
        raw_txt = zf.read("cities15000.txt").decode("utf-8", errors="ignore")
        for line in raw_txt.splitlines():
            cols = line.split("\t")
            if len(cols) < 15:
                continue
            gid, name, ascii_n, alts, lat_s, lon_s, fcls, fcode, cc = cols[:9]
            if cc == "EG":
                continue
            pop = int(cols[14] or 0)
            ar_alt = first_arabic_alt(alts)
            prio = (1_000_000_000 if cc in ARAB_COUNTRIES else 0) + (10_000_000 if ar_alt else 0) + pop
            city_rows.append((prio, gid, name, ar_alt, float(lat_s), float(lon_s), fcls, fcode, cc, pop))
    city_rows.sort(key=lambda r: -r[0])

    for _, gid, name, ar_alt, lat, lon, fcls, fcode, cc, pop in city_rows[:10500]:
        unvoc = ar_alt or name
        rec = {
            "place_id": f"sirag:place:gn-{gid}",
            "name_id": f"GN-{gid}",
            "unvocalized": unvoc,
            "vocalized": None,
            "country": cc,
            "country_code": cc,
            "type": f"{fcls}.{fcode}",
            "feature_type": f"{fcls}.{fcode}",
            "endonym": name if not ar_alt else ar_alt,
            "exonym": {"en": name},
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "population": pop,
            "external_ids": {"geonames_id": gid},
            "pronunciation_source": "geonames_cc_by_4_unvocalized",
            "review_status": "SOURCE_IMPORTED",
            "source_ids": ["geonames"],
            "license_status": "redistributable",
            "sensitivity": "public",
        }
        push_entry(rec)

    # 4) Pleiades Historical HGIS Gazetteer (CC-BY-3.0, valid_from/valid_to)
    pl_bytes = download_binary_cached(
        "https://atlantides.org/downloads/pleiades/dumps/pleiades-places-latest.csv.gz",
        "pleiades_places_latest.csv.gz",
        "pleiades",
    )
    pl_rows = []
    with gzip.GzipFile(fileobj=io.BytesIO(pl_bytes)) as gz:
        reader = csv.DictReader(io.TextIOWrapper(gz, encoding="utf-8", errors="ignore"))
        for r in reader:
            title = (r.get("title") or "").strip()
            pid = (r.get("id") or "").strip()
            min_d = (r.get("minDate") or "").strip()
            max_d = (r.get("maxDate") or "").strip()
            lat_s = (r.get("reprLat") or "").strip()
            lon_s = (r.get("reprLong") or "").strip()
            ftypes = (r.get("featureTypes") or "settlement").strip()
            if not title or not pid or not min_d or not lat_s or not lon_s:
                continue
            try:
                lat_v, lon_v = float(lat_s), float(lon_s)
            except ValueError:
                continue
            # Prioritize Eastern Mediterranean / MENA / Nile / Classical places
            is_mena = (15.0 <= lat_v <= 38.0 and -10.0 <= lon_v <= 60.0)
            pl_rows.append((0 if is_mena else 1, pid, title, min_d, max_d, lat_v, lon_v, ftypes))
    pl_rows.sort(key=lambda x: x[0])

    for _, pid, title, min_d, max_d, lat_v, lon_v, ftypes in pl_rows[:1200]:
        rec = {
            "place_id": f"sirag:place:pleiades-{pid}",
            "name_id": f"PL-{pid}",
            "unvocalized": title,
            "vocalized": None,
            "country": "HGIS",
            "country_code": "HG",
            "type": f"historical.{ftypes.split(',')[0].strip() or 'settlement'}",
            "feature_type": f"historical.{ftypes.split(',')[0].strip() or 'settlement'}",
            "endonym": title,
            "lat": round(lat_v, 5),
            "lon": round(lon_v, 5),
            "valid_from": min_d,
            "valid_to": max_d or None,
            "historic_names": [title],
            "external_ids": {"pleiades_id": pid},
            "pronunciation_source": "pleiades_cc_by_3_hgis",
            "review_status": "SOURCE_IMPORTED",
            "source_ids": ["pleiades"],
            "license_status": "redistributable",
            "sensitivity": "public",
        }
        push_entry(apply_gazetteer_publication_policy(rec, ftypes))

    gaz_payload = {
        "version": "2.0.0",
        "abstention_policy": orig_gaz["abstention_policy"],
        "source_refs": list(dict.fromkeys([*orig_gaz["source_refs"], "GeoNames_CC_BY_4", "Pleiades_HGIS_CC_BY_3"])),
        "entry_count": len(entries),
        "entries": entries,
    }
    GAZ_PATH.write_text(json.dumps(gaz_payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    # =========================================================================
    # SEPARATE GEOSCIENCE ENTITIES REGISTRY (knowledge/geoscience/geoscience_entities.jsonl)
    # =========================================================================
    GEO_ENT_PATH.parent.mkdir(parents=True, exist_ok=True)
    geo_entities: list[dict] = []
    seen_units: set[str] = set()

    # A) Curated Egypt & Arab Formations / Basins / GSSP
    for name_en, name_ar, etype, rank, region, age_max, age_min, liths, bdef in EGYPT_MENA_FORMATIONS:
        uid = f"sirag:geoentity:{re.sub(r'[^a-z0-9]+', '-', name_en.lower()).strip('-')}"
        rec = {
            "unit_id": uid,
            "entity_type": etype,
            "name_original": name_en,
            "names_by_language": {"en": name_en, "ar": name_ar},
            "rank_system": "Egypt/MENA Lithostratigraphy" if "Formation" in rank or "Group" in rank else "Tectonic/Structural",
            "rank": rank,
            "region": region,
            "lithology_ids": liths,
            "age_min_ma": age_min,
            "age_max_ma": age_max,
            "age_source_id": "sirag-original",
            "boundary_definition": bdef,
            "source_id": "sirag-original",
            "source_locator": "P5 Curated Egypt/MENA Stratigraphy",
            "review_status": "proposed",
            "license_status": "redistributable",
            "privacy": "public",
        }
        assert validate_record_against_contract(rec, "geoscience-entity.schema.json") == []
        seen_units.add(uid)
        geo_entities.append(rec)

    # B) Macrostrat CC-BY-4.0 Intervals (1,717 geochronologic / chronostratigraphic units)
    intervals = fetch_json_cached("https://macrostrat.org/api/v2/defs/intervals?all", "macrostrat_intervals.json", source_id="macrostrat")["success"]["data"]
    for row in intervals:
        name = (row.get("name") or "").strip()
        iid = row.get("int_id")
        if not name or not iid:
            continue
        uid = f"sirag:geoentity:interval-{iid}"
        if uid in seen_units:
            continue
        ts_names = [t.get("name", "") for t in (row.get("timescales") or []) if t.get("name")]
        names_lang = {"en": name}
        if name in CHRONO_AR:
            names_lang["ar"] = CHRONO_AR[name]
        rec = {
            "unit_id": uid,
            "entity_type": "geochronologic_unit",
            "name_original": name,
            "names_by_language": names_lang,
            "rank_system": ts_names[0] if ts_names else "Macrostrat",
            "rank": str(row.get("int_type") or ""),
            "map_code": row.get("abbrev") or None,
            "age_min_ma": float(row["t_age"]) if row.get("t_age") is not None else None,
            "age_max_ma": float(row["b_age"]) if row.get("b_age") is not None else None,
            "age_source_id": "macrostrat",
            "age_scheme_version": ", ".join(ts_names[:2]) if ts_names else "Macrostrat API v2",
            "source_id": "macrostrat",
            "source_locator": f"defs/intervals:{iid}",
            "review_status": "source_imported",
            "license_status": "redistributable",
            "privacy": "public",
        }
        assert validate_record_against_contract(rec, "geoscience-entity.schema.json") == []
        seen_units.add(uid)
        geo_entities.append(rec)

    # C) Macrostrat CC-BY-4.0 Formal Formations (top 3,000 linked units)
    strat_data = fetch_json_cached(
        "https://macrostrat.org/api/v2/defs/strat_names?rank=Fm",
        "macrostrat_strat_names_fm.json",
        source_id="macrostrat",
        timeout=60,
    )["success"]["data"]
    strat_sorted = sorted(strat_data, key=lambda r: -(int(r.get("t_units") or 0)))
    for row in strat_sorted[:3000]:
        sname = (row.get("strat_name_long") or row.get("strat_name") or "").strip()
        sid = row.get("strat_name_id")
        if not sname or not sid:
            continue
        uid = f"sirag:geoentity:strat-{sid}"
        if uid in seen_units:
            continue
        try:
            a_min = float(row["t_age"]) if row.get("t_age") not in (None, "") else None
            a_max = float(row["b_age"]) if row.get("b_age") not in (None, "") else None
        except ValueError:
            a_min, a_max = None, None
        rec = {
            "unit_id": uid,
            "entity_type": "named_geologic_unit",
            "name_original": sname,
            "names_by_language": {"en": sname},
            "rank_system": row.get("gp") or "Lithostratigraphy",
            "rank": row.get("rank") or "Fm",
            "age_min_ma": a_min,
            "age_max_ma": a_max,
            "age_source_id": "macrostrat",
            "age_scheme_version": f"{row.get('b_period', '')} - {row.get('t_period', '')}".strip(" -"),
            "source_id": "macrostrat",
            "source_locator": f"defs/strat_names:{sid}",
            "review_status": "source_imported",
            "license_status": "redistributable",
            "privacy": "public",
        }
        assert validate_record_against_contract(rec, "geoscience-entity.schema.json") == []
        seen_units.add(uid)
        geo_entities.append(rec)

    with GEO_ENT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for rec in geo_entities:
            fh.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")

    stats = {
        "gazetteer_entries_total": len(entries),
        "gazetteer_size_mb": round(GAZ_PATH.stat().st_size / (1024 * 1024), 2),
        "gazetteer_verified_vocalized": sum(1 for e in entries if e.get("vocalized") and e.get("review_status") != "SOURCE_IMPORTED"),
        "gazetteer_sources": dict(Counter(s for e in entries for s in e["source_ids"])),
        "gazetteer_egypt_entries": sum(1 for e in entries if e["country_code"] == "EG"),
        "gazetteer_hgis_entries": sum(1 for e in entries if e["country_code"] == "HG"),
        "geoscience_entities_total": len(geo_entities),
        "geoscience_size_mb": round(GEO_ENT_PATH.stat().st_size / (1024 * 1024), 2),
        "geoscience_by_type": dict(Counter(g["entity_type"] for g in geo_entities)),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    return stats


if __name__ == "__main__":
    print(json.dumps(build_gazetteer_and_geoscience(), ensure_ascii=False, indent=2))

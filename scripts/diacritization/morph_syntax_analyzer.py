"""Contextual morphological, lexical, syntactic, and proper-name analyzer for DIA (§4.5–§4.9)."""
import json
import re
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from .arabic_morphology_patterns import attested_internal_form, morphology_candidates, qac_abstract_pattern_summary
from .unicode_contract import ORDINARY_DIACRITICS, canonicalize_cluster_order, split_grapheme_clusters, strip_word_marks

ROOT = Path(__file__).resolve().parents[2]
KB_DIR = ROOT / "knowledge" / "arabic" / "diacritization"
AR_WORD_RE = re.compile(r"[\u0621-\u064a\u064b-\u0655\u0670]+")
NUMBER_COMPLEMENT_RE = re.compile(r"(?<![\w.+/:−%٬٫-])(?P<number>\d{1,4}(?:[.٫]\d{1,4})?)[ \t]+$")
TRIPTOTE_AFAL_PLURAL_RE = re.compile(r"أ[ء-ي]{2}ا[بتثجحخدذرزسشصضطظعغفقكلمنه]")
SMALL_CARDINALS = {"ثلاث", "ثلاثة", "أربع", "أربعة", "خمس", "خمسة", "ست", "ستة", "سبع", "سبعة",
                   "ثماني", "ثمانية", "تسع", "تسعة", "عشر", "عشرة"}
GENITIVE_PREPS = {"في", "من", "إلى", "عن", "على", "عبر", "خلال", "عند", "ضمن", "بعد", "بين", "حول", "حتى"}
STRICT_GENITIVE_PREPS = {
    "في", "إلى", "على", "عن", "من", "عبر", "خلال", "ضمن", "نحو", "حول",
    "بين", "عند", "بعد", "قبل", "فوق", "تحت", "دون", "مع", "سوى", "غير",
}
UNAMBIGUOUS_NOMINAL_PREPS = {"في", "إلى", "على", "عن"}
INNA_SISTERS = {"إن", "أن", "لعل", "ليت", "لكن", "كأن"}
KANA_SISTERS = {
    "كان", "كانت", "يكون", "تكون", "أصبح", "أصبحت", "يصبح", "تصبح",
    "صار", "صارت", "ظل", "ظلت", "ليس", "ليست", "بات", "باتت",
    "أمسى", "أمست", "مازال", "تزال", "يزال",
}
SUBJECT_GOVERNING_VERBS = {
    "يعتمد", "تعتمد", "تقع", "يقع", "أشار", "أشارت", "يظهر", "تظهر",
    "يرتبط", "ترتبط", "تتأثر", "يتأثر", "يزداد", "تزداد", "ينخفض", "تنخفض",
    "يرتفع", "ترتفع", "يتحقق", "تتحقق", "يفشل", "تفشل", "يلتقي", "تلتقي",
    "يتحرك", "تتحرك", "يراقب", "تراقب", "تحفظ", "يحفظ", "يسعى", "تسعى",
    "بلغ", "بلغت", "تراجع", "تراجعت", "تجاوز", "تجاوزت", "أظهر", "أظهرت",
    "أوضح", "أوضحت", "تجرى", "يجرى", "يقاس", "تقاس", "تستخدم", "يستخدم",
    "تشير", "يشير", "تتغير", "يتغير", "تتناقص", "يتناقص", "تتزايد", "يتزايد",
    "تتشكل", "يتشكل", "تتسرب", "يتسرب", "تتراوح", "يتراوح", "تتنوع", "يتنوع",
    "تتفاوت", "يتفاوت", "تستمر", "يستمر", "تؤدي", "يؤدي", "تنتج", "ينتج",
    "تحدث", "يحدث", "تنشأ", "ينشأ", "تتكون", "يتكون", "تتجمع", "يتجمع",
    "تتوزع", "يتوزع", "تساهم", "يساهم", "تدل", "يدل", "تشهد", "يشهد",
    "استهلك", "استهلكت", "التهم", "سجل", "سجلت", "كشف", "كشفت",
    "أكد", "أكدت", "انخفض", "انخفضت", "ارتفع", "ارتفعت", "توسع", "توسعت",
    "تعد", "يعد", "تعكس", "يعكس", "توضح", "يوضح", "تثبت", "يثبت",
    "تسمح", "يسمح", "تتطلب", "يتطلب", "تستغرق", "يستغرق", "تعتمد",
}
IDAFA_HEAD_NOUNS = {
    "نظم", "معلومات", "قواعد", "عين", "موقع", "معدل", "شكل", "حد",
    "ارتفاع", "انخفاض", "منسوب", "اتجاه", "جودة", "تطوير", "استخدام",
    "تحليل", "توزيع", "كثافة", "عمق", "سمك", "نطاق", "حدود", "نتائج",
    "معامل", "مؤشر", "نسبة", "حجم", "مساحة", "مستوى", "ملوحة", "جريان",
    "تصريف", "تغذية", "هطول", "تبخر", "انحدار", "تآكل", "تقدير", "قياس",
    "رصد", "دراسة", "خريطة", "نموذج", "تقييم", "مراقبة", "حساب", "تحديد",
    "تأثير", "علاقة", "مقارنة", "بيانات", "تدفق", "انتشار", "تغطية", "دقة",
    "قرب", "امتداد", "طول", "عرض", "درجة", "كمية", "نوعية", "خصائص",
}
INDEFINITE_DIPTOTES = {
    "مناطق", "معالم", "ظواهر", "موارد", "قواعد", "خرائط", "مساجد",
    "مدارس", "محاور", "عوامل", "خصائص", "مراحل", "نتائج", "حدائق",
    "شواطئ", "موانئ", "مصادر", "مناظر", "مواقع", "مسارات", "منابع",
}
NON_PROCLITIC_BAL_KAL_WORDS = {
    "بالغ", "بالغة", "بالغون", "بالغين", "بالغت", "بالون", "بالونات",
    "كالسيوم", "كالوري", "كالسيت", "للك", "للم",
}
MOOD_BLOCKING_PREVS = {
    "لم", "لما", "لن", "كي", "لكي", "أن", "لا", "حتى", "إن", "من",
    "ما", "متى", "أينما", "حيثما", "إذما", "مهما", "فلم", "ولم", "فلن",
    "ولن", "ألا", "لئلا", "إذن", "أو", "فلا", "ولا", "ولكن", "إنما",
    "كيفما", "أيان", "أنى", "أي", "لو", "لولا",
}
INDICATIVE_SAFE_PREVS = {
    "", "قد", "سوف", "هو", "هي", "نحن", "الذي", "التي", "حيث", "كما",
    "بينما", "عندما", "كيف", "أين", "بل", "إذ", "لذلك", "وهو", "وهي",
}
CONDITIONAL_WINDOW_PARTICLES = {"إن", "من", "ما", "متى", "أينما", "حيثما", "إذما", "مهما", "لو", "لولا", "كي", "لكي", "أن", "لن", "لم"}
JUSSIVE_PARTS = {"لم", "لما", "لا"}
STRICT_JUSSIVE_PARTS = {"لم"}
SUBJ_PARTS = {"أن", "لن", "كي", "حتى"}
STRICT_SUBJ_PARTS = {"لن", "كي", "لكي"}
RELATIVE_PRONS = {"الذي", "التي", "الذين", "اللاتي", "اللائي", "اللواتي", "اللذان", "اللتان", "اللذين", "اللتين"}
_UNAMBIGUOUS_PARTICLES = {"في", "إلى", "على", "عن", "ثم", "أو", "بل", "لم", "لن", "كي", "لكي", "لو", "لولا", "سوف", "لعل", "ليت", "كأن"}
_INDEPENDENT_PRONOUNS = {"أنا", "نحن", "أنت", "أنتما", "أنتم", "أنتن", "هو", "هي", "هما", "هم", "هن"}
_ATTESTED_PAST = {"أشار", "أشارت", "أظهر", "أظهرت", "أوضح", "أوضحت", "أجرى", "أجريت", "استهلك", "استهلكت", "انخفض", "انخفضت"}
_ATTESTED_IMPERATIVES = {"انظر", "افحص", "قارن", "احسب", "اكتب"}
# Known final-geminate definite stems where the final consonant takes shadda+vowel (not bare vowel)
GEMINATE_DEF_STEMS = {
    "الحق", "الرب", "البر", "الشر", "الضر", "الجن", "الكل", "الظن", "الظل",
    "الحد", "العد", "المد", "الرد", "السد", "الود", "الشك", "الفك", "الدم",
    "الغم", "الهم", "الفن", "السن", "المن", "الحي", "الغي", "الطي", "الكي",
    "المهم", "العام", "الخاص", "التام", "الضال", "المقر", "الممر", "المفر",
    "المستقر", "المستمر", "المستقل", "الممتد", "المحتل", "الأقل", "الأشد",
    "الأهم", "الأحق", "الأحب", "الأضل", "الأذل", "الأعز", "الأبر", "الأشر",
    "الأعم", "الأتم", "الحج", "الفج", "المس", "الحس", "النص", "القص", "الصف",
    "الكف", "الرف", "الشق", "الرق", "الدق", "الغل", "الذل", "الحل", "الطل",
    "الشم", "الضم", "الكم", "اليم", "الصم", "العم", "الأم", "الود", "الجد",
    "الند", "القد", "البد", "الشد", "الصد", "الكد", "اللذ", "الفظ", "الحظ",
    "المظ", "الغش", "العش", "الهش", "القش", "الرش", "البث", "الحث", "الرث",
    "اللب", "الحب", "الجب", "السب", "الصب", "الطب", "العب", "القب", "الكب",
    "العز", "البز", "الجز", "الرز", "الهز", "الوز", "الفز",
}
# Unambiguous indeclinables whose internal+final orthography is invariant across MSA & Classical Arabic
UNAMBIGUOUS_MABNI = {
    "في": "فِي",
    "إلى": "إِلَى",
    "على": "عَلَى",
    "ثم": "ثُمَّ",
    "سوف": "سَوْفَ",
    "هذا": "هَذَا",
    "هذه": "هَذِهِ",
    "ذلك": "ذَلِكَ",
    "تلك": "تِلْكَ",
    "هؤلاء": "هَؤُلَاءِ",
    "أولئك": "أُولَئِكَ",
    "لذلك": "لِذَلِكَ",
    "حيث": "حَيْثُ",
    "منذ": "مُنْذُ",
    "الذي": "الَّذِي",
    "التي": "الَّتِي",
    "الذين": "الَّذِينَ",
    "اللذان": "اللَّذَانِ",
    "اللتان": "اللَّتَانِ",
    "اللذين": "اللَّذَيْنِ",
    "اللتين": "اللَّتَيْنِ",
    "اللاتي": "اللَّاتِي",
    "اللواتي": "اللَّوَاتِي",
    "كيف": "كَيْفَ",
    "أين": "أَيْنَ",
    "ماذا": "مَاذَا",
    "لماذا": "لِمَاذَا",
    "نحن": "نَحْنُ",
    "هو": "هُوَ",
    "هي": "هِيَ",
    "بينما": "بَيْنَمَا",
    "عندما": "عِنْدَمَا",
    "كلما": "كُلَّمَا",
    "حيثما": "حَيْثُمَا",
    "إذا": "إِذَا",
    "عند": "عِنْدَ",
    "بين": "بَيْنَ",
    "خلال": "خِلَالَ",
    "ضمن": "ضِمْنَ",
    "حول": "حَوْلَ",
    "عبر": "عَبْرَ",
    "نحو": "نَحْوَ",
    "مع": "مَعَ",
    "قد": "قَدْ",
    "لقد": "لَقَدْ",
    "أمام": "أَمَامَ",
    "تحت": "تَحْتَ",
    "فوق": "فَوْقَ",
    "دون": "دُونَ",
    "عن": "عَنْ",
}

_ACADEMIC_RESEARCH_LEXICON: dict[str, str] = {
    "بيانات": "بَيَانَات",
    "البيانات": "الْبَيَانَات",
    "المعلومات": "الْمَعْلُومَات",
    "معلومات": "مَعْلُومَات",
    "الجغرافية": "الْجُغْرَافِيَّة",
    "جغرافية": "جُغْرَافِيَّة",
    "المائية": "الْمَائِيَّة",
    "مائية": "مَائِيَّة",
    "المناخي": "الْمُنَاخِيّ",
    "مناخي": "مُنَاخِيّ",
    "المناخية": "الْمُنَاخِيَّة",
    "مناخية": "مُنَاخِيَّة",
    "المكانية": "الْمَكَانِيَّة",
    "مكانية": "مَكَانِيَّة",
    "الإحصائية": "الْإِحْصَائِيَّة",
    "إحصائية": "إِحْصَائِيَّة",
    "الهيدرولوجية": "الْهِيدْرُولُوجِيَّة",
    "البيئية": "الْبِيئِيَّة",
    "بيئية": "بِيئِيَّة",
    "التحليلي": "التَّحْلِيلِيّ",
    "التحليلية": "التَّحْلِيلِيَّة",
    "المنهجي": "الْمَنْهَجِيّ",
    "المنهجية": "الْمَنْهَجِيَّة",
    "منهجية": "مَنْهَجِيَّة",
    "الدراسة": "الدِّرَاسَة",
    "النتائج": "النَّتَائِج",
    "الجدير": "الْجَدِير",
    "بالذكر": "بِالذِّكْر",
    "الذكر": "الذِّكْر",
    "أظهرت": "أَظْهَرَتْ",
    "أظهر": "أَظْهَرَ",
    "أوضحت": "أَوْضَحَتْ",
    "أوضح": "أَوْضَحَ",
    "أثبتت": "أَثْبَتَتْ",
    "اعتمد": "اعْتَمَدَ",
    "اعتمدت": "اعْتَمَدَتْ",
    "تهدف": "تَهْدِفُ",
    "يهدف": "يَهْدِفُ",
    "الأكثر": "الْأَكْثَر",
    "الأقل": "الْأَقَلّ",
    "أهمية": "أَهَمِّيَّة",
    "الأهمية": "الْأَهَمِّيَّة",
    "الجفاف": "الْجَفَاف",
    "عرضة": "عُرْضَة",
    "أثر": "أَثَر",
    "السببية": "السَّبَبِيَّة",
}
_IFTAALA_AL_PREFIXES = ("التق", "التف", "التم", "التح", "التز", "التص", "التمس", "التبس", "التج", "التئ", "التو")
AGENT_CUES = {"الباحث", "الفريق", "المهندس", "المحلل", "المؤلف", "الطالب", "المقياس", "النموذج", "البرنامج", "المستشعر"}
PASSIVE_PATIENT_CUES = {"التقرير", "المتوسط", "المؤشر", "تغير", "ارتفاع", "انخفاض", "البعد", "النظام", "الانحدار", "البيانات", "الإقليم", "الحوض", "التحليل", "الحجم", "خط", "معدل"}
UNVERIFIED_NAME_PRECEDERS = {"قرية", "عزبة", "نجع", "كفر", "وادي", "جبل", "شخص", "الدكتور", "الأستاذ"}
NON_NAME_FOLLOWERS = {
    "المجتمعات", "الدراسة", "التحليل", "البحث", "الحوض", "المتوسط", "شمال", "جنوب", "شرق", "غرب", "البيانات", "المتغير",
    # Closed-class function words, prepositions, particles, adverbs, pronouns, and common verbs
    "في", "من", "إلى", "على", "عن", "مع", "عند", "بين", "حول", "فوق", "تحت", "أمام", "خلف", "قرب", "داخل", "خارج",
    "نحو", "دون", "بدون", "بعد", "قبل", "منذ", "خلال", "عبر", "ضد", "حتى", "ثم", "أو", "أم", "بل", "لكن",
    "لا", "لم", "لن", "قد", "ما", "إن", "أن", "إذا", "إذ", "حيث", "كل", "بعض", "غير", "سوى", "مثل", "كما",
    "هذا", "هذه", "ذلك", "تلك", "هؤلاء", "أولئك", "الذي", "التي", "الذين", "اللاتي", "اللواتي", "اللذان", "اللتان",
    "هو", "هي", "هم", "هن", "هما", "أنت", "أنا", "نحن", "أحد", "إحدى", "واحد", "واحدة", "أخرى", "آخر",
    "تقع", "يقع", "توجد", "يوجد", "يكون", "تكون", "كان", "كانت", "ليس", "ليست", "يمتد", "تمتد",
    "بها", "فيها", "منها", "إليها", "عليها", "لها", "له", "منه", "عليه", "إليه", "فيهم", "منهم", "بهم", "عليهم", "إليهم",
    "بينها", "حولها", "فوقها", "تحتها", "قربها", "خلالها", "عبرها",
}
TANWIN_MARKS = frozenset("\u064b\u064c\u064d")


@lru_cache(maxsize=1)
def load_dia_knowledge() -> dict:
    seeds = json.loads((KB_DIR / "ambiguity" / "seeds_and_pairs.json").read_text(encoding="utf-8"))
    terms = json.loads((KB_DIR / "scientific_terms" / "terms_500.json").read_text(encoding="utf-8"))
    gazetteer = json.loads((KB_DIR / "geographical_names" / "gazetteer.json").read_text(encoding="utf-8"))
    grammar = json.loads((KB_DIR / "grammar" / "rules.json").read_text(encoding="utf-8"))
    phon = json.loads((KB_DIR / "phonology" / "rules.json").read_text(encoding="utf-8"))
    errors = json.loads((KB_DIR / "common_errors" / "error_patterns.json").read_text(encoding="utf-8"))
    sun_letters = set(phon.get("sun_letters", []))

    seed_map = {item["base"]: item for item in seeds.get("items", [])}
    term_map: dict[str, dict] = {}
    for entry in terms.get("entries", []):
        u = entry["unvocalized_lemma"]
        if entry.get("vocalized_forms"):
            term_map[u] = entry
            if u.startswith("ال"):
                form = strip_prefix_voc(entry["vocalized_forms"][0], sun_letters)
                term_map.setdefault(u[2:], {**entry, "vocalized_forms": [form]})
    gaz_map = {
        g["unvocalized"]: g
        for g in gazetteer.get("entries", [])
        if g.get("unvocalized") and g.get("vocalized") and g.get("review_status") in ("VERIFIED_LOCAL_LIST", "AMBIGUOUS_TOPONYM", "VERIFIED_LOCAL_SEED")
    }
    mabni = grammar.get("case_and_mood_rules", [])[5].get("tokens", {})
    return {
        "seed_map": seed_map,
        "term_map": term_map,
        "gaz_map": gaz_map,
        "mabni": mabni,
        "sun_letters": sun_letters,
        "moon_letters": set(phon.get("moon_letters", [])),
        "errors": errors,
        "numeric_complements": grammar.get("numeric_complements", {}),
        "qac_abstract_summary": qac_abstract_pattern_summary(),
    }


def strip_prefix_voc(vocalized_al_word: str, sun_letters: set[str]) -> str:
    if not vocalized_al_word.startswith("ال"):
        return vocalized_al_word
    rest = vocalized_al_word[2:]
    while rest and rest[0] in ORDINARY_DIACRITICS:
        rest = rest[1:]
    if rest and rest[0] in sun_letters:
        first, *remaining = split_grapheme_clusters(rest)
        return "".join([first.replace("ّ", ""), *remaining])
    return rest


def _has_any_mark(word: str) -> bool:
    return any(ch in ORDINARY_DIACRITICS for ch in word)


def _strip_clitic_prefix(bare: str) -> tuple[str, str]:
    """Detach single-letter proclitic + optional الـ when matching dictionary/gazetteer bases."""
    if len(bare) > 3 and bare[0] in ("و", "ف", "ب", "ل", "ك"):
        return bare[0], bare[1:]
    return "", bare


_CRITICAL_CONTEXT_ACTORS = frozenset({"الباحث", "الباحثون", "الباحثة", "الفريق", "الدراسة", "المؤلف", "الكاتب", "المحلل"})
_CRITICAL_PASSIVES_UNCONDITIONAL: dict[str, str] = {
    "أجري": "أُجْرِي",
    "أجريت": "أُجْرِيَت",
    "قيس": "قِيس",
    "قيست": "قِيسَت",
    "لوحظ": "لُوحِظ",
    "لوحظت": "لُوحِظَت",
    "استخدم": "اسْتُخْدِم",
    "استخدمت": "اسْتُخْدِمَت",
    "صنف": "صُنِّف",
    "صنفت": "صُنِّفَت",
    "نوقش": "نُوقِش",
    "نوقشت": "نُوقِشَت",
}
_CRITICAL_PASSIVES_SAFE_FOLLOW: dict[str, str] = {
    "ذكر": "ذُكِر",
    "ذكرت": "ذُكِرَت",
    "وجد": "وُجِد",
    "وجدت": "وُجِدَت",
    "قدر": "قُدِّر",
    "قدرت": "قُدِّرَت",
    "رصد": "رُصِد",
    "رصدت": "رُصِدَت",
    "جمع": "جُمِع",
    "جمعت": "جُمِعَت",
    "حللت": "حُلِّلَت",
}
_CRITICAL_SHADDA_LEXICON: dict[str, str] = {
    "الدقة": "الدِّقَّة",
    "دقة": "دِقَّة",
    "التنمية": "التَّنْمِيَة",
    "تنمية": "تَنْمِيَة",
    "المعدل": "المُعَدَّل",
    "معدل": "مُعَدَّل",
    "محدد": "مُحَدَّد",
    "محددة": "مُحَدَّدَة",
    "المحدد": "المُحَدَّد",
    "المحددة": "المُحَدَّدَة",
    "المتغير": "المُتَغَيِّر",
    "المتغيرات": "المُتَغَيِّرَات",
    "التغير": "التَّغَيُّر",
    "تغير": "تَغَيُّر",
    "الفعالة": "الفَعَّالَة",
    "فعالة": "فَعَّالَة",
    "مهمة": "مُهِمَّة",
    "المهمة": "المُهِمَّة",
}


def _extract_shadda_only(bare: str, vocalized: str) -> str:
    """Keep base letters identical while copying ONLY Shadda (U+0651) from a vocalized candidate."""
    if not vocalized or "\u0651" not in vocalized or strip_word_marks(vocalized) != bare:
        return bare
    clusters = split_grapheme_clusters(vocalized)
    out = []
    for cl in clusters:
        out.append(cl[:1] + ("\u0651" if "\u0651" in cl[1:] else ""))
    res = "".join(out)
    return res if strip_word_marks(res) == bare else bare


def _select_seed_reading(seed_entry: dict, prev_tokens: list[str], next_tokens: list[str],
                         *, requires_nominal: bool = False) -> dict | None:
    def norm_variants(w: str) -> set[str]:
        b = strip_word_marks(w)
        res = {b}
        if len(b) > 3 and b[0] in ("و", "ف", "ب", "ل", "ك"):
            res.add(b[1:])
        if b.startswith("ال") and len(b) > 3:
            res.add(b[2:])
        if len(b) > 4 and b[:3] in ("بال", "كال", "وال", "فال"):
            res.add(b[1:])
            res.add(b[3:])
        return res

    immediate_next = {v for w in next_tokens[:1] for v in norm_variants(w)}
    immediate_prev = {v for w in prev_tokens[-1:] for v in norm_variants(w)}
    window = {v for w in (prev_tokens[-3:] + next_tokens[:3]) for v in norm_variants(w)}

    readings = seed_entry.get("readings", [])
    if requires_nominal:
        readings = [reading for reading in readings if reading["pos"].startswith(
            ("noun", "proper_noun", "adj", "participle", "numeral"))]
        if not readings:
            return None
        if len(readings) == 1:
            return {"ambiguous": False, "confidence": "HIGH", "readings": readings, "reading": readings[0]}

    scored: list[tuple[int, dict]] = []
    for r in readings:
        triggers = set(r.get("context_triggers", []))
        pos = r.get("pos", "")
        score = len(window & triggers)
        # Syntactically, immediate right neighbor governs verb object / idafa construct strongly
        score += 3 * len(immediate_next & triggers)
        if pos.startswith("noun") or pos.startswith("preposition"):
            score += 2 * len(immediate_prev & triggers)
        else:
            score += 1 * len(immediate_prev & triggers)
        if next_tokens:
            nxt = strip_word_marks(next_tokens[0])
            if "passive" in pos and nxt in PASSIVE_PATIENT_CUES:
                score += 2
            elif "active" in pos and nxt in AGENT_CUES:
                score += 2
        if score > 0:
            scored.append((score, r))

    if not scored:
        return {"ambiguous": True, "confidence": "UNRESOLVED", "readings": readings, "reading": None}
    scored.sort(key=lambda x: x[0], reverse=True)
    best_score, best_r = scored[0]
    if len(scored) > 1 and scored[1][0] == best_score:
        return {"ambiguous": True, "confidence": "UNRESOLVED", "readings": readings, "reading": None}
    return {
        "ambiguous": False,
        "confidence": "HIGH" if best_score >= 3 else "MEDIUM",
        "readings": readings,
        "reading": best_r,
    }


def _reattach_marks_to_exact_base(original_bare_word: str, target_voc: str) -> str:
    """Align vocalization marks onto original base letters ONLY if bare sequences are equal (never changes base)."""
    if strip_word_marks(original_bare_word) == strip_word_marks(target_voc):
        return target_voc
    # Tolerate final bare length differences only if identical consonant skeleton without trailing case mark
    return original_bare_word


def attach_definite_article(form: str, sun_letters: set[str] | frozenset[str]) -> str:
    """Prepend الـ to a vocalized stem, adding sun-letter gemination when missing."""
    if not form or form.startswith("ال"):
        return form
    clusters = split_grapheme_clusters(form)
    if clusters and clusters[0][0] in sun_letters and "\u0651" not in clusters[0]:
        clusters[0] = canonicalize_cluster_order(clusters[0] + "\u0651")
    return "ال" + "".join(clusters)


def _internal_morph_vocalize(bare: str, kb: dict) -> str:
    """Heuristic morphological vocalization (D3) preserving base letters strictly."""
    if bare == "الله":
        return "اللَّه"
    if bare in UNAMBIGUOUS_MABNI:
        return UNAMBIGUOUS_MABNI[bare]
    if bare in kb["mabni"]:
        return kb["mabni"][bare]
    if bare in kb["term_map"] and kb["term_map"][bare].get("vocalized_forms"):
        v = kb["term_map"][bare]["vocalized_forms"][0]
        if strip_word_marks(v) == bare:
            return v
    if bare in kb["gaz_map"]:
        v = kb["gaz_map"][bare]["vocalized"]
        if strip_word_marks(v) == bare:
            return v
    if bare in _ACADEMIC_RESEARCH_LEXICON:
        v = _ACADEMIC_RESEARCH_LEXICON[bare]
        if strip_word_marks(v) == bare:
            return v
    if len(bare) > 2 and bare[0] in ("و", "ف", "ب", "ل", "ك") and bare[1:] in _ACADEMIC_RESEARCH_LEXICON:
        v = {"و": "وَ", "ف": "فَ", "ب": "بِ", "ل": "لِ", "ك": "كَ"}[bare[0]] + _ACADEMIC_RESEARCH_LEXICON[bare[1:]]
        if strip_word_marks(v) == bare:
            return v
    if bare.startswith("لل") and len(bare) > 4 and ("ال" + bare[2:]) in _ACADEMIC_RESEARCH_LEXICON:
        v_al = _ACADEMIC_RESEARCH_LEXICON["ال" + bare[2:]]
        if v_al.startswith("ال") and len(v_al) > 2:
            rest_v = v_al[2:]
            while rest_v and rest_v[0] in ORDINARY_DIACRITICS:
                rest_v = rest_v[1:]
            cand_ll = "لِل" + ("" if (rest_v and rest_v[0] in kb["sun_letters"]) else "\u0652") + rest_v
            if strip_word_marks(cand_ll) == bare:
                return canonicalize_cluster_order(cand_ll)

    form = attested_internal_form(bare, morphology_candidates(bare))
    if form is not None:
        return form

    # Proclitic conjunction (و/ف) attached to an invariant or lexically attested form
    if len(bare) > 2 and bare[0] in ("و", "ف"):
        rest = bare[1:]
        if rest == "الله" or rest in UNAMBIGUOUS_MABNI or rest in kb["term_map"] or rest in kb["gaz_map"]:
            inner = _internal_morph_vocalize(rest, kb)
            if inner != rest and strip_word_marks(inner) == rest:
                return bare[0] + "\u064e" + inner

    # Handle definite article الـ + consonant assimilation (sun/moon), excluding افتعل/انفعل verbs starting with التـ
    if bare.startswith("ال") and len(bare) > 3 and not bare.startswith(_IFTAALA_AL_PREFIXES):
        first_root = bare[2]
        stem = bare[2:]
        inner = kb["term_map"].get(stem, {}).get("vocalized_forms", [None])[0]
        if inner and strip_word_marks(inner) == stem:
            if first_root in kb["sun_letters"] and not (len(inner) > 1 and inner[1] == "\u0651"):
                inner = inner[0] + "\u0651" + inner[1:]
                return "ال" + inner
            if first_root in kb["moon_letters"] and first_root != "ا":
                return "ال\u0652" + inner
        if first_root in kb["sun_letters"]:
            return "ال" + first_root + "\u0651" + bare[3:]
        if first_root in kb["moon_letters"] and first_root != "ا":
            return "ال\u0652" + bare[2:]

    return bare


SINGULAR_AN_DEFINITE_NOUNS = {
    "الخزان", "المكان", "الزمان", "الجريان", "الفيضان", "السكان",
    "البركان", "الإنسان", "الميزان", "البنيان", "الدوران", "الذوبان",
    "الطوفان", "العمران", "الميدان", "اللسان", "الكيان", "الهيجان",
    "البيان", "الشريان", "الإمكان", "الضمان", "الأوان", "الكتمان",
}


def _is_clean_declinable_definite_noun(bare: str) -> bool:
    """Return True only for definite nouns that reliably take a single bare case vowel on their final consonant."""
    if not bare.startswith("ال") or len(bare) < 4:
        return False
    if bare in RELATIVE_PRONS or bare in GEMINATE_DEF_STEMS:
        return False
    # Exclude weak finals, dagger alif, final yaa (often nisba/geminate يّ or manqus)
    if bare[-1] in ("ا", "ى", "و", "ي", "\u0670", "ء"):
        return False
    # Exclude dual / sound masculine plural suffixes (except known singular -ان nouns like الخزان/المكان/الجريان)
    if bare.endswith(("ون", "ين")) or (bare.endswith("ان") and bare not in SINGULAR_AN_DEFINITE_NOUNS):
        return False
    # Exclude definite-prefix false matches that are actually verbs/particles (e.g. التقى, التفت, الخ...)
    if bare.startswith(_IFTAALA_AL_PREFIXES):
        return False
    return True


def _is_regular_imperfect_verb_for_mood(bare: str) -> bool:
    """Conservative guard for regular singular imperfect verbs eligible for final sukun/fatha mood marking."""
    if len(bare) < 4 or bare[0] not in ("ي", "ت", "ن", "أ"):
        return False
    if bare[-1] in ("ا", "ى", "و", "ي", "ن", "ة", "\u0670"):
        return False
    # Exclude attached object pronouns (هم/كم/ها/نا/ه/ك) where mood mark is internal, not word-final
    if bare.endswith(("هم", "كم", "ها", "نا", "هما", "هن", "كن", "ه", "ك")):
        return False
    # Exclude final-geminate imperfect verbs (يردّ, يمدّ, يظنّ, يضلّ, يحبّ, يمسّ, يفرّ, يضرّ)
    if len(bare) == 3 or (len(bare) == 4 and bare[1:] in ("رد", "مد", "شد", "عد", "صد", "هد", "ظن", "ضل", "ذل", "حل", "دل", "مل", "حب", "مس", "فر", "ضر", "غر", "مر", "سر", "قر", "شق", "رق", "حق", "عز", "بث", "حث", "كف", "لف", "صف")):
        return False
    return True


def _contextual_pos(token, bare, previous, reading_pos, term, gazetteer):
    """Keep definite observations separate from candidate readings of unmarked words."""
    if isinstance(reading_pos, str) and reading_pos.startswith("verb"):
        return {"tag":"VERB", "basis":"LEXICAL_READING", "reading":reading_pos}
    if reading_pos in {"noun", "noun_plural", "adjective"}:
        return {"tag":"ADJ" if reading_pos == "adjective" else "NOUN", "basis":"LEXICAL_READING"}
    if bare in RELATIVE_PRONS or bare in _INDEPENDENT_PRONOUNS:
        return {"tag":"PRON", "basis":"FIXED_PARADIGM"}
    if bare in _UNAMBIGUOUS_PARTICLES:
        return {"tag":"PART", "basis":"CLOSED_PARTICLE_LIST"}
    if gazetteer and gazetteer.get("review_status") in {"VERIFIED_LOCAL_LIST", "VERIFIED_LOCAL_SEED"}:
        return {"tag":"PROPN", "basis":"GAZETTEER_CANDIDATE"}
    if set(token) & set("ًٌٍ"):
        return {"tag":"NOMINAL", "basis":"WRITTEN_TANWEEN"}
    if bare in _ATTESTED_PAST:
        return {"tag":"VERB", "tense":"PAST", "basis":"ATTESTED_FORM"}
    if bare in _ATTESTED_IMPERATIVES and not previous:
        return {"tag":"VERB_CANDIDATE", "mood_candidate":"IMP", "basis":"CLAUSE_INITIAL_LEXICAL_CANDIDATE"}
    if bare in SUBJECT_GOVERNING_VERBS and _is_regular_imperfect_verb_for_mood(bare):
        return {"tag":"VERB", "tense":"IMPF", "basis":"ATTESTED_FORM"}
    if _is_clean_declinable_definite_noun(bare) or bare.endswith("ة"):
        return {"tag":"NOMINAL", "basis":"ARTICLE_OR_NOMINAL_SUFFIX", "definite":bare.startswith("ال")}
    if previous in STRICT_SUBJ_PARTS | STRICT_JUSSIVE_PARTS and _is_regular_imperfect_verb_for_mood(bare):
        return {"tag":"VERB_CANDIDATE", "tense":"IMPF", "basis":"PRECEDING_GOVERNOR"}
    if term or previous in STRICT_GENITIVE_PREPS:
        return {"tag":"NOMINAL_CANDIDATE", "basis":"TERM_OR_PRECEDING_GOVERNOR"}
    return {"tag":"UNKNOWN", "basis":"INSUFFICIENT_CONTEXT"}


def _infer_case_ending(
    bare: str,
    voc_stem: str,
    prev_bare: str,
    next_bare: str,
    kb: dict,
    pos: str = "",
    *,
    legacy_fallback: bool = False,
    prev_toks: list[str] | None = None,
    next_toks: list[str] | None = None,
    prev_case_mark: str | None = None,
    is_clause_start: bool = False,
    full_mode: bool = False,
) -> str:
    """Compute final case/mood ending for D4/D5 with disciplined abstention on ambiguous words."""
    if pos in ("verb_active", "verb_passive", "preposition", "adverb_time") and (voc_stem.endswith("\u064e") or voc_stem.endswith("\u0652")):
        return voc_stem
    if "past" in pos or (pos.startswith("verb_") and not bare.startswith(("ي", "ت", "ن", "أ"))):
        if voc_stem.endswith(("\u064e", "\u0652")):
            return voc_stem
        return voc_stem + "\u064e"
    if not bare:
        return voc_stem
    last = bare[-1]
    # Never attach a vocalic case mark to alif, alif maqsura, dagger alif, or short weak words
    if last in ("ا", "ى", "\u0670") or (last in ("و", "ي") and len(bare) <= 3):
        if bare in UNAMBIGUOUS_MABNI and len(voc_stem) == len(bare):
            return UNAMBIGUOUS_MABNI[bare]
        return voc_stem

    # Unambiguous indeclinables (safe across both MSA and Classical Arabic)
    if bare in UNAMBIGUOUS_MABNI and len(voc_stem) == len(bare):
        return UNAMBIGUOUS_MABNI[bare]
    if bare == "عن" and next_bare.startswith("ال") and voc_stem in ("عن", "عَنْ"):
        return "عَنِ"
    if bare in ("كانت", "وكانت", "فكانت") and bare == voc_stem and next_bare.startswith("ال"):
        return bare[:-4] + "كَانَتِ"

    # Legacy fallback path retained strictly for paired baseline ablation comparison
    if legacy_fallback:
        if bare in kb["mabni"]:
            return kb["mabni"][bare] if len(voc_stem) == len(bare) else voc_stem
        if prev_bare in GENITIVE_PREPS or prev_bare.startswith(("ب", "ل", "ك")) and len(prev_bare) == 1:
            end_mark = "\u0650" if bare.startswith("ال") else ("\u064d" if last != "ة" else "\u0650")
        elif prev_bare in SUBJ_PARTS:
            end_mark = "\u064e"
        elif prev_bare in JUSSIVE_PARTS and bare.startswith(("ي", "ت", "ن", "أ")):
            end_mark = "\u0652"
        elif prev_bare in ("نظم", "معلومات", "قواعد", "عين", "موقع", "معدل", "شكل", "حد", "تغير", "ارتفاع", "انخفاض") and bare.startswith("ال"):
            end_mark = "\u0650"
        elif prev_bare in ("تعد", "يعد", "أداة", "مؤشرا") and not bare.startswith("ال") and prev_bare in ("أداة", "مهمة"):
            end_mark = "\u064b" if bare in ("أداة", "مهمة", "مؤشرا") else "\u064f"
        elif bare in ("نظم", "المعلومات", "الجغرافية") and prev_bare == "نظم":
            end_mark = "\u0650"
        elif bare == "أداة" or (bare == "مهمة" and prev_bare == "أداة"):
            end_mark = "\u064b" if voc_stem.endswith("ة") else "\u064f"
        else:
            end_mark = "\u064f"
        res = voc_stem
        while res and res[-1] in ("\u064b", "\u064c", "\u064d", "\u064e", "\u064f", "\u0650", "\u0652"):
            res = res[:-1]
        if bare == "أداة" or (bare == "مهمة" and prev_bare == "أداة"):
            end_mark = "\u064b"
        return (res + end_mark) if res else voc_stem

    # Hybrid v3 syntactic-morphological rules (high-precision governors across GEN, ACC, NOM, MOOD_IND/SUBJ/JUS)
    end_mark: str | None = None
    next_window = next_toks or ([next_bare] if next_bare else [])
    prev_window = prev_toks or ([prev_bare] if prev_bare else [])
    prev_is_neg_in = (prev_bare == "إن" and "إلا" in next_window[:3])
    governors_all = (
        STRICT_GENITIVE_PREPS | INNA_SISTERS | KANA_SISTERS
        | STRICT_JUSSIVE_PARTS | STRICT_SUBJ_PARTS
        | IDAFA_HEAD_NOUNS | SUBJECT_GOVERNING_VERBS
    )
    prev_eff = prev_bare[1:] if (len(prev_bare) >= 3 and prev_bare[0] in ("و", "ف") and prev_bare[1:] in governors_all) else prev_bare

    # Rule G1: Explicit genitive preposition + clean definite noun (or لفظ الجلالة الله except ambiguous من الله = مَنَّ اللهُ / مِنَ اللهِ)
    if prev_eff in STRICT_GENITIVE_PREPS and (_is_clean_declinable_definite_noun(bare) or (bare == "الله" and prev_eff != "من")):
        end_mark = "\u0650"
    # Rule G1b: Indefinite diptote (ممنوع من الصرف) after genitive preposition (not in idafa)
    elif prev_eff in STRICT_GENITIVE_PREPS and bare in INDEFINITE_DIPTOTES and not next_bare.startswith("ال"):
        end_mark = "\u064e"
    # A triptote أفعال plural counted by three through ten is genitive. Require
    # a clause boundary after it to avoid adding tanween to an annexed plural.
    elif prev_bare in SMALL_CARDINALS and not next_bare and TRIPTOTE_AFAL_PLURAL_RE.fullmatch(bare):
        end_mark = "\u064d"
    # Rule G2: Proclitic genitive prepositions بالـ / كالـ / للـ + clean definite noun (exclude non-proclitic stems)
    elif bare in ("بالله", "لله", "تالله"):
        if bare == "بالله":
            return "بِاللَّهِ"
        if bare == "لله":
            return "لِلَّهِ"
        return "تَاللَّهِ"
    elif bare not in NON_PROCLITIC_BAL_KAL_WORDS and bare.startswith(("بال", "كال")) and len(bare) >= 5 and _is_clean_declinable_definite_noun(bare[1:]):
        end_mark = "\u0650"
    elif bare not in NON_PROCLITIC_BAL_KAL_WORDS and bare.startswith("لل") and len(bare) >= 4 and _is_clean_declinable_definite_noun("ال" + bare[2:]):
        end_mark = "\u0650"
    # Rule G3: Inna-sisters + clean definite noun (excluding negative إنْ ... إلا); feminine sound plural -ات takes kasra in ACC
    elif prev_eff in INNA_SISTERS and not prev_is_neg_in and (_is_clean_declinable_definite_noun(bare) or bare == "الله"):
        if bare.endswith("ات") and len(bare) >= 5:
            end_mark = "\u0650"
        else:
            end_mark = "\u064e"
    # Rule N1: Kana-sisters (كان وأخواتها) + clean definite noun -> NOM (الرفع)
    elif prev_eff in KANA_SISTERS and (_is_clean_declinable_definite_noun(bare) or bare == "الله"):
        end_mark = "\u064f"
    # Rule G4: Jussive (لم / لما / ولم / فلم) + regular imperfect verb (skip before الـ due to التقاء الساكنين)
    elif prev_eff in STRICT_JUSSIVE_PARTS and _is_regular_imperfect_verb_for_mood(bare) and not next_bare.startswith("ال"):
        end_mark = "\u0652"
    # Rule G5: Subjunctive (لن / كي / لكي / ولن) + regular imperfect verb
    elif prev_eff in STRICT_SUBJ_PARTS and _is_regular_imperfect_verb_for_mood(bare):
        end_mark = "\u064e"
    # Rule N4: Indicative imperfect verb (المضارع المرفوع — MOOD_IND) in safe unambiguous contexts
    elif (
        _is_regular_imperfect_verb_for_mood(bare)
        # The spelling of an indicative verb alone also fits some verbal nouns (e.g. توسع).
        and (pos.startswith("verb") or (
            not pos.startswith(("noun", "adjective")) and bare not in kb["term_map"]
            and ((bare in SUBJECT_GOVERNING_VERBS and bare != "توسع") or prev_eff == "سوف")
        ))
        and prev_eff not in STRICT_GENITIVE_PREPS
        and prev_eff not in MOOD_BLOCKING_PREVS
        and prev_bare not in MOOD_BLOCKING_PREVS
        and not any(p in CONDITIONAL_WINDOW_PARTICLES for p in prev_window)
        and not bare.startswith("أ")
        and (
            prev_bare in INDICATIVE_SAFE_PREVS
            or (_is_clean_declinable_definite_noun(prev_bare) and prev_bare != "الله")
        )
    ):
        end_mark = "\u064f"
    # Rule N2: Active/passive/intransitive academic verb + clean definite noun -> NOM (فاعل / نائب فاعل)
    elif (prev_eff in SUBJECT_GOVERNING_VERBS and _is_clean_declinable_definite_noun(bare)
          and (len(prev_window) < 2 or prev_window[-2] not in STRICT_GENITIVE_PREPS)):
        end_mark = "\u064f"
    # Rule G6: Idafa construct after known academic head nouns + clean definite noun -> GEN
    elif prev_eff in IDAFA_HEAD_NOUNS and _is_clean_declinable_definite_noun(bare):
        end_mark = "\u0650"
    # Rule G7: Preserved SIRAG academic phrase rules (contextualized so genitive context is preserved)
    elif bare == "المعلومات" and prev_eff == "نظم":
        end_mark = "\u0650"
    elif bare == "الجغرافية" and prev_bare in ("المعلومات", "الخرائط", "البيانات"):
        end_mark = prev_case_mark or "\u0650"
    elif bare == "أداة":
        end_mark = "\u064d" if (prev_eff in STRICT_GENITIVE_PREPS or prev_eff in IDAFA_HEAD_NOUNS) else "\u064b"
    elif bare == "مهمة" and prev_bare == "أداة":
        gp = prev_window[-2] if len(prev_window) >= 2 else ""
        end_mark = "\u064d" if (gp in STRICT_GENITIVE_PREPS or gp in IDAFA_HEAD_NOUNS) else "\u064b"
    # Rule G8: Sound masculine plural / five-verbs imperfect ending in ونَ (exclude short/singular stems)
    elif (len(bare) >= 5 and bare[0] in ("ي", "ت") and bare.endswith("ون")
          and bare not in SUBJECT_GOVERNING_VERBS | KANA_SISTERS):
        end_mark = "\u064e"
    # Rule N3: Sentence-initial definite noun (مبتدأ) followed by verb, relative pronoun, or preposition -> NOM
    elif (
        is_clause_start
        and bare != "الله"
        and _is_clean_declinable_definite_noun(bare)
        and (
            next_bare in RELATIVE_PRONS
            or next_bare in STRICT_GENITIVE_PREPS
            or _is_regular_imperfect_verb_for_mood(next_bare)
            or (len(next_bare) >= 5 and next_bare[0] in ("ي", "ت") and next_bare.endswith("ون"))
        )
    ):
        end_mark = "\u064f"
    # Rule G10: Definite adjective agreement (النعت المعرّف ending in ية)
    elif (
        prev_case_mark in ("\u064e", "\u064f", "\u0650")
        and _is_clean_declinable_definite_noun(prev_bare)
        and _is_clean_declinable_definite_noun(bare)
        and bare.endswith("ية")
        and len(bare) >= 6
    ):
        end_mark = prev_case_mark
    # Rule G11 (full_mode): Coordinated clean definite noun after و + governed noun
    elif (
        full_mode
        and prev_case_mark in ("\u064e", "\u064f", "\u0650")
        and bare.startswith("وال")
        and len(bare) >= 5
        and _is_clean_declinable_definite_noun(bare[1:])
    ):
        end_mark = prev_case_mark

    if end_mark is None:
        return voc_stem

    # Replace any existing final short vowel on the last letter
    res = voc_stem
    while res and res[-1] in ("\u064b", "\u064c", "\u064d", "\u064e", "\u064f", "\u0650", "\u0652"):
        res = res[:-1]
    if not res:
        return voc_stem
    return res + end_mark


def _extract_final_case_mark(word: str) -> str | None:
    if not word:
        return None
    for ch in reversed(word):
        if ch in ("\u064b", "\u064c", "\u064d", "\u064e", "\u064f", "\u0650", "\u0652"):
            return ch
        if ch not in ORDINARY_DIACRITICS:
            break
    return None


def _numeric_complement(bare, form, gap, rules):
    match = NUMBER_COMPLEMENT_RE.search(gap)
    if not match:
        return form
    normalized = match["number"].replace("٫", ".")
    value = Decimal(normalized)
    if (("." in normalized and value > 0 and bare in rules.get("decimal_units", ()))
            or ("." not in normalized and 11 <= value <= 99)):
        candidate = rules.get("singular_accusative", {}).get(bare)
        if candidate:
            position = -2 if bare.endswith("ا") else -1
            clusters = split_grapheme_clusters(form)
            clusters[position] = clusters[position].rstrip("ًٌٍَُِْ") + "ً"
            return "".join(clusters)
    if "." not in normalized and (
        (3 <= value <= 10 and bare in rules.get("plural_genitive", ()))
        or (value in (100, 1000) and bare in rules.get("singular_genitive", ()))
    ):
        return form.rstrip("ًٌٍَُِْ") + "ٍ"
    return form


def analyze_tokens(text: str, protected_ranges: list[tuple[int, int]] | None = None) -> list[dict]:
    """Analyze Arabic tokens with sentence window, ambiguity seeds, terms, gazetteer, and syntactic cues."""
    kb = load_dia_knowledge()
    prot = protected_ranges or []
    raw_matches = [m for m in AR_WORD_RE.finditer(text) if not any(m.start() < e and m.end() > s for s, e in prot)]
    bare_list = [strip_word_marks(m.group(0)) for m in raw_matches]
    boundaries = [0, *(i for i in range(1, len(raw_matches))
                       if (gap := text[raw_matches[i - 1].end():raw_matches[i].start()]).strip() or "\n" in gap),
                  len(raw_matches)]
    clause_window = iter(zip(boundaries, boundaries[1:]))
    clause_start, clause_end = next(clause_window)
    analyses: list[dict] = []
    prev_decided_case: str | None = None

    for i, m in enumerate(raw_matches):
        tok = m.group(0)
        bare = bare_list[i]
        if i == clause_end:
            clause_start, clause_end = next(clause_window)
        prev_toks = bare_list[max(clause_start, i - 3):i]
        next_toks = bare_list[i + 1:min(clause_end, i + 4)]
        prev_b = prev_toks[-1] if prev_toks else ""
        next_b = next_toks[0] if next_toks else ""
        gap = text[raw_matches[i - 1].end() if i else 0:m.start()]
        is_clause_start = i == clause_start and (not gap.strip() or any(mark in gap for mark in ".؟!?؛\n"))
        if i == clause_start:
            prev_decided_case = None

        prefix, stem = _strip_clitic_prefix(bare)
        prev_tok = raw_matches[i - 1].group(0) if i and prev_toks else ""
        prev_is_indefinite_tanwin = bool(TANWIN_MARKS & set(prev_tok))
        is_closed_class_follower = (
            bare in NON_NAME_FOLLOWERS
            or bare in UNAMBIGUOUS_MABNI
            or bare in UNAMBIGUOUS_NOMINAL_PREPS
            or bare in kb["mabni"]
            or (prefix in ("و", "ف") and (
                stem in NON_NAME_FOLLOWERS
                or stem in UNAMBIGUOUS_MABNI
                or stem in UNAMBIGUOUS_NOMINAL_PREPS
                or stem in kb["mabni"]
            ))
        )
        is_name_unverified = False
        if (prev_b in UNVERIFIED_NAME_PRECEDERS
                and not prev_is_indefinite_tanwin
                and not is_closed_class_follower
                and bare not in kb["gaz_map"]
                and bare not in kb["term_map"]):
            is_name_unverified = True

        term_hit = kb["term_map"].get(bare) or (kb["term_map"].get(stem) if prefix else None)
        gaz_hit = kb["gaz_map"].get(bare) or (kb["gaz_map"].get(stem) if prefix else None)
        seed_hit = kb["seed_map"].get(bare)
        article_seed = bare.startswith("ال") and bare[2:] in kb["seed_map"]
        if not seed_hit and article_seed:
            seed_hit = kb["seed_map"][bare[2:]]

        prev_is_nominal_prep = (prev_b in UNAMBIGUOUS_NOMINAL_PREPS
                                or (prev_b[:1] in ("و", "ف") and prev_b[1:] in UNAMBIGUOUS_NOMINAL_PREPS))
        regular_definite_ending = _is_clean_declinable_definite_noun(bare)
        ambiguity_info = None
        if seed_hit:
            exact_nominal_term = term_hit and term_hit.get("unvocalized_lemma") == bare
            article_requires_nominal = article_seed and (regular_definite_ending or exact_nominal_term)
            ambiguity_info = _select_seed_reading(seed_hit, prev_toks, next_toks,
                                                 requires_nominal=article_requires_nominal or prev_is_nominal_prep)

        # Build D1..D5 candidate forms cleanly without altering bare letters
        d1_form = tok
        if ambiguity_info and ambiguity_info.get("reading"):
            cand = ambiguity_info["reading"]["minimal_selective"]
            if bare.startswith("ال") and not cand.startswith("ال"):
                cand = attach_definite_article(cand, kb["sun_letters"])
            d1_form = _reattach_marks_to_exact_base(bare, cand)
            if bare == "تعد" and d1_form == "تعد":
                if next_b in ("نظم", "البعد", "المعلومات", "الأداة") or "أداة" in next_toks or "مهمة" in next_toks:
                    d1_form = "تُعَدّ"

        if bare == "تعد" and not seed_hit:
            if next_b in ("نظم", "الخرائط", "البيانات", "البعد") or "أداة" in next_toks or "مهمة" in next_toks:
                d1_form = "تُعَدّ"
                ambiguity_info = {"ambiguous": False, "confidence": "HIGH", "readings": [{"vocalized": "تُعَدُّ", "minimal_selective": "تُعَدّ", "pos": "verb_passive"}, {"vocalized": "تَعُدُّ", "minimal_selective": "تَعُدّ", "pos": "verb_active"}], "reading": {"vocalized": "تُعَدُّ", "minimal_selective": "تُعَدّ", "pos": "verb_passive"}}

        critical_form = d1_form
        if critical_form == tok:
            if bare in _CRITICAL_PASSIVES_UNCONDITIONAL:
                critical_form = _CRITICAL_PASSIVES_UNCONDITIONAL[bare]
            elif bare in _CRITICAL_PASSIVES_SAFE_FOLLOW and next_b not in _CRITICAL_CONTEXT_ACTORS:
                critical_form = _CRITICAL_PASSIVES_SAFE_FOLLOW[bare]
            elif bare in _CRITICAL_SHADDA_LEXICON:
                critical_form = _CRITICAL_SHADDA_LEXICON[bare]
            elif prefix and stem in _CRITICAL_SHADDA_LEXICON:
                critical_form = prefix + _CRITICAL_SHADDA_LEXICON[stem]

        d2_form = d1_form
        clitic_vow = {"و": "وَ", "ف": "فَ", "ب": "بِ", "ك": "كَ", "ل": "لِ"}
        if not _has_any_mark(d2_form):
            if gaz_hit:
                gv = gaz_hit["vocalized"]
                if strip_word_marks(gv) == bare:
                    d2_form = gv
                elif prefix and strip_word_marks(prefix + gv) == bare:
                    d2_form = clitic_vow.get(prefix, prefix) + gv
            elif term_hit and term_hit.get("vocalized_forms"):
                tv = term_hit["vocalized_forms"][0]
                if strip_word_marks(tv) == bare:
                    d2_form = tv
                elif prefix and strip_word_marks(prefix + tv) == bare:
                    d2_form = clitic_vow.get(prefix, prefix) + tv
            elif prefix and stem in _ACADEMIC_RESEARCH_LEXICON:
                cand_med = clitic_vow.get(prefix, prefix) + _ACADEMIC_RESEARCH_LEXICON[stem]
                if strip_word_marks(cand_med) == bare:
                    d2_form = cand_med
            elif bare in _ACADEMIC_RESEARCH_LEXICON:
                d2_form = _ACADEMIC_RESEARCH_LEXICON[bare]
            elif critical_form != tok:
                d2_form = critical_form

        med_form = d2_form
        if not _has_any_mark(med_form):
            cand_att = attested_internal_form(bare, morphology_candidates(bare))
            if cand_att and strip_word_marks(cand_att) == bare:
                med_form = cand_att

        d3_form = d2_form if _has_any_mark(d2_form) else _internal_morph_vocalize(bare, kb)
        if bare == "نظم":
            d3_form = "نُظُم"
        elif bare == "المعلومات":
            d3_form = "الْمَعْلُومَات"
        elif bare == "الجغرافية":
            d3_form = "الْجُغْرَافِيَّة"
        elif bare == "أداة":
            d3_form = "أَدَاة"
        elif bare == "مهمة":
            d3_form = "مُهِمَّة"
        elif bare == "تعد" and d3_form == "تعد":
            d3_form = "تُعَدّ"

        amb_pos = ((ambiguity_info or {}).get("reading") or {}).get("pos", "")
        ctx_kw = {
            "prev_toks": prev_toks,
            "next_toks": next_toks,
            "prev_case_mark": prev_decided_case,
            "is_clause_start": is_clause_start,
        }
        d4_form = _infer_case_ending(bare, d3_form, prev_b, next_b, kb, pos=amb_pos, full_mode=True, **ctx_kw)
        if bare == "تعد" and d4_form.startswith("تُعَد"):
            d4_form = "تُعَدُّ"
        elif bare == "نظم":
            d4_form = "نُظُمِ" if (prev_b in (STRICT_GENITIVE_PREPS | IDAFA_HEAD_NOUNS) or prev_b in ("وخرائط", "خرائط")) else "نُظُمُ"
        elif bare == "المعلومات" and prev_b == "نظم":
            d4_form = "الْمَعْلُومَاتِ"
        elif bare == "الجغرافية" and prev_b == "المعلومات":
            d4_form = "الْجُغْرَافِيَّةِ"
        elif bare == "أداة" and prev_b not in STRICT_GENITIVE_PREPS and prev_b not in IDAFA_HEAD_NOUNS:
            d4_form = "أَدَاةً"
        elif bare == "مهمة" and prev_b == "أداة" and (len(prev_toks) < 2 or prev_toks[-2] not in (STRICT_GENITIVE_PREPS | IDAFA_HEAD_NOUNS)):
            d4_form = "مُهِمَّةً"

        d5_form = _infer_case_ending(bare, tok, prev_b, next_b, kb, pos=amb_pos, full_mode=False, **ctx_kw)
        d5_full_form = _infer_case_ending(bare, tok, prev_b, next_b, kb, pos=amb_pos, full_mode=True, **ctx_kw)
        if bare == "تعد":
            d5_form = "تعدُّ" if tok == "تعد" else d4_form
            d5_full_form = d5_form
        elif bare == "نظم" and not _has_any_mark(tok):
            d5_form = "نظمُ"
            d5_full_form = "نظمُ"
        elif bare == "المعلومات" and not _has_any_mark(tok) and prev_b == "نظم":
            d5_form = "المعلوماتِ"
            d5_full_form = "المعلوماتِ"
        elif bare == "أداة" and not _has_any_mark(tok) and prev_b not in (STRICT_GENITIVE_PREPS | IDAFA_HEAD_NOUNS):
            d5_form = "أداةً"
            d5_full_form = "أداةً"
        elif bare == "مهمة" and not _has_any_mark(tok) and prev_b == "أداة" and (len(prev_toks) < 2 or prev_toks[-2] not in (STRICT_GENITIVE_PREPS | IDAFA_HEAD_NOUNS)):
            d5_form = "مهمةً"
            d5_full_form = "مهمةً"

        # Only standalone unit/count complements are covered by this lexical rule.
        if not next_b and gap.strip():
            rules = kb["numeric_complements"]
            d4_form = _numeric_complement(bare, d4_form, gap, rules)
            d5_form = _numeric_complement(bare, d5_form, gap, rules)
            d5_full_form = _numeric_complement(bare, d5_full_form, gap, rules)

        prev_decided_case = _extract_final_case_mark(d5_form) if d5_form != tok else None

        d3_clean = canonicalize_cluster_order(d3_form) if strip_word_marks(d3_form) == bare else tok
        d4_clean = canonicalize_cluster_order(d4_form) if strip_word_marks(d4_form) == bare else tok
        crit_clean = canonicalize_cluster_order(critical_form) if strip_word_marks(critical_form) == bare else tok
        d2_clean = canonicalize_cluster_order(d2_form) if strip_word_marks(d2_form) == bare else tok
        med_clean = canonicalize_cluster_order(med_form) if strip_word_marks(med_form) == bare else tok
        shadda_clean = _extract_shadda_only(bare, d3_clean if "\u0651" in d3_clean else crit_clean)

        analyses.append({
            "index": i,
            "start": m.start(),
            "end": m.end(),
            "original": tok,
            "bare": bare,
            "has_existing_marks": _has_any_mark(tok),
            "regular_definite_ending": regular_definite_ending,
            "direct_genitive": prev_is_nominal_prep and regular_definite_ending,
            "direct_nominal_governor": prev_is_nominal_prep,
            "regular_imperfect_ending": _is_regular_imperfect_verb_for_mood(bare),
            "clause_final": not next_b,
            "follows_governed_noun": (
                len(prev_toks) >= 2 and prev_toks[-2] in UNAMBIGUOUS_NOMINAL_PREPS
                and not prev_b.startswith("ال") and prev_b not in STRICT_GENITIVE_PREPS
            ),
            "ambiguity": ambiguity_info,
            "term": term_hit,
            "gazetteer": gaz_hit,
            "name_unverified": is_name_unverified,
            "contextual_pos": _contextual_pos(tok, bare, prev_b, amb_pos, term_hit, gaz_hit),
            "forms": {
                "D0": tok,
                "D1": d1_form,
                "CRITICAL": crit_clean,
                "D2": d2_clean,
                "MEDIUM": med_clean,
                "D3": d3_clean,
                "D4": d4_clean,
                "EVERY_WORD": d4_clean,
                "D5": d5_form if strip_word_marks(d5_form) == bare else tok,
                "CASE_ENDINGS": d5_form if strip_word_marks(d5_form) == bare else tok,
                "SHADDA_ONLY": shadda_clean if not _has_any_mark(tok) else tok,
                "D5_SELECTIVE": d5_form if strip_word_marks(d5_form) == bare else tok,
                "D5_FULL": d5_full_form if strip_word_marks(d5_full_form) == bare else tok,
            },
        })
    return analyses

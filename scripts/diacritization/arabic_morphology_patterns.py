"""Productive Arabic templates with conservative, lexically licensed application."""
import re
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .unicode_contract import canonicalize_cluster_order, strip_word_marks

_RADICAL = "[ء-غف-ي]"
_SUN_LETTERS = frozenset("تثدذرزسشصضطظلن")
_PREFIX_MARKS = {"أ": "أَ", "و": "وَ", "ف": "فَ", "ب": "بِ", "ك": "كَ", "ل": "لِ", "س": "سَ"}
_SUFFIXES = ("هما", "كما", "هم", "هن", "كم", "كن", "ها", "نا", "ان", "ين", "ون", "ات", "ه", "ك", "ي", "ة", "ت")

# Template shape, realization, and locally reviewed lexical attestation. Weak and
# assimilated roots require their own templates or a source-backed lexical form.
_TEMPLATES = (
    ("تفعيل", "ت1 2ي3", "تَ1ْ2ِي3", "تحليل توزيع تقدير تصميم تصنيف ترشيح تجفيف ترطيب تسوية تحديد تقييم تخطيط تمثيل تطبيق تطوير تشغيل تصحيح تعديل تفعيل تنظيم"),
    ("تفعلة", "ت12ية", "تَ1ْ2ِيَة", "تغذية تنمية تربية تغطية تسوية تقنية تحلية تعرية تجوية تصفية توصية"),
    ("إفعال", "إ12ا3", "إِ1ْ2َا3", "إنتاج إحصاء إصلاح إسقاط إغراق إدماج إثراء إجراء إعداد إثبات إنشاء إظهار إيجاد إمكان إطلاق إشراف إدخال إخراج إرساء"),
    ("مفاعلة", "م1ا23ة", "مُ1َا2َ3َة", "معالجة مقارنة مراقبة معايرة مشاركة معاونة معاينة مطابقة ملاءمة مناقشة ملاحظة مساهمة متابعة معادلة محاكاة"),
    ("انفعال", "ان12ا3", "انْ1ِ2َا3", "انخفاض انحدار انحسار انكماش انكسار انبعاث انحراف انعكاس انقسام انفصال انسحاب انضباط انعزال انتشارات"),
    ("افتعال", "ا1ت2ا3", "ا1ْتِ2َا3", "ارتفاع اختلاف احتراق احتباس احتجاز انتشار امتداد اقتطاع اعتماد اكتشاف اختيار اقتراح اختلال ارتداد افتراض ارتكاز"),
    ("تفعّل", "ت123", "تَ1َ2ُّ3", "تغير تطور تجدد تجمع تركز تصلب تدرج تشبع تنوع تعدد تكرر تحسن تحقق تحول تدهور تصاعد تناقص"),
    ("تفاعل", "ت1ا23", "تَ1َا2ُ3", "تفاوت تداخل تفاعل تباعد تقارب توازن تباين تكامل ترابط تناسب تصادم تسارع تراجع تزايد تعادل تكافؤ"),
    ("استفعال", "است12ا3", "اسْتِ1ْ2َا3", "استخدام استشعار استخراج استصلاح استقطاب استنزاف استدلال استخلاص استنتاج استثمار استبيان استعراض استكمال استقرار استيعاب"),
    ("فعالة", "12ا3ة", "1ِ2َا3َة", "دراسة مساحة قراءة كتابة عمارة زراعة صناعة تجارة ملاحة صيانة حماية رعاية زيادة دلالة قياس"),
    ("فاعل", "1ا23", "1َا2ِ3", "حاجز ناقل حاكم فاصل جاذب باحث عامل ناتج واضح كاشف رابط عارض شاهد سابق لاحق"),
    ("مفعول", "م12و3", "مَ1ْ2ُو3", "مفعول مقبول محسوب مرصود مطلوب مجهول منحوت معلوم مفهوم مدروس منشور مرسوم مقسوم مضبوط ملحوظ"),
    ("مفاعل", "م1ا23", "مَ1َا2ِ3", "مناهل مناجم مصادر منافذ مخارج مداخل مناطق مراكز مواقع موارد مناهج مراحل معالم مسارات مناخ"),
    ("مفاعيل", "م1ا2ي3", "مَ1َا2ِي3", "مفاتيح مقاييس مصابيح معايير مقادير تراكيب تضاريس"),
    ("أفعال", "أ12ا3", "أَ1ْ2َا3", "أحواض أبعاد أقطار أجسام أحجام أشكال أنواع أنماط أسباب آثار أرقام أعماق أمطار أنهار أجزاء أدوار أخطار"),
    ("فعائل", "12ائ3", "1َ2َائِ3", "نتائج دلائل خرائط رسائل وسائط خصائص ظواهر طرائق دقائق مسائل مصادر"),
    ("فواعل", "1وا23", "1َوَا2ِ3", "عوامل حواجز فواصل ضوابط ظواهر شواهد قواعد مواقع روافد سواحل"),
    ("أفعلة", "أ123ة", "أَ1ْ2ِ3َة", "أغلفة أنظمة أجوبة أزمنة أمكنة أودية أشرطة أوعية أمثلة أعمدة"),
    ("يُفعّل", "ي123", "يُ1َ2ِّ3", ""),
    ("يتفعّل", "يت123", "يَتَ1َ2َّ3", ""),
    ("يستفعل", "يست123", "يَسْتَ1ْ2ِ3", ""),
    ("يُستفعَل", "يست123", "يُسْتَ1ْ2َ3", ""),
)


@dataclass(frozen=True)
class MorphologicalCandidate:
    pattern: str
    prefix: str
    stem: str
    suffix: str
    vocalized: str | None
    attested: bool


def _compile(shape):
    return re.compile("".join(f"(?P<r{ch}>{_RADICAL})" if ch in "123" else ch for ch in shape.replace(" ", "")))


PATTERNS = tuple((name, _compile(shape), vocalized, frozenset(lemmas.split()))
                 for name, shape, vocalized, lemmas in _TEMPLATES)


def _segments(word):
    # Keep the unsegmented reading. Remove at most one prefix from each slot.
    prefixes = [("", word)]
    for slot in ("أ", "وف", "بكلس"):
        prefixes += [(prefix + stem[0], stem[1:]) for prefix, stem in prefixes
                     if len(stem) >= 4 and stem[0] in slot]
    for prefix, stem in prefixes:
        articles = [(prefix, stem, False)]
        if len(stem) >= 5 and stem.startswith("ال") and not prefix.endswith(("س", "ل")):
            articles.append((prefix + "ال", stem[2:], True))
        if prefix.endswith("ل") and len(stem) >= 4 and stem.startswith("ل"):
            articles.append((prefix + "ل", stem[1:], True))
        for prefix, stem, article in articles:
            yield prefix, stem, "", article
            for suffix in _SUFFIXES:
                if len(stem) - len(suffix) >= 3 and stem.endswith(suffix):
                    yield prefix, stem[:-len(suffix)], suffix, article


@lru_cache(maxsize=4096)
def morphology_candidates(word):
    candidates = []
    bare = strip_word_marks(word)
    for prefix, stem, suffix, article in _segments(bare):
        for name, shape, vowels, lexicon in PATTERNS:
            matched = shape.fullmatch(stem)
            if not matched:
                continue
            attested = stem in lexicon and not (prefix.endswith("س") or (suffix and article and suffix not in {"ان", "ين", "ون", "ات"}))
            if not attested and suffix:
                continue
            form = None
            if attested and not suffix:
                form = "".join(matched[f"r{ch}"] if ch in "123" else ch for ch in vowels)
                if article:
                    article_size = 2 if prefix.endswith("ال") else 1
                    clitics, article_text = prefix[:-article_size], prefix[-article_size:]
                    # At sentence start, the initial alif of the article can take fatha.
                    # Leave it bare here because this word-local routine lacks that context.
                    if stem[0] in _SUN_LETTERS:
                        form = form[0] + "ّ" + form[1:]
                    else:
                        article_text += "ْ"
                    form = "".join(_PREFIX_MARKS[ch] for ch in clitics) + article_text + form
                else:
                    form = "".join(_PREFIX_MARKS[ch] for ch in prefix) + form
                form = canonicalize_cluster_order(form)
            candidates.append(MorphologicalCandidate(name, prefix, stem, suffix, form, attested))
    return tuple(candidates)


def attested_internal_form(word, candidates):
    forms = {candidate.vocalized for candidate in candidates if candidate.vocalized is not None}
    if len(forms) == 1:
        form = next(iter(forms))
        if strip_word_marks(form) == strip_word_marks(word):
            return form
    return None


def load_qac_abstract_patterns(cache_dir: Path | None = None) -> dict:
    """Load permission-scoped QAC Split-A abstract morphology counts strictly from external cache when available."""
    base = Path(cache_dir) if cache_dir is not None else Path(
        os.environ.get("SIRAG_CACHE_DIR") or (Path.home() / "AppData/Local/SIRAG/cache")
    )
    pattern_file = (base / "quran" / "qac_dev_abstract_patterns.json").resolve()
    repo_root = Path(__file__).resolve().parents[2].resolve()
    if pattern_file.is_relative_to(repo_root) or not pattern_file.is_file():
        return {"loaded": False, "reason": "EXTERNAL_CACHE_ABSENT_OR_IN_REPO", "patterns": []}
    data = json.loads(pattern_file.read_text(encoding="utf-8"))
    if data.get("evidence_scope") != "DEVELOPMENT_ABSTRACT_COUNTS_ONLY":
        return {"loaded": False, "reason": "INVALID_EVIDENCE_SCOPE", "patterns": []}
    return {
        "loaded": True,
        "development_verses": data.get("development_verses"),
        "considered_stems": data.get("considered_stems"),
        "source_sha256": data.get("source_sha256"),
        "tanzil_sha256": data.get("tanzil_sha256"),
        "pattern_count": len(data.get("patterns", [])),
        "patterns": data.get("patterns", []),
    }


@lru_cache(maxsize=4)
def qac_abstract_pattern_summary(cache_dir: str | None = None) -> dict:
    """Return cached read-only summary metadata for external QAC abstract patterns without exposing corpus text."""
    loaded = load_qac_abstract_patterns(Path(cache_dir) if cache_dir else None)
    if not loaded.get("loaded"):
        return {
            "loaded": False,
            "reason": loaded.get("reason", "UNAVAILABLE"),
            "pattern_count": 0,
            "development_verses": 0,
            "considered_stems": 0,
            "pos_counts": {},
        }
    pos_counts: dict[str, int] = {}
    for item in loaded.get("patterns", []):
        pos = str(item.get("pos", "OTHER"))
        pos_counts[pos] = pos_counts.get(pos, 0) + int(item.get("count", 0))
    return {
        "loaded": True,
        "reason": "OK",
        "pattern_count": int(loaded.get("pattern_count", 0)),
        "development_verses": int(loaded.get("development_verses") or 0),
        "considered_stems": int(loaded.get("considered_stems") or 0),
        "source_sha256": loaded.get("source_sha256"),
        "tanzil_sha256": loaded.get("tanzil_sha256"),
        "pos_counts": pos_counts,
    }

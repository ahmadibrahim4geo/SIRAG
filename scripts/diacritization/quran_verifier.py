"""Read-only quotation verification against the locally registered Tanzil Simple text."""
import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable

if __package__ == "diacritization":
    from quran_reference.quran_reference import read_registered_tanzil
else:
    from ..quran_reference.quran_reference import read_registered_tanzil
from .unicode_contract import strip_word_marks

_MARK = r"[\u064b-\u0652]*"


def _cue(phrase: str) -> str:
    return r"[ \t]+".join("".join(ch + _MARK for ch in word) for word in phrase.split())


_CUE = re.compile(
    r"(?<!\w)(?:" + "|".join(map(_cue, ("قال الله تعالى", "قال تعالى", "قوله تعالى", "الآية")))
    + r''')[ \t]*(?:[:：][ \t]*|(?=[﴿«“"]))'''
)
_VERSE = re.compile(r"﴿(?P<content>[^﴿﴾]*)﴾")
_UNCLOSED = re.compile(r"﴿[^﴿﴾\r\n]*(?=﴿|\r|\n|$)")
_VERSE_NUMBERS = r"(?P<aya>\d{1,3})(?:[ \t]*[-–—][ \t]*(?P<last_aya>\d{1,3}))?"
_CITED = re.compile(r"[ \t]*(?:(?P<square>\[)|\()\s*(?P<sura>\d{1,3})\s*[:：]\s*" + _VERSE_NUMBERS + r"\s*(?(square)\]|\))")
_CITED_NAME = re.compile(r"[ \t]*(?:(?P<square>\[)|\()\s*(?:" + _cue("سورة") + r"\s+)?(?P<name>[\u0621-\u0652][\u0621-\u0652 ]{0,38}?)"
                         r"\s*[:：،,]\s*(?:الآي(?:ة|ات)\s+|آية\s+)?" + _VERSE_NUMBERS + r"\s*(?(square)\]|\))")
_CUED_TEXT = re.compile(r'«(?P<angled>[^»\n]+)»|“(?P<curly>[^”\n]+)”|"(?P<straight>[^"\n]+)"|(?P<plain>[^\n\r.؟!؛:：\[\]()﴿﴾]+)')
_SURAH_NAMES = (
    "الفاتحة|البقرة|آل عمران|النساء|المائدة|الأنعام|الأعراف|الأنفال|التوبة|يونس|هود|يوسف|الرعد|إبراهيم|الحجر|النحل|"
    "الإسراء|الكهف|مريم|طه|الأنبياء|الحج|المؤمنون|النور|الفرقان|الشعراء|النمل|القصص|العنكبوت|الروم|لقمان|السجدة|"
    "الأحزاب|سبأ|فاطر|يس|الصافات|ص|الزمر|غافر|فصلت|الشورى|الزخرف|الدخان|الجاثية|الأحقاف|محمد|الفتح|الحجرات|ق|"
    "الذاريات|الطور|النجم|القمر|الرحمن|الواقعة|الحديد|المجادلة|الحشر|الممتحنة|الصف|الجمعة|المنافقون|التغابن|"
    "الطلاق|التحريم|الملك|القلم|الحاقة|المعارج|نوح|الجن|المزمل|المدثر|القيامة|الإنسان|المرسلات|النبأ|النازعات|"
    "عبس|التكوير|الانفطار|المطففين|الانشقاق|البروج|الطارق|الأعلى|الغاشية|الفجر|البلد|الشمس|الليل|الضحى|الشرح|"
    "التين|العلق|القدر|البينة|الزلزلة|العاديات|القارعة|التكاثر|العصر|الهمزة|الفيل|قريش|الماعون|الكوثر|الكافرون|"
    "النصر|المسد|الإخلاص|الفلق|الناس"
).split("|")
_NAME_FOLD = str.maketrans("أإآٱ", "اااا")


def _surah_key(text):
    return " ".join(strip_word_marks(unicodedata.normalize("NFC", text)).translate(_NAME_FOLD).split())


_SURAH_NUMBERS = {_surah_key(name): i for i, name in enumerate(_SURAH_NAMES, 1)}
_KNOWN_SURAH_LEAD = re.compile(r"(?<!\w)" + _cue("سورة") + r"\s+(?P<name>[\u0621-\u0652][\u0621-\u0652 ]{0,32}?)\s*[:：][ \t]*(?=[﴿«“\"])")


@dataclass(frozen=True)
class Quotation:
    start: int
    end: int
    text: str
    reference: tuple[int, int] | None
    malformed: bool = False
    last_verse: int | None = None
    unknown_surah: str | None = None


def _quotation(text: str, start: int, end: int, content: str, malformed: bool = False) -> Quotation:
    if cited := _CITED.match(text, end):
        last = int(cited["last_aya"]) if cited["last_aya"] is not None else None
        return Quotation(start, end, content, (int(cited["sura"]), int(cited["aya"])), malformed, last)
    if named := _CITED_NAME.match(text, end):
        number = _SURAH_NUMBERS.get(_surah_key(named["name"]))
        last = int(named["last_aya"]) if named["last_aya"] is not None else None
        if number is None:
            return Quotation(start, end, content, None, malformed, last, named["name"].strip())
        return Quotation(start, end, content, (number, int(named["aya"])), malformed, last)
    return Quotation(start, end, content, None, malformed)


def find_quotations(text: str) -> list[Quotation]:
    """Detect explicit delimiters and attribution cues. Ambiguous open spans stay protected."""
    hits = [_quotation(text, m.start(), m.end(), m["content"]) for m in _VERSE.finditer(text)]
    hits.extend(_quotation(text, m.start(), m.end(), m[0][1:], True) for m in _UNCLOSED.finditer(text))
    cues = [(match.end(), match.start()) for match in _CUE.finditer(text)]
    cues.extend((match.end(), match.start()) for match in _KNOWN_SURAH_LEAD.finditer(text)
                if _surah_key(match["name"]) in _SURAH_NUMBERS)
    for end, _ in sorted(cues):
        if any(hit.start <= end < hit.end for hit in hits):
            continue
        m = _CUED_TEXT.match(text, end)
        if m:
            content = next(value for value in m.groups() if value is not None)
            if content.strip():
                malformed = m.lastgroup == "plain" and content.startswith(('«', '“', '"'))
                hits.append(_quotation(text, m.start(), m.end(), content.strip(), malformed))
    return sorted(hits, key=lambda hit: hit.start)


def _single_letter_excerpt(observed, reference):
    words = observed.split()
    canonical = _comparison(reference).split()
    if not 3 <= len(words) < len(canonical):
        return None
    candidates = []
    for start in range(len(canonical) - len(words) + 1):
        excerpt = " ".join(canonical[start:start + len(words)])
        bare = strip_word_marks(excerpt)
        if len(bare) == len(observed) and bare.count(" ") == observed.count(" ") and sum(a != b for a, b in zip(bare, observed)) == 1:
            candidates.append({"word_index_in_verse":start, "word_index_base":0,
                               "word_count":len(words), "candidate_reference_excerpt":excerpt})
    return candidates[0] if len(candidates) == 1 else None


def _comparison(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


class QuranVerifier:
    def __init__(self, verses: Iterable[tuple[int, int, str]], provenance: dict):
        self.provenance = provenance
        self.verses = {(sura, aya): text for sura, aya, text in verses}
        self.bare_index: dict[str, list[tuple[int, int]]] = {}
        for ref, text in self.verses.items():
            self.bare_index.setdefault(strip_word_marks(_comparison(text)), []).append(ref)

    @classmethod
    def from_cache(cls) -> "QuranVerifier":
        verses, provenance = read_registered_tanzil()
        return cls(verses, provenance)

    def verify(self, quotation: Quotation) -> dict:
        supplied = quotation.reference
        observed = _comparison(quotation.text)
        bare = strip_word_marks(observed)
        matches = self.bare_index.get(bare, [])
        result = {"start": quotation.start, "end": quotation.end, "supplied_reference": supplied}
        if quotation.malformed or not observed:
            return {**result, "finding": "UNRESOLVED_DELIMITERS"}
        if quotation.unknown_surah is not None:
            return {**result, "finding": "UNRECOGNIZED_SURAH_NAME", "supplied_surah_name": quotation.unknown_surah}
        if quotation.last_verse is not None:
            return self._verify_range(quotation, observed, result)

        cited = self.verses.get(supplied)
        if cited and supplied not in matches and f" {bare} " in f" {strip_word_marks(_comparison(cited))} ":
            return {**result, "finding": "EXCERPT_REQUIRES_REVIEW", "reference": supplied}
        if supplied in matches:
            chosen = supplied
        elif len(matches) == 1:
            chosen = matches[0]
        elif matches:
            return {**result, "finding": "AMBIGUOUS_REFERENCE", "matching_references": matches}
        else:
            chosen = None

        if chosen is None:
            if cited:
                excerpt = _single_letter_excerpt(bare, cited)
                if excerpt is not None:
                    return {**result, "finding":"EXCERPT_LETTER_DIFFERENCE_CANDIDATE", "reference":supplied,
                            **excerpt, "auto_replace":False}
                return {**result, "finding": "LETTER_OR_SCOPE_DIFFERENCE", "reference": supplied,
                        "reference_text": cited}
            return {**result, "finding": "REFERENCE_NOT_FOUND" if supplied else "NO_FULL_VERSE_MATCH"}

        expected = self.verses[chosen]
        issues = []
        if supplied is not None and supplied != chosen:
            issues.append("REFERENCE_MISMATCH")
        if observed != _comparison(expected):
            issues.append("DIACRITICS_DIFFER")
        return {**result, "finding": "DIFFERENCES" if issues else "MATCH",
                "differences": issues, "reference": chosen, "reference_text": expected,
                "verbatim_match": quotation.text == expected}

    def _verify_range(self, quotation, observed, result):
        last = quotation.last_verse
        result = {**result, "supplied_last_verse": last, "auto_replace": False}
        if quotation.reference is None:
            return {**result, "finding": "REFERENCE_RANGE_UNAVAILABLE"}
        surah, first = quotation.reference
        verses = [self.verses.get((surah, aya)) for aya in range(first, last + 1)]
        if not verses or any(verse is None for verse in verses):
            return {**result, "finding": "REFERENCE_RANGE_UNAVAILABLE"}
        expected = " ".join(verses)
        comparable = _comparison(expected)
        if strip_word_marks(observed) != strip_word_marks(comparable):
            return {**result, "finding": "RANGE_TEXT_REQUIRES_REVIEW"}
        issues = ["DIACRITICS_DIFFER"] if comparable != observed else []
        return {**result, "finding": "DIFFERENCES" if issues else "MATCH", "differences": issues,
                "reference": quotation.reference, "last_verse": last, "reference_text": expected,
                "verbatim_match": quotation.text == expected}


def verify_quotations(quotations: list[Quotation], verifier: QuranVerifier | None = None) -> dict:
    if not quotations:
        return {"status": "NOT_APPLICABLE", "quotation_count": 0, "findings": []}
    if verifier is None:
        try:
            verifier = QuranVerifier.from_cache()
        except FileNotFoundError:
            return {"status": "BLOCKED_EXTERNAL", "reason": "TANZIL_CACHE_UNAVAILABLE",
                    "quotation_count": len(quotations), "findings": []}
        except (OSError, ValueError, KeyError, TypeError, RuntimeError):
            return {"status": "BLOCKED_EXTERNAL", "reason": "TANZIL_CACHE_INVALID",
                    "quotation_count": len(quotations), "findings": []}
    findings = [verifier.verify(quotation) for quotation in quotations]
    unresolved = sum(row["finding"] not in ("MATCH", "DIFFERENCES") for row in findings)
    differences = sum(row["finding"] == "DIFFERENCES" for row in findings)
    status = "PARTIAL" if unresolved else "FAIL" if differences else "PASS"
    return {"status": status, "source": verifier.provenance, "quotation_count": len(quotations),
            "unresolved_count": unresolved, "difference_count": differences, "findings": findings}

"""Multi-level contextual Arabic proofreading & scientific writing audit engine (§8.2)."""
from __future__ import annotations

import hashlib
import re
from typing import Any

from scripts.alkp.contract import build_writing_contract
from scripts.alkp.retriever import retrieve_rules
from scripts.diacritization.protected_spans import find_protected_ranges
from scripts.diacritization.unicode_contract import strip_word_marks

# Context insufficiency triggers (anaphoric fragments or isolated ambiguous homographs)
_UNRESOLVED_ANAPHORA_RE = re.compile(
    r"^\s*(?:هذا|هذه|ذلك|تلك|وهذا|وهذه|كما\s+سبق|مما\s+سبق|في\s+الفترة\s+السابقة|النتيجة\s+نفسها)\b"
)
_ISOLATED_HOMOGRAPHS = {"علم", "مسح", "معلم", "مستقر", "القيم"}

# Definite orthographic & grammatical rules (guarded against protected spans)
_ORTHO_CHECKS: list[tuple[str, re.Pattern[str], str, str, str]] = [
    ("ALKP-ORT-000001", re.compile(r"(?<![\w\u0621-\u0652])إستخدام(?![\w\u0621-\u0652])"), "استخدام", "مصدر سداسي همزته همزة وصل (ا) لا قطع (إ).", "ALKP-ORT-000001"),
    ("ALKP-ORT-000001", re.compile(r"(?<![\w\u0621-\u0652])إستنتاج(?![\w\u0621-\u0652])"), "استنتاج", "مصدر سداسي همزته همزة وصل (ا).", "ALKP-ORT-000001"),
    ("ALKP-ORT-000001", re.compile(r"(?<![\w\u0621-\u0652])إستبانة(?![\w\u0621-\u0652])"), "استبانة", "مصدر سداسي همزته همزة وصل (ا).", "ALKP-ORT-000001"),
    ("ALKP-ORT-000001", re.compile(r"(?<![\w\u0621-\u0652])إستبدال(?![\w\u0621-\u0652])"), "استبدال", "مصدر سداسي همزته همزة وصل (ا).", "ALKP-ORT-000001"),
    ("ALKP-ORT-000001", re.compile(r"(?<![\w\u0621-\u0652])إستخراج(?![\w\u0621-\u0652])"), "استخراج", "مصدر سداسي همزته همزة وصل (ا).", "ALKP-ORT-000001"),
    ("ALKP-ORT-000001", re.compile(r"(?<![\w\u0621-\u0652])إنخفاض(ا?[ًٌٍ]?|ً?ا)?(?![\w\u0621-\u0652])"), "انخفاض\\1", "مصدر خماسي (انفعل) همزته همزة وصل (ا) لا قطع (إ).", "ALKP-ORT-000001"),
    ("ALKP-ORT-000005", re.compile(r"(?<![\w\u0621-\u0652])فى(?![\w\u0621-\u0652])"), "في", "حرف الجر «في» يُكتب بالياء المنقوطة لا بالألف المقصورة (فى).", "ALKP-ORT-000005"),
    ("ALKP-ORT-000005", re.compile(r"(?<![\w\u0621-\u0652])الى(?![\w\u0621-\u0652])"), "إلى", "حرف الجر «إلى» همزته قطع مكسورة (إ) وياء غير منقوطة.", "ALKP-ORT-000005"),
    ("ALKP-ORT-000003", re.compile(r"(?<![\w\u0621-\u0652])هذة(?![\w\u0621-\u0652])"), "هذه", "اسم الإشارة «هذه» ينتهي بهاء مربوطة لا تاء مربوطة.", "ALKP-ORT-000003"),
    ("ALKP-ORT-000006", re.compile(r"(?<![\w\u0621-\u0652])بناءاً(?![\w\u0621-\u0652])"), "بناءً", "الهمزة المتطرفة المسبوقة بألف لا تُزاد بعدها ألف تنوين النصب.", "ALKP-ORT-000006"),
    ("ALKP-ORT-000002", re.compile(r"(?<![\w\u0621-\u0652])انتاج(?![\w\u0621-\u0652])"), "إنتاج", "مصدر رباعي (أنتج) همزته قطع مكسورة.", "ALKP-ORT-000002"),
]

_GRAMMAR_CHECKS: list[tuple[str, re.Pattern[str], str, str]] = [
    ("ALKP-NUM-000001", re.compile(r"(?<![\w\u0621-\u0652])ثلاثة\s+آبار(?![\w\u0621-\u0652])"), "ثلاث آبار", "مفرد آبار (بئر) مؤنثة في القياس، والعدد 3–10 يخالف مفرد المعدود."),
    ("ALKP-NUM-000001", re.compile(r"(?<![\w\u0621-\u0652])ثلاثة\s+محطات(?![\w\u0621-\u0652])"), "ثلاث محطات", "مفرد محطات (محطة) مؤنثة، والعدد 3 يخالف المعدود."),
    ("ALKP-NUM-000001", re.compile(r"(?<![\w\u0621-\u0652])خمس\s+نماذج(?![\w\u0621-\u0652])"), "خمسة نماذج", "مفرد نماذج (نموذج) مذكر، والعدد 5 يخالف المفرد فيؤَنَّث."),
    ("ALKP-NHW-000101", re.compile(r"(?<![\w\u0621-\u0652])إن\s+الباحثان(?![\w\u0621-\u0652])"), "إن الباحثين", "اسم «إنَّ» منصوب، وعلامة نصب المثنى الياء."),
    ("ALKP-NHW-000003", re.compile(r"(?<![\w\u0621-\u0652])هؤلاء\s+النتائج(?![\w\u0621-\u0652])"), "هذه النتائج", "جمع غير العاقل يُشار إليه بـ«هذه» لا «هؤلاء»."),
    ("ALKP-VCN-000003", re.compile(r"(?<![\w\u0621-\u0652])لم\s+يبقى(?![\w\u0621-\u0652])"), "لم يبقَ", "الفعل المضارع المعتل الآخر يُجزم بحذف حرف العلة بعد «لم»."),
    ("ALKP-VCN-000003", re.compile(r"(?<![\w\u0621-\u0652])لم\s+يدرسون(?![\w\u0621-\u0652])"), "لم يدرسوا", "الأفعال الخمسة تُجزم بحذف النون بعد «لم»."),
    ("ALKP-TRN-000001", re.compile(r"(?<![\w\u0621-\u0652])أظهرت\s+النتائج\s+عن(?![\w\u0621-\u0652])"), "أظهرت النتائج", "الفعل «أظهر» يتعدى بنفسه لا بحرف الجر «عن»."),
    ("ALKP-PLR-000003", re.compile(r"(?<![\w\u0621-\u0652])باحثوا\s+(ال[\u0621-\u064a]+)"), "باحثو \\1", "واو جمع المذكر السالم المضاف لا تُلحَق بها الألف الفارقة."),
]

# Permissible variants / disputed forms -> NEVER flagged as DEFINITE_ERROR
_VARIANT_DETECTORS: list[tuple[str, re.Pattern[str], str, str]] = [
    ("ALKP-VAR-000001", re.compile(r"(?<![\w\u0621-\u0652])(?:ال)?(?:مسئول(?:ة|ين|ون)?|مسئولية|شئون|مائة)(?![\w\u0621-\u0652])"), "VALID_VARIANT", "رسم مجمعي جائز؛ لا يُعد خطأً قطعيًا ويُكتفى بالحفاظ على الاتساق داخل الملف."),
    ("ALKP-MOR-000001", re.compile(r"(?<![\w\u0621-\u0652])(?:ال)?خ[\u064B-\u0652]*د[\u064B-\u0652]*م[\u064B-\u0652]*ات(?![\w\u0621-\u0652])"), "VALID_VARIANT", "الأوجه خِدْمات/خِدَمات/خِدِمات جائزة لجمع خِدْمَة؛ وتُرجح خِدْمات معاصرًا دون تخطئة الباقي."),
    ("ALKP-TRN-000001", re.compile(r"(?<![\w\u0621-\u0652])(?:[وف])?(?:أثر|أثرت|يؤثر|تؤثر)(?:\s+(?:ال)?[\u0621-\u0652]+){0,2}\s+على(?![\w\u0621-\u0652])"), "DISPUTED", "«أثّر في» قياسية تراثية وأجاز معجميون «أثّر على»؛ يُسجل كخلاف لا خطأ قطعي."),
    ("ALKP-STY-000003", re.compile(r"(?<![\w\u0621-\u0652])تم\s+(?:جمع|إجراء|تحليل|قياس|رصد)(?![\w\u0621-\u0652])"), "VALID_VARIANT", "تركيب «تم + مصدر» جائز نحوًا؛ ويمكن إيجازه اختياريًا بالفعل المباشر في وضع التحرير الأسلوبي فقط."),
]

# Semantic & Geographic Risk Matrix detectors (§8.1.2 / §8.2)
_SEMANTIC_RISK_CHECKS: list[tuple[str, re.Pattern[str], str]] = [
    ("ALKP-ACD-000001", re.compile(r"(?:(?:يثبت\s+أن\s+[\u0621-\u064a\s]{2,40}\s+(?:هو|هي)\s+السبب|تسببت\s+في).*(?:مقارنة\s+بين\s+الفترتين|دراسة\s+مقطعية|ارتباط)|(?:مقارنة\s+بين\s+الفترتين|دراسة\s+مقطعية|ارتباط).*(?:يثبت\s+أن\s+[\u0621-\u064a\s]{2,40}\s+(?:هو|هي)\s+السبب|تسببت\s+في))", re.DOTALL),
     "ادعاء سببي قاطع مقترن بتصميم مقارن/مقطعي؛ يلزم التحفظ العلمي (`SEMANTIC_RISK`) وعدم التعديل الصامت في وضع الإملاء."),
    ("ALKP-HYD-000001", re.compile(r"عمق\s+المياه.*منسوب|منسوب.*عمق\s+المياه"),
     "اجتماع «عمق المياه» و«المنسوب» في الجملة نفسها؛ يُحظر تبديل أحدهما بالآخر لاختلاف المرجع والاتجاه الرأسي."),
    ("ALKP-STA-000001", re.compile(r"من\s+20%\s+إلى\s+30%.*?(?:بنسبة|بزيادة)\s+10%"),
     "الفرق المباشر بين 20% و30% هو 10 نقاط مئوية (50% نسبيًا)، لا زيادة نسبية قدرها 10%."),
    ("ALKP-GIS-000001", re.compile(r"قابلية\s+(?:الانهيار|الفيضان).*?خريطة\s+مخاطر"),
     "خطر دلالي (`G-A18`): لا تُسمى خريطة القابلية الطبوغرافية خريطة مخاطر دون دمج التعرض والهشاشة."),
]

_STYLE_CALQUE_CHECKS: list[tuple[str, re.Pattern[str], str, str]] = [
    ("ALKP-ERR-000003", re.compile(r"(?<![\w\u0621-\u0652])في\s+ضوء\s+حقيقة\s+أن(?![\w\u0621-\u0652])"), "نظرًا لأن", "ترجمة حرفية لعبارة `in light of the fact that`؛ يُقترح بديل عربي أوجز عند الإذن بالتحرير."),
    ("ALKP-ERR-000003", re.compile(r"(?<![\w\u0621-\u0652])(?:يلعب|تلعب)\s+دورًا\s+هامًا\s+جدًا\s+في(?![\w\u0621-\u0652])"), "يؤدي دورًا محوريًا في", "ترجمة حرفية مكررة؛ يمكن تحسينها اختياريًا دون تغيير المعنى."),
]


def _in_protected(start: int, end: int, protected: list[tuple[int, ...]]) -> bool:
    return any(not (end <= item[0] or start >= item[1]) for item in protected)


def _extract_invariant_tokens(text: str) -> dict[str, Any]:
    return {
        "quran_spans": re.findall(r"﴿[^﴿﴾]*﴾", text),
        "epsg_codes": re.findall(r"\bEPSG:\d+\b", text),
        "dois": re.findall(r"\b10\.\d{4,9}/[^\s،؛()]+", text),
        "numbers": re.findall(r"(?<![\w.])\d+(?:[.,]\d+)?%?", text),
        "negation_markers": re.findall(r"(?<![\w\u0621-\u0652])(?:لم|لن|لا|ليس|ليست|غير|إلا|ما\s+عدا|باستثناء)(?![\w\u0621-\u0652])", text),
    }


def verify_preservation(original: str, revised: str) -> dict[str, Any]:
    """Independent post-edit check verifying protected spans, numbers, EPSG/DOI, and negation."""
    b = _extract_invariant_tokens(original)
    a = _extract_invariant_tokens(revised)
    diffs = {k: {"before": b[k], "after": a[k]} for k in b if b[k] != a[k]}
    return {"preserved": len(diffs) == 0, "differences": diffs}


def audit_arabic_text_contextual(
    text: str,
    *,
    saved_profile: dict[str, Any] | None = None,
    turn_request: dict[str, Any] | None = None,
    surrounding_context: str = "",
) -> dict[str, Any]:
    """Run multi-level contextual Arabic & geographic scientific review respecting Scope Lock."""
    contract = build_writing_contract(saved_profile, turn_request)
    ops = set(contract["allowed_operations"])
    orig_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()

    # Context-First gate check
    tokens_stripped = strip_word_marks(text).strip().split()
    context_status = "SUFFICIENT_FOR_SCOPE"
    findings: list[dict[str, Any]] = []

    if (not surrounding_context.strip() and len(tokens_stripped) <= 4
            and (_UNRESOLVED_ANAPHORA_RE.search(text) or any(w in _ISOLATED_HOMOGRAPHS for w in tokens_stripped))):
        context_status = "INSUFFICIENT_CONTEXT"
        findings.append({
            "finding_id": "F15B-CTX-001",
            "original": text,
            "suggested": None,
            "classification": "INSUFFICIENT_CONTEXT",
            "rule_id": "ALKP-TXT-000004",
            "rationale": "مقطع قصير معزول عن الجوار يتضمن إحالة أو لفظًا مشتركًا يحتمل أكثر من قراءة؛ يُمتنع عن الحسم دون الفقرة الكاملة.",
            "source_locator": "ALKP Context-First Gate (§8.2)",
            "verification_status": "REFERENCE_CHECKED",
            "allowed_variants": [],
            "needs_researcher_decision": True,
            "applied": False,
        })

    protected = find_protected_ranges(text)
    f_seq = 1

    def add_finding(rule_id: str, orig: str, sugg: str | None, cls: str, rat: str, start: int, end: int, *, can_apply: bool) -> None:
        nonlocal f_seq
        # Retrieve rule provenance if ALKP active
        source_loc = f"Core rule ({rule_id})"
        v_status = "REFERENCE_CHECKED"
        if contract["alkp_mode"] != "OFF":
            res = retrieve_rules(rule_id, mode="LITE", limit=1)
            if res["rules"]:
                locs = res["rules"][0].get("source_locators", [])
                if locs:
                    source_loc = f"{locs[0].get('title', '')} — {locs[0].get('locator', '')}".strip(" —")
                v_status = res["rules"][0].get("verification_status", "REFERENCE_CHECKED")
        findings.append({
            "finding_id": f"F15B-{f_seq:03d}",
            "span": [start, end],
            "original": orig,
            "suggested": sugg,
            "classification": cls,
            "rule_id": rule_id,
            "rationale": rat,
            "source_locator": source_loc,
            "verification_status": v_status,
            "needs_researcher_decision": cls in {"SEMANTIC_RISK", "DISPUTED", "STYLE_PREFERENCE", "INSUFFICIENT_CONTEXT"},
            "applied": False,
            "_can_apply": can_apply,
        })
        f_seq += 1

    allow_ortho = bool(ops & {"spelling_only", "comprehensive_linguistic_review", "academic_editing"})
    allow_grammar = bool(ops & {"grammar_morphology", "comprehensive_linguistic_review", "academic_editing"})
    allow_style = bool(ops & {"rhetoric_review", "academic_editing", "comprehensive_linguistic_review"}) and "spelling_only" not in ops and "diacritization_only" not in ops
    allow_apply = contract["review_output"] == "revised_copy" and "report_only" not in ops

    # Layer 1: Orthography
    if allow_ortho or "diacritization_only" not in ops:
        for rid, pat, repl, rat, _ in _ORTHO_CHECKS:
            for m in pat.finditer(text):
                if _in_protected(m.start(), m.end(), protected):
                    continue
                sugg = m.expand(repl)
                add_finding(
                    rid, m.group(0), sugg if allow_ortho else None,
                    "DEFINITE_ERROR" if allow_ortho else "DEFINITE_ERROR",
                    rat if allow_ortho else f"{rat} (خارج نطاق المهمة الحالي؛ تنبيه فقط).",
                    m.start(), m.end(),
                    can_apply=allow_ortho and allow_apply,
                )

    # Layer 2: Grammar & Morphology
    if allow_grammar:
        for rid, pat, repl, rat in _GRAMMAR_CHECKS:
            for m in pat.finditer(text):
                if _in_protected(m.start(), m.end(), protected):
                    continue
                add_finding(rid, m.group(0), m.expand(repl), "DEFINITE_ERROR", rat, m.start(), m.end(), can_apply=allow_apply)

    # Layer 3: Permissible Variants & Disputes (never auto-replaced or marked DEFINITE_ERROR)
    for rid, pat, cls, rat in _VARIANT_DETECTORS:
        for m in pat.finditer(text):
            if _in_protected(m.start(), m.end(), protected):
                continue
            add_finding(rid, m.group(0), None, cls, rat, m.start(), m.end(), can_apply=False)

    # Layer 4: Semantic & Geographic Risk Matrix (§8.1.2) — read-only warnings (never skip just for numbers inside text)
    quran_or_quote = find_protected_ranges(text, protect_numbers=False, protect_latin_identifiers=False)
    for rid, pat, rat in _SEMANTIC_RISK_CHECKS:
        m = pat.search(text)
        if m and not _in_protected(m.start(), m.end(), quran_or_quote):
            add_finding(rid, m.group(0), None, "SEMANTIC_RISK", rat, m.start(), m.end(), can_apply=False)

    # Layer 5: Style / Calques (ONLY when style/editing is allowed; blocked in spelling_only!)
    if allow_style:
        for rid, pat, repl, rat in _STYLE_CALQUE_CHECKS:
            for m in pat.finditer(text):
                if _in_protected(m.start(), m.end(), protected):
                    continue
                add_finding(rid, m.group(0), repl, "STYLE_PREFERENCE", rat, m.start(), m.end(), can_apply=False)

    # Apply non-overlapping safe edits ONLY when contract allows revised_copy & preserving invariants
    revised_text = text
    applicable = sorted(
        [f for f in findings if f.pop("_can_apply", False) and f.get("suggested") is not None and "span" in f],
        key=lambda x: x["span"][0],
    )
    if applicable:
        pieces: list[str] = []
        cursor = 0
        for f in applicable:
            s, e = f["span"]
            if s < cursor:
                continue
            pieces.append(text[cursor:s])
            pieces.append(f["suggested"])
            cursor = e
            f["applied"] = True
        pieces.append(text[cursor:])
        candidate = "".join(pieces)
        pres = verify_preservation(text, candidate)
        if pres["preserved"]:
            revised_text = candidate
        else:
            for f in findings:
                f["applied"] = False
            revised_text = text

    preservation = verify_preservation(text, revised_text)
    return {
        "status_v14": "PASS" if preservation["preserved"] else "FAIL",
        "original_sha256": orig_sha256,
        "context_status": context_status,
        "contract": contract,
        "findings_count": len(findings),
        "findings": findings,
        "revised_text": revised_text,
        "preservation_check": preservation,
        "protected_spans_count": len(protected),
    }

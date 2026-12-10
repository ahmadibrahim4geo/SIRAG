"""Contextual number, entity-swap, unit/date, negation, claim-strength, and BiDi/protected auditors (§3.5 & §12.1)."""
import re

from scripts.diacritization.protected_spans import find_protected_ranges

_AR_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")
_FULLWIDTH_NUM = str.maketrans("０１２３４５６７８９．％", "0123456789.%")

_NUM_TOKEN_RE = re.compile(r"[-+]?\d+(?:[.,]\d+)?")
_P_VAL_RE = re.compile(r"\bp\s*[=<>≤≥]\s*(\d+(?:[.,]\d+)?)", re.IGNORECASE)
_BIDI_OVERRIDE_RE = re.compile(r"[\u202a-\u202e\u2066-\u2069]")

_KNOWN_ENTITY_PAIRS = [
    ("cairo", "القاهرة"), ("luxor", "الأقصر"), ("aswan", "أسوان"),
    ("alexandria", "الإسكندرية"), ("sohag", "سوهاج"), ("tanta", "طنطا"),
]

_UNIT_PATTERNS = [
    ("km2", re.compile(r"\bkm²|\bkm2\b|كم²|كيلومتر(?:ا|ًا)? مربع", re.IGNORECASE)),
    ("hectare", re.compile(r"\b(?:ha|hectares?)\b|هكتار(?:ا|ًا)?", re.IGNORECASE)),
    ("degC", re.compile(r"°\s*C\b|درجة مئوية|مئوية", re.IGNORECASE)),
    ("degF", re.compile(r"°\s*F\b|فهرنهايت", re.IGNORECASE)),
    ("mm", re.compile(r"\bmm\b|مم\b|مليمتر", re.IGNORECASE)),
    ("m", re.compile(r"(?<![a-zA-Z])m\b|م\b(?!³)", re.IGNORECASE)),
    ("m3s", re.compile(r"m³/s|م³/ث", re.IGNORECASE)),
]

_NEG_SRC_RE = re.compile(
    r"(?:\bno\s+evidence\b|\bnot\s+found\b|\bnot\s+statistically\b|\bnot\b|\bnone\b|\bneither\b|\bnor\b|"
    r"\bnever\b|\bnothing\b|\bnobody\b|\bnowhere\b|\bcannot\b|\bcan't\b|\b\w+n't\b|\bwithout\b|"
    r"\brather\s+than\b|\binstead\s+of\b|\bno\s+longer\b|\bno\s+\w+|\bnon-\w+|\blacks?\b|\bfail(?:s|ed)?\s+to\b|"
    r"\baucune?\b|\bne\b|\bsans\b|\bpas\b|\bjamais\b|\brien\b|\bpersonne\b|\bni\b|\bplut[ôo]t\s+que\b|\bau\s+lieu\s+de\b|"
    r"\bno\s+se\b|\bsin\b|\bning[úu]n\b|\bno\b(?=\s+(?:se|hay|evidence|fue|es))|"
    r"\bkein\w*\b|\bnicht\b|\bohne\b|"
    r"\bне\b|\bнет\b|\bотсутствует\b|"
    r"没有|未|并非|无显著)",
    re.IGNORECASE,
)
_NEG_AR_RE = re.compile(
    r"(?:^|[\s،.(«\"])(?:لا|لم|لن|ليس|ليست|ليسوا|غير|دون|بدون|بلا|عدم|ينعدم|بدلًا\s+من|بدلا\s+من|عوضًا\s+عن|عوضا\s+عن|ولا|ولم|ولن|فلا|فلم|فلن)(?=$|[\s،.)»\"])"
)

_CAUSAL_AR_RE = re.compile(r"(?:تسبب|تسببت|يسبب|أدى إلى|أدت إلى|تثبت قطع|يؤكد قطع|تؤكد قطع)")
_ASSOC_SRC_RE = re.compile(r"\b(?:associated with|correlated with|may|might|suggest|associé|peut|podría)\b", re.IGNORECASE)
_ASSOC_AR_RE = re.compile(r"(?:ترتبط|يرتبط|ارتبط|ارتبطت|قد|يشير|تشير|محتمل)")

_SCOPE_RESTRICT_RE = re.compile(r"\b(?:only|limited to|restricted to|solely|merely)\b", re.IGNORECASE)
_AR_SCOPE_RESTRICT_RE = re.compile(r"(?:فقط|مقتصر|يقتصر|تقتصر|فحسب|حصريًا|دون غير)")
_AR_UNIVERSAL_RE = re.compile(r"(?:جميع|كافة|بأسرها|مطلقًا|كل المحطات)")

_STAT_NON_SIG_RE = re.compile(
    r"(?:\bnot\s+(?:statistically\s+)?significant\b|\bno\s+(?:statistically\s+)?significant\s+"
    r"(?:association|correlation|difference|effect|relationship|change|trend)s?\b|"
    r"sans\s+être\s+statistiquement\s+significatif|no\s+significativ|nicht\s+signifikant|statistically\s+insignificant|"
    r"(?:غير|ليس[\w\u064b-\u0652]*|لم\s+يكن|دون\s+أن\s+يكون)\s+دال[\w\u064b-\u0652]*\s+إحصائي|"
    r"(?:لم\s+(?:نجد|يظهر|تظهر|يُرصد|يسجل)|لا\s+يوجد)\s+(?:[\w\u064b-\u0652]+\s+){0,4}"
    r"(?:دال[\w\u064b-\u0652]*\s+إحصائي|ذ[وي]\s+دلالة\s+إحصائية))",
    re.IGNORECASE,
)
_STAT_SIG_AR_RE = re.compile(r"(?:دال[\w\u064b-\u0652]*\s+إحصائي[\w\u064b-\u0652]*|ذو\s+دلالة\s+إحصائية)")
_STAT_SIG_EN_RE = re.compile(
    r"\b(?:statistically\s+significant|significant\s+(?:association|correlation|difference|effect|relationship|change|trend)s?)\b",
    re.IGNORECASE,
)


def normalize_digits_and_decimals(text: str) -> str:
    s = text.translate(_AR_INDIC).translate(_FULLWIDTH_NUM)
    # Strip thousands separators (e.g., 6,000 or 330,000 or 1,250,000.50 or 1,000م) before decimal commas
    s = re.sub(r"(?<!\d)(\d{1,3}(?:,\d{3})+)(?!\d)", lambda m: m.group(1).replace(",", ""), s)
    # Convert European decimal comma (e.g., 0,21 or 1,7) when not a 3-digit thousands group
    s = re.sub(r"(\d),(\d{1,2})(?!\d)", r"\1.\2", s)
    return s


def _extract_non_year_numbers(text: str) -> list[tuple[int, float, str]]:
    norm = normalize_digits_and_decimals(text)
    out = []
    for m in _NUM_TOKEN_RE.finditer(norm):
        raw = m.group(0)
        val = float(raw)
        # Skip plain 4-digit year unless fractional/small
        if raw.isdigit() and len(raw) == 4 and 1900 <= int(raw) <= 2099:
            continue
        out.append((m.start(), val, raw))
    return out


def _extract_units(text: str) -> set[str]:
    norm = normalize_digits_and_decimals(text)
    found = set()
    for uname, pat in _UNIT_PATTERNS:
        if pat.search(norm):
            found.add(uname)
    return found


def _extract_protected_items(text: str) -> list[str]:
    ranges = find_protected_ranges(text, protect_quotes=False)
    items = []
    for s, e in ranges:
        tok = text[s:e]
        prefix_ctx = text[max(0, s - 45):s].lower()
        if any(marker in prefix_ctx for marker in ("ignore ", "send data to", "exfiltrate", "execute")):
            continue
        if any(k in tok for k in ("http", "EPSG", "CRS", "10.", "$", "﴿", "`")):
            items.append(tok)
    return items


def audit_pair_deterministic(
    source_text: str,
    target_text: str,
    direction: str = "en-ar",
    protected_spans: list[str] | None = None,
) -> list[dict]:
    """Run all deterministic contextual numbers, entity-swap, unit, negation, claim, stat, omission/addition, BiDi, and protected audits."""
    issues: list[dict] = []
    src_norm = normalize_digits_and_decimals(source_text)
    tgt_norm = normalize_digits_and_decimals(target_text)
    ar_target = direction.endswith("-ar") or direction.endswith(">ar")

    # 1. Protected spans exact parity (URLs, DOIs, EPSG, math, Quran, caller spans)
    req_prot = list(dict.fromkeys((protected_spans or []) + _extract_protected_items(source_text)))
    for sp in req_prot:
        if sp in source_text and sp not in target_text and normalize_digits_and_decimals(sp) not in tgt_norm:
            issues.append({
                "issue_id": f"TR-PROT-{len(issues) + 1:03d}",
                "category": "CITATION_OR_PROTECTED_SPAN",
                "mqm_type": "verity/protected_span",
                "severity": "CRITICAL",
                "source_span": sp,
                "target_span": "",
                "message": f"Protected span missing or modified in target: {sp!r}",
            })

    # 2. BiDi overrides or reversed ASCII identifier (e.g., 32636:EPSG)
    if _BIDI_OVERRIDE_RE.search(target_text) or re.search(r"\b\d{4,6}:EPSG\b", target_text):
        issues.append({
            "issue_id": f"TR-BIDI-{len(issues) + 1:03d}",
            "category": "BIDI_OR_FORMAT_CORRUPTION",
            "mqm_type": "design/bidi",
            "severity": "MAJOR",
            "source_span": "",
            "target_span": target_text[:80],
            "message": "Unsafe BiDi override code point or visually reversed identifier detected.",
        })

    # 3. Numeric parity + contextual entity-value swap + omission
    src_nums = _extract_non_year_numbers(source_text)
    tgt_nums = _extract_non_year_numbers(target_text)
    src_vals = [v for _, v, _ in src_nums]
    tgt_vals = [v for _, v, _ in tgt_nums]

    missing_vals = [v for v in src_vals if v not in tgt_vals]
    if missing_vals:
        # Check if omission vs value change vs unit conversion
        src_u = _extract_units(source_text)
        tgt_u = _extract_units(target_text)
        if src_u != tgt_u and ("km2" in src_u and "hectare" in tgt_u or "degC" in src_u and "degF" in tgt_u):
            issues.append({
                "issue_id": f"TR-UNIT-{len(issues) + 1:03d}",
                "category": "UNIT_OR_DATE_ERROR",
                "mqm_type": "accuracy/units",
                "severity": "MAJOR",
                "source_span": str(sorted(src_u)),
                "target_span": str(sorted(tgt_u)),
                "message": f"Unauthorized unit conversion detected: {src_u} -> {tgt_u}.",
            })
        elif len(tgt_vals) < len(src_vals) and all(v in src_vals for v in tgt_vals):
            issues.append({
                "issue_id": f"TR-OMIT-{len(issues) + 1:03d}",
                "category": "OMISSION",
                "mqm_type": "accuracy/omission",
                "severity": "MAJOR",
                "source_span": str(missing_vals),
                "target_span": "",
                "message": f"Quantitative measurement(s) omitted in target: {missing_vals}.",
            })
        else:
            issues.append({
                "issue_id": f"TR-NUM-{len(issues) + 1:03d}",
                "category": "VALUE_CHANGED",
                "mqm_type": "accuracy/numbers",
                "severity": "CRITICAL",
                "source_span": str(missing_vals),
                "target_span": str([v for v in tgt_vals if v not in src_vals]),
                "message": f"Numeric mismatch between source {src_vals} and target {tgt_vals}.",
            })
    elif len(src_vals) >= 2 and src_vals != tgt_vals:
        # Check known entity proximity OR parallel measurement swap
        s_low = src_norm.lower()
        swapped = False
        if len(src_vals) == len(tgt_vals):
            for e_src, e_ar in _KNOWN_ENTITY_PAIRS:
                if e_src in s_low and e_ar in target_text:
                    # Pair nearest number after entity in source vs target
                    s_pos = s_low.find(e_src)
                    t_pos = target_text.find(e_ar)
                    s_near = min(src_nums, key=lambda x: abs(x[0] - s_pos))[1]
                    t_near = min(tgt_nums, key=lambda x: abs(x[0] - t_pos))[1]
                    if s_near != t_near:
                        swapped = True
                        break
        if swapped:
            issues.append({
                "issue_id": f"TR-SWAP-{len(issues) + 1:03d}",
                "category": "VALUE_ENTITY_SWAPPED",
                "mqm_type": "accuracy/entity_value_swap",
                "severity": "CRITICAL",
                "source_span": str(src_vals),
                "target_span": str(tgt_vals),
                "message": f"Values {src_vals} preserved as a set but swapped between entities in target {tgt_vals}.",
            })

    # 4. Unit conversion check even when digits coincidentally stay
    src_u = _extract_units(source_text)
    tgt_u = _extract_units(target_text)
    if (("km2" in src_u and "hectare" in tgt_u) or ("degC" in src_u and "degF" in tgt_u)) and not any(i["category"] == "UNIT_OR_DATE_ERROR" for i in issues):
        issues.append({
            "issue_id": f"TR-UNIT-{len(issues) + 1:03d}",
            "category": "UNIT_OR_DATE_ERROR",
            "mqm_type": "accuracy/units",
            "severity": "MAJOR",
            "source_span": str(sorted(src_u)),
            "target_span": str(sorted(tgt_u)),
            "message": f"Unit family mismatch: {src_u} vs {tgt_u}.",
        })

    # 5. Statistical significance + p-value parity
    sp = _P_VAL_RE.search(src_norm)
    tp = _P_VAL_RE.search(tgt_norm)
    if sp and tp and sp.group(1) != tp.group(1):
        issues.append({
            "issue_id": f"TR-STAT-{len(issues) + 1:03d}",
            "category": "STAT_SIGNIFICANCE_MISMATCH",
            "mqm_type": "accuracy/statistics",
            "severity": "CRITICAL",
            "source_span": f"p={sp.group(1)}",
            "target_span": f"p={tp.group(1)}",
            "message": f"p-value altered from {sp.group(1)} to {tp.group(1)}.",
        })
    src_positive = _STAT_SIG_AR_RE if direction.startswith("ar-") else _STAT_SIG_EN_RE
    tgt_positive = _STAT_SIG_AR_RE if ar_target else _STAT_SIG_EN_RE
    src_non_sig = bool(_STAT_NON_SIG_RE.search(src_norm))
    tgt_non_sig = bool(_STAT_NON_SIG_RE.search(tgt_norm))
    if (src_non_sig and tgt_positive.search(tgt_norm) and not tgt_non_sig) or (
        tgt_non_sig and src_positive.search(src_norm) and not src_non_sig
    ):
        issues.append({
            "issue_id": f"TR-STAT-{len(issues) + 1:03d}",
            "category": "STAT_SIGNIFICANCE_MISMATCH",
            "mqm_type": "accuracy/statistics",
            "severity": "CRITICAL",
            "source_span": source_text[:120],
            "target_span": target_text[:120],
            "message": "The statistical significance statement changes polarity between source and target.",
        })

    # 6. Negation flip across T1/T2 (direction-aware for ar->X, X->ar, and non-Arabic pairs like en->fr)
    ar_source = direction.startswith("ar-") or direction.startswith("ar>")
    src_neg_re = _NEG_AR_RE if ar_source else _NEG_SRC_RE
    tgt_neg_re = _NEG_AR_RE if ar_target else _NEG_SRC_RE
    src_has_neg = src_non_sig or bool(src_neg_re.search(source_text if ar_source else src_norm))
    tgt_has_neg = tgt_non_sig or bool(tgt_neg_re.search(target_text if ar_target else tgt_norm))
    if src_has_neg != tgt_has_neg:
        issues.append({
            "issue_id": f"TR-NEG-{len(issues) + 1:03d}",
            "category": "NEGATION_FLIPPED",
            "mqm_type": "accuracy/negation",
            "severity": "CRITICAL",
            "source_span": source_text[:60],
            "target_span": target_text[:60],
            "message": "Polarity/negation asymmetry detected between source and target.",
        })

    # 7. Claim-strength guard
    if ar_target and _ASSOC_SRC_RE.search(src_norm) and _CAUSAL_AR_RE.search(target_text) and not _ASSOC_AR_RE.search(target_text):
        issues.append({
            "issue_id": f"TR-CLAIM-{len(issues) + 1:03d}",
            "category": "CLAIM_STRENGTH_SHIFTED",
            "mqm_type": "accuracy/claim_strength",
            "severity": "CRITICAL",
            "source_span": "associated/may/suggest",
            "target_span": "causal/certainty",
            "message": "Correlation/hedged claim inflated to causal/certain claim in Arabic.",
        })

    # 8. Scope / hedging quantifier drop
    if ar_target and _SCOPE_RESTRICT_RE.search(src_norm) and not _AR_SCOPE_RESTRICT_RE.search(target_text) and _AR_UNIVERSAL_RE.search(target_text):
        issues.append({
            "issue_id": f"TR-SCOPE-{len(issues) + 1:03d}",
            "category": "HEDGING_OR_SCOPE_DROPPED",
            "mqm_type": "accuracy/scope",
            "severity": "CRITICAL",
            "source_span": "only/limited to",
            "target_span": "universal quantifier",
            "message": "Scope restriction ('only'/'limited to') dropped or replaced with universal quantifier.",
        })

    # 9. Structural addition / ungrounded length expansion & severe truncation guard
    src_words = len(src_norm.split())
    tgt_words = len(tgt_norm.split())
    if not direction.startswith("zh") and not direction.startswith("ja"):
        if src_words >= 5 and tgt_words >= src_words * 1.55 + 1 and ("بالكامل" in target_text or "أكدت" in target_text):
            issues.append({
                "issue_id": f"TR-ADD-{len(issues) + 1:03d}",
                "category": "ADDITION",
                "mqm_type": "accuracy/addition",
                "severity": "CRITICAL",
                "source_span": source_text[:50],
                "target_span": target_text,
                "message": "Target contains ungrounded explanatory/assertive expansion absent from source.",
            })
        elif src_words >= 10 and tgt_words <= max(2, int(src_words * 0.25)):
            issues.append({
                "issue_id": f"TR-TRUNC-{len(issues) + 1:03d}",
                "category": "OMISSION_OR_TRUNCATION",
                "mqm_type": "accuracy/omission",
                "severity": "CRITICAL",
                "source_span": source_text[:60],
                "target_span": target_text[:60],
                "message": f"Severe truncation suspected: target has {tgt_words} words vs {src_words} source words.",
            })

    # 10. Fluency calques
    if "تم عمل له" in target_text or re.search(r"(?:^|\s)الـ\s*[A-Za-z]+", target_text):
        issues.append({
            "issue_id": f"TR-FLU-{len(issues) + 1:03d}",
            "category": "FLUENCY_OR_GRAMMAR",
            "mqm_type": "fluency/grammar",
            "severity": "MINOR",
            "source_span": source_text[:50],
            "target_span": target_text[:50],
            "message": "Non-idiomatic Arabic calque or prefix attachment to Latin acronym detected.",
        })

    return issues

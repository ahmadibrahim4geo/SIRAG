"""Unicode cluster, ordinary harakat (U+064B..U+0652), and base-text preservation contract (§5)."""
import re

ORDINARY_DIACRITICS = frozenset("\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652")
TANWIN_MARKS = frozenset("\u064b\u064c\u064d")
SHADDA = "\u0651"
VOWELS_WITHOUT_SHADDA = frozenset("\u064b\u064c\u064d\u064e\u064f\u0650\u0652")
PRESERVED_STRUCTURAL_MARKS = frozenset(
    "\u0653\u0654\u0655\u0670"
    "\u06d6\u06d7\u06d8\u06d9\u06da\u06db\u06dc\u06df\u06e0\u06e1\u06e2\u06e3\u06e4\u06e5\u06e6\u06e7\u06e8\u06ea\u06eb\u06ec\u06ed"
)
AR_BASE_RE = re.compile(r"^[\u0621-\u064a\u0671-\u06d3\u06ee-\u06ef\u06fa-\u06fc]$")


def is_combining_arabic_mark(ch: str) -> bool:
    return ch in ORDINARY_DIACRITICS or ch in PRESERVED_STRUCTURAL_MARKS


def split_grapheme_clusters(text: str) -> list[str]:
    """Split text into base+combining mark clusters without altering code points."""
    clusters: list[str] = []
    for ch in text:
        if is_combining_arabic_mark(ch) and clusters:
            clusters[-1] += ch
        else:
            clusters.append(ch)
    return clusters


def canonicalize_marks(marks: str) -> str:
    """Canonical ordering: structural marks first, then Shadda (U+0651), then one vowel/sukun."""
    other = "".join(m for m in marks if m not in ORDINARY_DIACRITICS)
    has_shadda = SHADDA in marks
    vowels = "".join(m for m in marks if m in VOWELS_WITHOUT_SHADDA)
    return other + (SHADDA if has_shadda else "") + vowels[:1]


def canonicalize_cluster_order(word: str) -> str:
    """Canonicalize combining mark order across each grapheme cluster of a word."""
    parts: list[str] = []
    for cl in split_grapheme_clusters(word):
        parts.append(cl[0] + canonicalize_marks(cl[1:]) if len(cl) > 1 else cl)
    return "".join(parts)


def strip_ordinary_diacritics(
    text: str,
    policy: str = "all",
    protected_ranges: list[tuple[int, int]] | tuple[tuple[int, int], ...] = (),
    custom_remove_set: set[str] | frozenset[str] | None = None,
) -> str:
    """Strip ordinary U+064B..U+0652 per explicit REMOVE policy; never touch structural marks or protected spans."""
    if policy == "all":
        drop = ORDINARY_DIACRITICS
    elif policy == "keep_shadda":
        drop = ORDINARY_DIACRITICS - {SHADDA}
    elif policy == "keep_tanwin":
        drop = ORDINARY_DIACRITICS - TANWIN_MARKS
    elif policy == "custom":
        drop = frozenset(custom_remove_set or ()) & ORDINARY_DIACRITICS
    else:
        raise ValueError(f"Unsupported remove_policy: {policy}")

    def _in_protected(idx: int) -> bool:
        return any(s <= idx < e for s, e in protected_ranges)

    out: list[str] = []
    for idx, ch in enumerate(text):
        if _in_protected(idx):
            out.append(ch)
        elif ch in drop:
            continue
        else:
            out.append(ch)
    return "".join(out)


def strip_word_marks(word: str) -> str:
    return "".join(ch for ch in word if ch not in ORDINARY_DIACRITICS)


def validate_unicode_marks(text: str) -> list[dict]:
    """Check orphan marks, duplicate shadda, conflicting/duplicate vowels; Shadda + single vowel is valid."""
    issues: list[dict] = []
    pos = 0
    for cl in split_grapheme_clusters(text):
        base = cl[0]
        marks = cl[1:]
        if is_combining_arabic_mark(base):
            issues.append({
                "issue_type": "INVALID_UNICODE",
                "span_start": pos,
                "span_end": pos + len(cl),
                "original_text": cl,
                "reason": "Orphan combining diacritic at start of span with no base letter.",
                "severity": "CRITICAL",
            })
            pos += len(cl)
            continue
        if not marks:
            pos += len(cl)
            continue
        ord_marks = [m for m in marks if m in ORDINARY_DIACRITICS]
        if not AR_BASE_RE.match(base) and ord_marks:
            issues.append({
                "issue_type": "INVALID_UNICODE",
                "span_start": pos,
                "span_end": pos + len(cl),
                "original_text": cl,
                "reason": "Orphan Arabic diacritic not attached to an Arabic base letter.",
                "severity": "CRITICAL",
            })
        elif ord_marks:
            shadda_cnt = ord_marks.count(SHADDA)
            vowel_cnt = sum(1 for m in ord_marks if m in VOWELS_WITHOUT_SHADDA)
            if shadda_cnt > 1 or vowel_cnt > 1:
                issues.append({
                    "issue_type": "INVALID_UNICODE",
                    "span_start": pos,
                    "span_end": pos + len(cl),
                    "original_text": cl,
                    "reason": f"Conflicting or duplicate diacritics in cluster (shadda={shadda_cnt}, vowels={vowel_cnt}).",
                    "severity": "CRITICAL",
                })
        pos += len(cl)
    return issues


def check_base_text_preservation(
    before: str,
    after: str,
    protected_strings: list[str] | tuple[str, ...] = (),
) -> tuple[bool, list[str]]:
    """Verify bare letters/punctuation/BiDi match and every literal protected span is byte-identical."""
    errors: list[str] = []
    if strip_ordinary_diacritics(before, "all") != strip_ordinary_diacritics(after, "all"):
        errors.append("Base letters, hamza, punctuation, whitespace, or structural characters changed.")
    for span in protected_strings:
        if before.count(span) != after.count(span):
            errors.append(f"Protected span altered or count mismatch: {span!r}")
    return (not errors), errors


MARK_NAMES_AR: dict[str, str] = {
    "\u064b": "تنوين فتح",
    "\u064c": "تنوين ضم",
    "\u064d": "تنوين كسر",
    "\u064e": "فتحة",
    "\u064f": "ضمة",
    "\u0650": "كسرة",
    "\u0651": "شدة",
    "\u0652": "سكون",
}


def _describe_marks_ar(marks: str) -> str:
    ord_marks = [MARK_NAMES_AR[ch] for ch in marks if ch in MARK_NAMES_AR]
    return " + ".join(ord_marks) if ord_marks else "دون حركة"


def explain_diacritic_diff(original: str, suggested: str) -> dict:
    """Return atomic character-level Arabic harakat changes preserving ligatures/base letters."""
    orig_clusters = split_grapheme_clusters(original)
    sugg_clusters = split_grapheme_clusters(suggested)
    changes: list[dict] = []
    if len(orig_clusters) == len(sugg_clusters):
        for idx, (oc, sc) in enumerate(zip(orig_clusters, sugg_clusters), start=1):
            if oc != sc and oc[:1] == sc[:1]:
                om, sm = oc[1:], sc[1:]
                olbl, slbl = _describe_marks_ar(om), _describe_marks_ar(sm)
                changes.append({
                    "char_index": idx,
                    "base_char": oc[:1],
                    "from_marks": om,
                    "to_marks": sm,
                    "from_label": olbl,
                    "to_label": slbl,
                })
    summary_ar = "؛ ".join(
        f"حرف {c['char_index']} ({c['base_char']}): {c['from_label']} ← {c['to_label']}"
        for c in changes
    )
    return {"changed_count": len(changes), "changes": changes, "summary_ar": summary_ar}

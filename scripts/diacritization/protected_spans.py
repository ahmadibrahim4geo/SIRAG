"""Protected span detection (URLs, DOIs, EPSG/CRS, math, code, Quranic spans, literal quotes, numbers)."""
import re

from .quran_verifier import find_quotations, find_unmarked_quran_spans

PROTECT_PATTERNS = [
    re.compile(r"```[\s\S]*?```"),
    re.compile(r"`[^`\n]+`"),
    re.compile(r"\$\$[\s\S]*?\$\$|\$[^$\n]+\$"),
    re.compile(r"https?://[^\s\)\]>»\"']+"),
    re.compile(r"\b10\.\d{4,9}/[^\s,;\"'<>]+", re.IGNORECASE),
    re.compile(r"\b(?:EPSG|CRS|ORCID)[:\s_-]*[0-9X-]{3,20}\b", re.IGNORECASE),
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    re.compile(r"[A-Za-z]:\\[^\s,;\"']+"),
]
LATIN_IDENTIFIER_PATTERN = re.compile(r"\b[A-Za-z_][A-Za-z0-9_/-]{1,}\b")
NUMBER_PATTERN = re.compile(r"[-+]?\d+(?:[.,:/]\d+)*%?(?!\w)")
QUOTE_PATTERNS = [
    re.compile(r"«[^»]+»"),
    re.compile(r'"[^"\n]+"'),
]


def _merge_ranges(ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not ranges:
        return []
    ordered = sorted(ranges)
    merged = [ordered[0]]
    for s, e in ordered[1:]:
        ps, pe = merged[-1]
        if s <= pe:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def find_protected_ranges(
    text: str,
    explicit_spans: list[str] | tuple[str, ...] = (),
    protect_quotes: bool = True,
    *,
    protect_numbers: bool = True,
    protect_latin_identifiers: bool = True,
) -> list[tuple[int, int]]:
    """Return sorted non-overlapping (start, end) offsets of immutable text spans."""
    explicit_quotes = find_quotations(text)
    ranges = [(quote.start, quote.end) for quote in explicit_quotes]
    if protect_quotes:
        for quote in find_unmarked_quran_spans(text):
            if not any(s <= quote.start < e or s < quote.end <= e for s, e in ranges):
                ranges.append((quote.start, quote.end))
    for pat in PROTECT_PATTERNS:
        for m in pat.finditer(text):
            ranges.append((m.start(), m.end()))
    if protect_latin_identifiers:
        ranges.extend(match.span() for match in LATIN_IDENTIFIER_PATTERN.finditer(text))
    if protect_numbers:
        ranges.extend(match.span() for match in NUMBER_PATTERN.finditer(text))
    if protect_quotes:
        for pat in QUOTE_PATTERNS:
            for m in pat.finditer(text):
                ranges.append((m.start(), m.end()))
    for span in explicit_spans:
        if not span:
            continue
        start = 0
        while True:
            idx = text.find(span, start)
            if idx < 0:
                break
            ranges.append((idx, idx + len(span)))
            start = idx + len(span)
    return _merge_ranges(ranges)


def is_span_protected(start: int, end: int, ranges: list[tuple[int, int]]) -> bool:
    for s, e in ranges:
        if start < e and end > s:
            return True
    return False


def verify_protected_ranges(before: str, after: str, ranges: list[tuple[int, int]]) -> bool:
    """Read back the exact detected spans in sequence and preserve occurrence counts.

    This is a text invariant, not a semantic or theological verification.
    """
    last = cursor = 0
    for start, end in ranges:
        if not isinstance(start, int) or not isinstance(end, int) or not (last <= start < end <= len(before)):
            raise ValueError("Invalid protected range")
        literal = before[start:end]
        found = after.find(literal, cursor)
        if found < 0 or after.count(literal) != before.count(literal):
            return False
        last, cursor = end, found + len(literal)
    return True

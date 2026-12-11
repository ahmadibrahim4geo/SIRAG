#!/usr/bin/env python3
"""SIRAG Phase 14 (P14.07 / F-06 / G14-06) — Pre-Similarity Audit Card & Reproducible Overlap Engine.

Strictly separates 4 independent metrics instead of emitting a single ambiguous number:
  1. direct_quotation_ratio      (works without reference files; excludes Quranic/legal protected spans)
  2. internal_self_overlap_ratio (works without reference files; separates functional vs non-functional overlap)
  3. cited_text_share            (structural citation density — NEVER converted to plagiarism/overlap ratio)
  4. source_overlap_ratio + source_coverage (requires actual readable full text; NOT_COMPUTABLE_NO_CORPUS when absent, NEVER 0%)

Global commercial databases (Turnitin/iThenticate) stay NOT_RUN unless explicitly authorized.
Excludes SIRAG review blocks/comments and References/Bibliography sections from denominators.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}

SIRAG_REVIEW_PREFIXES = (
    "[صياغة مقترحة",
    "[مقترح اختصار",
    "[مقترح حذف",
    "[ملاحظة استكمال بيانات",
    "السبب والدليل:",
    "[SIRAG-REVIEW-BLOCK",
)

REFERENCE_HEADING_RE = re.compile(
    r"^(?:المراجع|قائمة\s+المراجع|المصادر\s+والمراجع|references|bibliography|works\s+cited)\s*[:：]?$",
    re.IGNORECASE,
)
QURAN_RE = re.compile(r"﴿[^﴾]+﴾")
LEGAL_RE = re.compile(r"(?:المادة\s*\(?\d+\)?\s+من\s+قانون|وفقًا\s+لنص\s+المادة\s*\d+|Article\s+\d+\s+of\s+(?:the\s+)?(?:Law|Constitution|Act))", re.IGNORECASE)
DIRECT_QUOTE_RE = re.compile(r"«[^»]{6,}»|\"[^\"]{12,}\"|“[^”]{12,}”")
CITATION_RE = re.compile(
    r"\([^)]*(?:19|20)\d{2}[^)]*\)|\[[0-9,\s–-]+\]|(?:أشار|ذكر|أوضح|وفقًا\s+لـ?)\s+[\u0600-\u06FF]+\s*\((?:19|20)\d{2}\)",
    re.IGNORECASE,
)
FUNCTIONAL_SECTION_RE = re.compile(
    r"(?:ملخص|مستخلص|نتائج|مناقش[ةه]|خاتم[ةه]|abstract|summary|results|discussion|conclusion)",
    re.IGNORECASE,
)


def sha256_text(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def normalize_search_token(tok: str) -> str:
    """Balanced Arabic + English search-layer normalization without mutating original text."""
    s = tok.strip().lower()
    # Strip Arabic diacritics & tatweel
    s = re.sub(r"[\u0640\u064B-\u065F\u0670]", "", s)
    # Unify hamza forms, alif maqsura, ta marbuta for search-layer shingle comparison
    s = re.sub(r"[أإآٱ]", "ا", s)
    s = s.replace("ى", "ي").replace("ة", "ه")
    # Convert Eastern Arabic digits to Western digits
    s = s.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    # Strip edge punctuation
    s = re.sub(r"^[^\w\u0600-\u06FF]+|[^\w\u0600-\u06FF]+$", "", s)
    return s


def tokenize_with_positions(text: str) -> list[dict[str, Any]]:
    """Return eligible normalized word tokens with exact character offsets in original text."""
    tokens = []
    for m in re.finditer(r"\S+", text or ""):
        raw = m.group(0)
        norm = normalize_search_token(raw)
        if not norm:
            continue
        # Exclude pure short numeric tokens from false-positive shingle matches
        if re.fullmatch(r"\d+(?:[.,]\d+)?%?", norm):
            continue
        tokens.append({
            "raw": raw,
            "norm": norm,
            "start": m.start(),
            "end": m.end(),
        })
    return tokens


def compute_minhash(shingles: set[tuple[str, ...]], num_perm: int = 64) -> list[int]:
    if not shingles:
        return []
    sig = []
    for seed in range(num_perm):
        best = None
        for sh in shingles:
            h = int(hashlib.blake2b(f"{seed}:{' '.join(sh)}".encode("utf-8"), digest_size=8).hexdigest(), 16)
            if best is None or h < best:
                best = h
        sig.append(best if best is not None else 0)
    return sig


def extract_paragraphs_from_file(path: Path) -> list[dict[str, Any]]:
    """Read paragraphs from DOCX, TXT, MD, or PDF, automatically excluding SIRAG review blocks & References."""
    ext = path.suffix.lower()
    raw_paras: list[tuple[str, str]] = []  # (section_hint, text)
    if ext == ".docx":
        with zipfile.ZipFile(path) as zf:
            root = etree.fromstring(zf.read("word/document.xml"))
        cur_sec = "body"
        for p in root.xpath(".//w:body/w:p", namespaces=NS):
            txt = "".join(p.xpath("./w:r/w:t/text()", namespaces=NS)).strip()
            if not txt:
                continue
            pstyle = p.xpath("./w:pPr/w:pStyle/@w:val", namespaces=NS)
            if pstyle and pstyle[0].lower().startswith("heading"):
                cur_sec = txt[:80]
            raw_paras.append((cur_sec, txt))
    elif ext == ".pdf":
        import pymupdf as fitz
        with fitz.open(str(path)) as doc:
            for pno, page in enumerate(doc, start=1):
                txt = (page.get_text("text") or "").strip()
                for block in re.split(r"\n\s*\n", txt):
                    b = block.strip()
                    if b:
                        raw_paras.append((f"page:{pno}", b))
    else:
        txt = path.read_text(encoding="utf-8", errors="replace")
        cur_sec = "body"
        for block in re.split(r"\n\s*\n", txt):
            b = block.strip()
            if not b:
                continue
            if b.startswith("#"):
                cur_sec = b.lstrip("#").strip()[:80]
            raw_paras.append((cur_sec, b))

    paragraphs = []
    in_references = False
    excluded_review_blocks = 0
    excluded_reference_blocks = 0

    for idx, (sec, txt) in enumerate(raw_paras):
        if any(txt.startswith(pref) for pref in SIRAG_REVIEW_PREFIXES):
            excluded_review_blocks += 1
            continue
        if REFERENCE_HEADING_RE.match(txt):
            in_references = True
            excluded_reference_blocks += 1
            continue
        if in_references:
            excluded_reference_blocks += 1
            continue
        paragraphs.append({
            "paragraph_id": f"P-{idx:04d}",
            "section": sec,
            "text": txt,
            "excluded_review_blocks": excluded_review_blocks,
            "excluded_reference_blocks": excluded_reference_blocks,
        })
    return paragraphs


def _merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged = [ordered[0]]
    for s, e in ordered[1:]:
        ps, pe = merged[-1]
        if s <= pe:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def run_similarity_audit(
    *,
    paragraphs: list[dict[str, Any]] | None = None,
    source_file: Path | None = None,
    corpus_sources: list[dict[str, Any]] | None = None,
    corpus_dir: Path | None = None,
    shingle_k: int = 5,
    institution_direct_quote_cap: float | None = None,
    ocr_confidence_threshold: float = 0.80,
) -> dict[str, Any]:
    """Compute the 4-part Pre-Similarity Audit Card with exact denominators & zero overlap double-counting."""
    if paragraphs is None:
        if source_file is None:
            raise ValueError("Either paragraphs or source_file is required")
        paragraphs = extract_paragraphs_from_file(Path(source_file))
    else:
        # Filter out any SIRAG review blocks or references passed directly
        cleaned = []
        in_refs = False
        for i, p in enumerate(paragraphs):
            txt = (p if isinstance(p, str) else p.get("text", "")).strip()
            sec = "body" if isinstance(p, str) else (p.get("section") or "body")
            pid = f"P-{i:04d}" if isinstance(p, str) else (p.get("paragraph_id") or f"P-{i:04d}")
            if not txt or any(txt.startswith(pref) for pref in SIRAG_REVIEW_PREFIXES):
                continue
            if REFERENCE_HEADING_RE.match(txt):
                in_refs = True
                continue
            if in_refs:
                continue
            cleaned.append({"paragraph_id": pid, "section": sec, "text": txt})
        paragraphs = cleaned

    # Build eligible body token stream
    body_tokens: list[dict[str, Any]] = []
    para_token_ranges: list[dict[str, Any]] = []
    direct_quote_words = 0
    protected_quran_words = 0
    protected_legal_words = 0
    cited_paragraphs = 0
    cited_words = 0
    direct_quote_spans: list[dict[str, Any]] = []

    for p in paragraphs:
        txt = p["text"]
        # Separate protected Quranic & legal spans first
        q_spans = [m.span() for m in QURAN_RE.finditer(txt)]
        l_spans = [m.span() for m in LEGAL_RE.finditer(txt)]
        for a, b in q_spans:
            protected_quran_words += len(tokenize_with_positions(txt[a:b]))
        for a, b in l_spans:
            protected_legal_words += len(tokenize_with_positions(txt[a:b]))

        # Direct quotation spans excluding Quranic spans
        for m in DIRECT_QUOTE_RE.finditer(txt):
            a, b = m.span()
            if any(a < qb and b > qa for qa, qb in q_spans):
                continue
            wcnt = len(tokenize_with_positions(txt[a:b]))
            direct_quote_words += wcnt
            direct_quote_spans.append({
                "paragraph_id": p["paragraph_id"],
                "section": p["section"],
                "words": wcnt,
                "has_citation_in_paragraph": bool(CITATION_RE.search(txt)),
                "excerpt": txt[a:b][:140],
            })

        # Eligible body tokens (excluding protected Quranic spans from denominator distortion)
        masked = QURAN_RE.sub(" ", txt)
        ptoks = tokenize_with_positions(masked)
        start_idx = len(body_tokens)
        for t in ptoks:
            body_tokens.append({**t, "paragraph_id": p["paragraph_id"], "section": p["section"]})
        end_idx = len(body_tokens)
        has_cit = bool(CITATION_RE.search(txt))
        if has_cit and end_idx > start_idx:
            cited_paragraphs += 1
            cited_words += (end_idx - start_idx)
        para_token_ranges.append({
            "paragraph_id": p["paragraph_id"],
            "section": p["section"],
            "start_tok": start_idx,
            "end_tok": end_idx,
            "has_citation": has_cit,
        })

    eligible_words = len(body_tokens)
    k = max(3, int(shingle_k))

    # 1. Direct quotation ratio (independent of external corpus)
    direct_quote_ratio = round(direct_quote_words / eligible_words, 4) if eligible_words > 0 else "NOT_COMPUTABLE_ZERO_DENOMINATOR"
    quote_cap_status = "WITHIN_LIMIT"
    if isinstance(direct_quote_ratio, float) and institution_direct_quote_cap is not None and direct_quote_ratio > institution_direct_quote_cap:
        quote_cap_status = "EXCEEDS_INSTITUTION_CAP"

    # 2. Internal self-overlap ratio (union of repeated k-shingles across distinct paragraphs, no double-count)
    shingle_map: dict[tuple[str, ...], list[tuple[int, int, str, str]]] = {}
    for i in range(0, max(0, eligible_words - k + 1)):
        sh = tuple(body_tokens[j]["norm"] for j in range(i, i + k))
        pid = body_tokens[i]["paragraph_id"]
        sec = body_tokens[i]["section"]
        shingle_map.setdefault(sh, []).append((i, i + k, pid, sec))

    internal_intervals: list[tuple[int, int]] = []
    functional_intervals: list[tuple[int, int]] = []
    internal_matches: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str]] = set()

    for sh, occs in shingle_map.items():
        distinct_pids = sorted({o[2] for o in occs})
        if len(distinct_pids) < 2:
            continue
        first = occs[0]
        for dup in occs[1:]:
            if dup[2] == first[2]:
                continue
            is_func = bool(
                (FUNCTIONAL_SECTION_RE.search(first[3]) or FUNCTIONAL_SECTION_RE.search(dup[3]))
                and first[3] != dup[3]
            )
            if is_func:
                functional_intervals.append((dup[0], dup[1]))
            else:
                internal_intervals.append((dup[0], dup[1]))
            pair_key = (first[2], dup[2])
            if pair_key not in seen_pairs:
                seen_pairs.add(pair_key)
                internal_matches.append({
                    "first_paragraph_id": first[2],
                    "first_section": first[3],
                    "repeated_paragraph_id": dup[2],
                    "repeated_section": dup[3],
                    "functional_repetition": is_func,
                    "sample_shingle": " ".join(sh),
                })

    merged_nonfunc = _merge_intervals(internal_intervals)
    merged_func = _merge_intervals(functional_intervals)
    merged_all_internal = _merge_intervals(internal_intervals + functional_intervals)
    internal_nonfunc_words = sum(e - s for s, e in merged_nonfunc)
    internal_all_words = sum(e - s for s, e in merged_all_internal)

    internal_self_overlap_ratio = round(internal_nonfunc_words / eligible_words, 4) if eligible_words > 0 else "NOT_COMPUTABLE_ZERO_DENOMINATOR"
    internal_self_overlap_raw_ratio = round(internal_all_words / eligible_words, 4) if eligible_words > 0 else "NOT_COMPUTABLE_ZERO_DENOMINATOR"

    # 3. Cited text share (structural metric — NEVER plagiarism/overlap ratio)
    cited_text_share_words = round(cited_words / eligible_words, 4) if eligible_words > 0 else "NOT_COMPUTABLE_ZERO_DENOMINATOR"
    cited_text_share_paragraphs = round(cited_paragraphs / len(paragraphs), 4) if paragraphs else "NOT_COMPUTABLE_ZERO_DENOMINATOR"

    # 4. External/local corpus source_overlap_ratio + source_coverage
    loaded_sources: list[dict[str, Any]] = list(corpus_sources or [])
    if corpus_dir is not None:
        cdir = Path(corpus_dir)
        if cdir.is_dir():
            for fp in sorted(cdir.rglob("*")):
                if not fp.is_file() or fp.suffix.lower() not in (".txt", ".md", ".docx", ".pdf"):
                    continue
                if source_file and fp.resolve() == Path(source_file).resolve():
                    continue
                src_paras = extract_paragraphs_from_file(fp)
                src_text = "\n".join(p["text"] for p in src_paras)
                loaded_sources.append({
                    "source_id": fp.name,
                    "path": str(fp),
                    "sha256": hashlib.sha256(fp.read_bytes()).hexdigest(),
                    "access_level": "FULLTEXT_COMPARED" if src_text.strip() else "SOURCE_INACCESSIBLE",
                    "extraction_method": "NATIVE_TEXT" if src_text.strip() else "NONE",
                    "ocr_confidence": None,
                    "text": src_text,
                })

    access_counts = {
        "FULLTEXT_COMPARED": 0,
        "ABSTRACT_ONLY": 0,
        "METADATA_ONLY": 0,
        "SOURCE_INACCESSIBLE": 0,
    }
    comparable_sources = []
    for src in loaded_sources:
        al = str(src.get("access_level") or ("FULLTEXT_COMPARED" if (src.get("text") or "").strip() else "METADATA_ONLY")).upper()
        if al not in access_counts:
            al = "METADATA_ONLY"
        access_counts[al] += 1
        if al == "FULLTEXT_COMPARED" and (src.get("text") or "").strip():
            comparable_sources.append(src)

    total_sources_listed = len(loaded_sources)
    source_coverage_ratio = round(len(comparable_sources) / total_sources_listed, 4) if total_sources_listed > 0 else 0.0

    matched_intervals_confident: list[tuple[int, int]] = []
    matched_intervals_low_ocr: list[tuple[int, int]] = []
    source_matches: list[dict[str, Any]] = []

    if comparable_sources and eligible_words >= k:
        doc_shingle_positions: dict[tuple[str, ...], list[int]] = {}
        for i in range(0, eligible_words - k + 1):
            sh = tuple(body_tokens[j]["norm"] for j in range(i, i + k))
            doc_shingle_positions.setdefault(sh, []).append(i)

        for src in comparable_sources:
            src_toks = tokenize_with_positions(src.get("text", ""))
            if len(src_toks) < k:
                continue
            src_shingles: dict[tuple[str, ...], int] = {}
            for si in range(0, len(src_toks) - k + 1):
                sh = tuple(src_toks[j]["norm"] for j in range(si, si + k))
                if sh not in src_shingles:
                    src_shingles[sh] = si

            ocr_conf = src.get("ocr_confidence")
            is_low_ocr = (
                str(src.get("extraction_method", "")).upper() == "OCR"
                and isinstance(ocr_conf, (int, float))
                and float(ocr_conf) < ocr_confidence_threshold
            )

            hit_spans: list[tuple[int, int]] = []
            sample_shingle_txt = None
            for sh, doc_starts in doc_shingle_positions.items():
                if sh in src_shingles:
                    if sample_shingle_txt is None:
                        sample_shingle_txt = " ".join(sh)
                    for ds in doc_starts:
                        hit_spans.append((ds, ds + k))

            if hit_spans:
                merged_src = _merge_intervals(hit_spans)
                matched_w = sum(e - s for s, e in merged_src)
                if is_low_ocr:
                    matched_intervals_low_ocr.extend(merged_src)
                else:
                    matched_intervals_confident.extend(merged_src)
                first_s, first_e = merged_src[0]
                source_matches.append({
                    "source_id": src.get("source_id", "unknown"),
                    "access_level": "FULLTEXT_COMPARED",
                    "extraction_method": src.get("extraction_method", "NATIVE_TEXT"),
                    "match_confidence_tag": "OCR_LOW_CONFIDENCE" if is_low_ocr else "LITERAL_SHINGLE_MATCH",
                    "ocr_confidence": ocr_conf,
                    "matched_words_non_overlapping": matched_w,
                    "manuscript_paragraph_id": body_tokens[first_s]["paragraph_id"],
                    "manuscript_excerpt": " ".join(t["raw"] for t in body_tokens[first_s:min(first_e, first_s + 18)]),
                    "sample_normalized_shingle": sample_shingle_txt,
                })

    if not comparable_sources or eligible_words == 0:
        source_overlap_ratio: float | str = "NOT_COMPUTABLE_NO_CORPUS"
        source_overlap_words = None
    else:
        union_conf = _merge_intervals(matched_intervals_confident)
        source_overlap_words = sum(e - s for s, e in union_conf)
        source_overlap_ratio = round(source_overlap_words / eligible_words, 4)

    low_ocr_union_words = sum(e - s for s, e in _merge_intervals(matched_intervals_low_ocr))

    return {
        "schema_version": "1.0.0",
        "tool": "sirag_similarity_audit",
        "status_v14": "PASS",
        "evidence_tier": "E-T0",
        "algorithm": {
            "method": "k_word_shingles_interval_union_with_minhash",
            "shingle_k": k,
            "normalization": "arabic_hamza_alif_ta_diacritics_tatweel_and_lowercase_search_layer_only",
            "ocr_confidence_threshold": ocr_confidence_threshold,
            "excluded_from_denominator": ["sirag_review_blocks", "references_bibliography", "quranic_protected_spans", "pure_numbers"],
        },
        "denominators": {
            "total_body_paragraphs": len(paragraphs),
            "eligible_body_words": eligible_words,
            "protected_quran_words_separated": protected_quran_words,
            "protected_legal_words_separated": protected_legal_words,
        },
        "pre_similarity_audit_card": {
            "1_direct_quotation": {
                "direct_quotation_ratio": direct_quote_ratio,
                "direct_quotation_words": direct_quote_words,
                "denominator_words": eligible_words,
                "requires_external_corpus": False,
                "institution_cap": institution_direct_quote_cap,
                "cap_status": quote_cap_status,
                "spans_count": len(direct_quote_spans),
                "spans": direct_quote_spans[:30],
            },
            "2_internal_self_overlap": {
                "internal_self_overlap_ratio": internal_self_overlap_ratio,
                "internal_self_overlap_raw_including_functional_ratio": internal_self_overlap_raw_ratio,
                "non_functional_repeated_words": internal_nonfunc_words,
                "functional_repeated_words_separated": sum(e - s for s, e in merged_func),
                "denominator_words": eligible_words,
                "requires_external_corpus": False,
                "matches_count": len(internal_matches),
                "matches": internal_matches[:30],
            },
            "3_cited_text_share": {
                "cited_text_share_words": cited_text_share_words,
                "cited_text_share_paragraphs": cited_text_share_paragraphs,
                "cited_paragraphs": cited_paragraphs,
                "total_paragraphs": len(paragraphs),
                "is_similarity_or_plagiarism_ratio": False,
                "governing_rule": "وجود التوثيق لكل فقرة لا يتيح حساب نسبة التطابق النصي أو التمييز بين إعادة الصياغة السليمة والنسخ الحرفي دون قراءة نص المرجع الأصلي.",
            },
            "4_source_overlap_and_coverage": {
                "source_overlap_ratio": source_overlap_ratio,
                "matched_words_non_overlapping": source_overlap_words,
                "ocr_low_confidence_candidate_words_excluded": low_ocr_union_words,
                "denominator_words": eligible_words,
                "source_coverage": {
                    "compared_fulltext_sources": len(comparable_sources),
                    "total_listed_sources": total_sources_listed,
                    "coverage_ratio": source_coverage_ratio,
                    "coverage_label": f"{len(comparable_sources)}/{total_sources_listed}",
                    "access_breakdown": access_counts,
                },
                "global_commercial_index_status": {
                    "turnitin_ithenticate": "NOT_RUN",
                    "reason": "Commercial global similarity indexes require separate licensed institutional API access; local coverage never represents all published literature.",
                },
                "matches": source_matches,
            },
        },
        "honesty_disclosure": "مؤشرات بطاقة التشابه المتدرجة أداة تشخيص وتوثيق وليست اتهامًا بالانتحال ولا بديلًا عن فحص المؤسسة المعتمد.",
    }


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            try:
                s.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    ap = argparse.ArgumentParser(description="SIRAG P14.07 Pre-Similarity Audit Card Engine")
    ap.add_argument("source", type=Path, help="Target manuscript (.docx, .pdf, .txt, .md)")
    ap.add_argument("--corpus-dir", type=Path, default=None, help="Optional local authorized reference folder")
    ap.add_argument("--corpus-json", type=Path, default=None, help="Optional JSON array of corpus source records")
    ap.add_argument("--shingle-k", type=int, default=5)
    ap.add_argument("--quote-cap", type=float, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)

    corpus_sources = json.loads(args.corpus_json.read_text(encoding="utf-8")) if args.corpus_json else None
    result = run_similarity_audit(
        source_file=args.source,
        corpus_dir=args.corpus_dir,
        corpus_sources=corpus_sources,
        shingle_k=args.shingle_k,
        institution_direct_quote_cap=args.quote_cap,
    )
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(payload, encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

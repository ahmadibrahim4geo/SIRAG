# -*- coding: utf-8 -*-
"""SIRAG Multi-Source Citation Verifier (S3 / R8).

Verifies BibTeX or JSON bibliography records across Crossref -> DataCite
(datasets/software/Zenodo/Figshare) -> OpenAlex -> arXiv fallback with dual
retraction checking (Crossref `updated-by` Retraction Watch + OpenAlex
`is_retracted` + `expression_of_concern`).

Assigns the 9 canonical verification statuses:
  verified, found-add-doi, mismatch, doi-not-found, uncertain,
  not-found, retracted, unverifiable, error

Supports idempotent non-destructive `.bib` annotation (`% UNVERIFIED (...)`)
and strictly blocks live network calls unless `network_approved=True`.
Pure Python 3.9+ standard library.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable

_ENTRY_RE = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.MULTILINE)
_FIELD_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_-]*)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|\"([^\"]*)\"|(\d+))")
_ANNO_RE = re.compile(r"^% UNVERIFIED \([^)]+\):.*\n", re.MULTILINE)


def norm_str(text: str) -> str:
    s = unicodedata.normalize("NFKC", str(text or ""))
    s = re.sub(r"[{}]", "", s)
    s = re.sub(r"[^\w\u0600-\u06FF\s]", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def norm_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    s = str(doi).strip()
    s = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^doi:\s*", "", s, flags=re.IGNORECASE).strip().lower()
    return s if re.match(r"^10\.\d{4,9}/\S+$", s) else None


def title_similarity(a: str, b: str) -> float:
    na, nb = norm_str(a), norm_str(b)
    if not na or not nb:
        return 0.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


def first_surname(author_field: str | list[str] | None) -> str:
    if isinstance(author_field, list):
        first = str(author_field[0]) if author_field else ""
    else:
        first = re.split(r"\s+and\s+", str(author_field or ""), flags=re.IGNORECASE)[0]
    first = first.strip()
    if "," in first:
        return norm_str(first.split(",", 1)[0])
    parts = norm_str(first).split()
    return parts[-1] if parts else ""


def parse_bib(text: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    matches = list(_ENTRY_RE.finditer(text))
    for i, m in enumerate(matches):
        etype = m.group(1).lower()
        if etype in ("comment", "preamble", "string"):
            continue
        key = m.group(2).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end]
        fields: dict[str, str] = {}
        for fm in _FIELD_RE.finditer(body):
            fname = fm.group(1).lower()
            val = fm.group(2) if fm.group(2) is not None else (fm.group(3) if fm.group(3) is not None else (fm.group(4) or ""))
            fields[fname] = re.sub(r"\s+", " ", val).strip()
        entries.append(
            {
                "key": key,
                "entry_type": etype,
                "doi": norm_doi(fields.get("doi")),
                "title": fields.get("title", ""),
                "author": fields.get("author", ""),
                "year": int(fields["year"]) if fields.get("year", "").isdigit() else None,
                "fields": fields,
                "span": (m.start(), end),
            }
        )
    return entries


def _default_http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> tuple[int, str]:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "SIRAG/4.7.0 (citation-verifier)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return int(e.code), ""
    except Exception:
        return 0, ""


def _extract_crossref_notice(msg: dict[str, Any]) -> tuple[str | None, str | None]:
    for rel in ("updated-by", "update-to"):
        for item in msg.get(rel) or []:
            utype = str(item.get("type", "")).lower()
            if utype in ("retraction", "withdrawal", "removal"):
                return "retracted", item.get("DOI")
            if "concern" in utype:
                return "expression_of_concern", item.get("DOI")
    return None, None


def _has_arabic(text: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF]", str(text or "")))


def _build_field_comparisons(entry: dict[str, Any], rec: dict[str, Any]) -> list[dict[str, Any]]:
    comparisons: list[dict[str, Any]] = []
    if entry.get("title") and rec.get("title"):
        sim = title_similarity(entry["title"], rec["title"])
        comparisons.append({
            "field": "title",
            "expected": entry["title"],
            "found": rec["title"],
            "match": sim >= 0.72,
            "similarity": round(sim, 3),
        })
    ey = entry.get("year")
    ry = rec.get("year")
    if ey and ry:
        comparisons.append({
            "field": "year",
            "expected": int(ey),
            "found": int(ry),
            "match": abs(int(ey) - int(ry)) <= 1,
        })
    ea = first_surname(entry.get("author"))
    ra = first_surname(rec.get("first_author"))
    if ea and ra:
        match = (ea == ra or ea in ra or ra in ea)
        comparisons.append({
            "field": "author",
            "expected": ea,
            "found": ra,
            "match": match,
        })
    return comparisons


def _compare_metadata(entry: dict[str, Any], rec: dict[str, Any]) -> tuple[bool, list[str]]:
    problems: list[str] = []
    for cmp_row in _build_field_comparisons(entry, rec):
        if not cmp_row["match"]:
            f = cmp_row["field"]
            if f == "title":
                problems.append(f"title_mismatch(sim={cmp_row['similarity']:.2f})")
            else:
                problems.append(f"{f}_mismatch({cmp_row['expected']}!={cmp_row['found']})")
    return len(problems) == 0, problems


def verify_entry(
    entry: dict[str, Any],
    *,
    network_approved: bool = False,
    http_get: Callable[[str, dict[str, str] | None], tuple[int, str]] | None = None,
    mailto: str | None = None,
) -> dict[str, Any]:
    key = entry.get("key") or entry.get("id") or "unknown"
    doi = norm_doi(entry.get("doi"))
    title = str(entry.get("title") or "").strip()

    if not doi and not title:
        return {"key": key, "status": "unverifiable", "reason": "Neither DOI nor title supplied", "source": None, "field_comparisons": [], "retrieved_bibtex": None}
    if not network_approved:
        return {
            "key": key,
            "doi": doi,
            "status": "error",
            "reason": "BLOCKED_LOCAL_ONLY: explicit network_approved=true required for external citation lookup",
            "source": None,
            "field_comparisons": [],
            "retrieved_bibtex": None,
        }

    getter = http_get or (lambda u, h=None: _default_http_get(u, h))
    headers = {"User-Agent": f"SIRAG/4.7.0 (mailto:{mailto})" if mailto else "SIRAG/4.7.0"}
    had_lookup_error = False

    def _lookup_doi(target_doi: str) -> tuple[dict[str, Any] | None, str | None, str | None]:
        nonlocal had_lookup_error
        # 1. Crossref
        st, body = getter(f"https://api.crossref.org/works/{urllib.parse.quote(target_doi, safe='')}", headers)
        if st == 200 and body:
            msg = json.loads(body).get("message", {})
            notice, notice_doi = _extract_crossref_notice(msg)
            authors = msg.get("author") or []
            fa = authors[0].get("family", "") if authors else ""
            yr = None
            for dk in ("published-print", "published-online", "issued"):
                dp = (msg.get(dk) or {}).get("date-parts") or [[]]
                if dp and dp[0]:
                    yr = dp[0][0]
                    break
            rec = {"doi": target_doi, "title": (msg.get("title") or [""])[0], "first_author": fa, "year": yr, "notice": notice, "notice_doi": notice_doi}
            # Cross-check OpenAlex is_retracted
            oa_st, oa_body = getter(f"https://api.openalex.org/works/doi:{urllib.parse.quote(target_doi, safe='')}", headers)
            if oa_st == 200 and oa_body:
                oa = json.loads(oa_body)
                if oa.get("is_retracted") is True:
                    rec["notice"] = "retracted"
            return rec, "crossref", None
        if st in (0, 429, 500, 502, 503):
            had_lookup_error = True

        # 2. DataCite (datasets, software, Zenodo, Figshare)
        st, body = getter(f"https://api.datacite.org/dois/{urllib.parse.quote(target_doi, safe='')}", headers)
        if st == 200 and body:
            attr = (json.loads(body).get("data") or {}).get("attributes") or {}
            titles = attr.get("titles") or []
            creators = attr.get("creators") or []
            fa = creators[0].get("familyName") or creators[0].get("name", "") if creators else ""
            return (
                {"doi": target_doi, "title": titles[0].get("title", "") if titles else "", "first_author": fa, "year": attr.get("publicationYear"), "notice": None, "notice_doi": None},
                "datacite",
                None,
            )
        if st in (0, 429, 500, 502, 503):
            had_lookup_error = True

        # 3. OpenAlex DOI direct
        st, body = getter(f"https://api.openalex.org/works/doi:{urllib.parse.quote(target_doi, safe='')}", headers)
        if st == 200 and body:
            oa = json.loads(body)
            auths = oa.get("authorships") or []
            fa = ((auths[0].get("author") or {}).get("display_name", "")) if auths else ""
            notice = "retracted" if oa.get("is_retracted") is True else None
            return (
                {"doi": target_doi, "title": oa.get("title", ""), "first_author": fa, "year": oa.get("publication_year"), "notice": notice, "notice_doi": None},
                "openalex",
                None,
            )
        if st in (0, 429, 500, 502, 503):
            had_lookup_error = True
        return None, None, "doi-not-found"

    if doi:
        rec, src, err = _lookup_doi(doi)
        if rec:
            comparisons = _build_field_comparisons(entry, rec)
            if rec.get("notice") == "retracted":
                return {"key": key, "doi": doi, "status": "retracted", "reason": "Retraction/withdrawal notice reported", "notice_doi": rec.get("notice_doi"), "source": src, "field_comparisons": comparisons, "retrieved_bibtex": None, "resolved": rec}
            if rec.get("notice") == "expression_of_concern":
                return {"key": key, "doi": doi, "status": "uncertain", "reason": "Expression of concern notice reported", "notice_doi": rec.get("notice_doi"), "source": src, "field_comparisons": comparisons, "retrieved_bibtex": None, "resolved": rec}
            ok, probs = _compare_metadata(entry, rec)
            if ok:
                return {"key": key, "doi": doi, "status": "verified", "reason": "DOI resolved and title/author/year agree", "source": src, "field_comparisons": comparisons, "retrieved_bibtex": None, "resolved": rec}
            return {"key": key, "doi": doi, "status": "mismatch", "reason": "; ".join(probs), "source": src, "field_comparisons": comparisons, "retrieved_bibtex": None, "resolved": rec}
        if had_lookup_error:
            return {"key": key, "doi": doi, "status": "error", "reason": "One or more upstream lookup services failed/rate-limited", "source": None, "retrieved_bibtex": None}
        out = {"key": key, "doi": doi, "status": "doi-not-found", "reason": "DOI did not resolve in Crossref, DataCite, or OpenAlex", "source": None, "retrieved_bibtex": None}
        if _has_arabic(title):
            out["note"] = "Missing from international index does not prove fabrication for Arabic/regional works."
        return out

    # Title-based lookup: OpenAlex -> arXiv fallback
    oa_url = f"https://api.openalex.org/works?search={urllib.parse.quote(title)}&per-page=3"
    st, body = getter(oa_url, headers)
    if st == 200 and body:
        for cand in (json.loads(body).get("results") or []):
            sim = title_similarity(title, cand.get("title", ""))
            if sim >= 0.85:
                cand_doi = norm_doi(cand.get("doi"))
                auths = cand.get("authorships") or []
                fa = ((auths[0].get("author") or {}).get("display_name", "")) if auths else ""
                rec = {"doi": cand_doi, "title": cand.get("title", ""), "first_author": fa, "year": cand.get("publication_year")}
                comparisons = _build_field_comparisons(entry, rec)
                if cand.get("is_retracted") is True:
                    return {"key": key, "suggested_doi": cand_doi, "status": "retracted", "reason": "Matched work is flagged retracted in OpenAlex", "source": "openalex", "field_comparisons": comparisons, "retrieved_bibtex": None, "resolved": rec}
                ok, probs = _compare_metadata(entry, rec)
                if ok and cand_doi:
                    return {"key": key, "suggested_doi": cand_doi, "status": "found-add-doi", "reason": "Unambiguous OpenAlex match found; add suggested DOI", "source": "openalex", "field_comparisons": comparisons, "retrieved_bibtex": None, "resolved": rec}
                return {"key": key, "suggested_doi": cand_doi, "status": "uncertain", "reason": "; ".join(probs) or "Title matched without DOI", "source": "openalex", "field_comparisons": comparisons, "retrieved_bibtex": None, "resolved": rec}
    elif st in (0, 429, 500, 502, 503):
        had_lookup_error = True

    # arXiv fallback
    ax_url = f"https://export.arxiv.org/api/query?search_query=ti:{urllib.parse.quote(title)}&max_results=3"
    st, body = getter(ax_url, headers)
    if st == 200 and body:
        try:
            root = ET.fromstring(body)
            ns = {"a": "http://www.w3.org/2005/Atom"}
            for node in root.findall("a:entry", ns):
                atitle = (node.findtext("a:title", "", ns) or "").strip()
                if title_similarity(title, atitle) >= 0.85:
                    aid = (node.findtext("a:id", "", ns) or "").strip()
                    fa = (node.findtext("a:author/a:name", "", ns) or "").strip()
                    pub = (node.findtext("a:published", "", ns) or "")[:4]
                    rec = {"title": atitle, "first_author": fa, "year": int(pub) if pub.isdigit() else None}
                    comparisons = _build_field_comparisons(entry, rec)
                    return {"key": key, "status": "verified", "reason": f"Matched arXiv record ({aid})", "source": "arxiv", "arxiv_url": aid, "field_comparisons": comparisons, "retrieved_bibtex": None, "resolved": rec}
        except ET.ParseError:
            had_lookup_error = True
    elif st in (0, 429, 500, 502, 503):
        had_lookup_error = True

    if had_lookup_error:
        return {"key": key, "status": "error", "reason": "Upstream service unavailable or rate-limited", "source": None, "retrieved_bibtex": None}
    out = {"key": key, "status": "not-found", "reason": "No plausible match in OpenAlex or arXiv", "source": None, "retrieved_bibtex": None}
    if _has_arabic(title):
        out["note"] = "Missing from international index does not prove fabrication for Arabic/regional works."
    return out


def annotate_bib_text(bib_text: str, results: list[dict[str, Any]]) -> str:
    """Idempotently prepend `% UNVERIFIED (<status>): <reason>` above attention-needed BibTeX entries."""
    cleaned = _ANNO_RE.sub("", bib_text)
    by_key = {r["key"]: r for r in results if r.get("status") not in ("verified", "found-add-doi")}
    out_parts: list[str] = []
    last = 0
    for m in _ENTRY_RE.finditer(cleaned):
        key = m.group(2).strip()
        out_parts.append(cleaned[last:m.start()])
        if key in by_key:
            r = by_key[key]
            out_parts.append(f"% UNVERIFIED ({r['status']}): {r.get('reason', '')}\n")
        out_parts.append(cleaned[m.start():m.end()])
        last = m.end()
    out_parts.append(cleaned[last:])
    return "".join(out_parts)


_WEB_FALLBACK_STATUSES = {"mismatch", "doi-not-found", "not-found", "unverifiable"}


def compute_entailment_gate(claims: list[dict[str, Any]] | None) -> tuple[list[str] | None, bool | None]:
    """Return reference keys requiring full-text claim checks, or (None, None) if claims were not supplied."""
    if claims is None:
        return None, None
    keys: list[str] = []
    seen: set[str] = set()
    for c in claims:
        if not isinstance(c, dict):
            continue
        if c.get("directly_verifiable") is not True or c.get("unambiguously_attributed") is not True:
            continue
        ref_ids = c.get("reference_ids") or ([c["reference_id"]] if c.get("reference_id") else [])
        for rid in ref_ids:
            rs = str(rid).strip()
            if rs and rs not in seen:
                seen.add(rs)
                keys.append(rs)
    return keys, len(keys) == 0


def verify_batch(
    entries: list[dict[str, Any]],
    *,
    network_approved: bool = False,
    http_get: Callable[[str, dict[str, str] | None], tuple[int, str]] | None = None,
    mailto: str | None = None,
    claims: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    results = [verify_entry(e, network_approved=network_approved, http_get=http_get, mailto=mailto) for e in entries]
    counts: dict[str, int] = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    needs_human = sum(1 for r in results if r["status"] not in ("verified", "found-add-doi"))
    needs_web_fallback = [r["key"] for r in results if r["status"] in _WEB_FALLBACK_STATUSES]
    checkable_ref_keys, skip_fulltext_check = compute_entailment_gate(claims)
    out: dict[str, Any] = {
        "schema_version": "1.0",
        "total": len(results),
        "needs_human_review": needs_human,
        "needs_web_fallback": needs_web_fallback,
        "status_counts": counts,
        "results": results,
    }
    if checkable_ref_keys is not None:
        out["checkable_ref_keys"] = checkable_ref_keys
        out["skip_fulltext_check"] = skip_fulltext_check
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG Multi-Source Citation Verifier")
    ap.add_argument("bib_path", nargs="?")
    ap.add_argument("--approve-network", action="store_true")
    ap.add_argument("--annotate", action="store_true")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    mailto = os.environ.get("CROSSREF_MAILTO")

    if args.stdin_json:
        payload = json.loads(sys.stdin.read() or "{}")
        entries = parse_bib(payload["bib_text"]) if payload.get("bib_text") else (payload.get("entries") or [])
        res = verify_batch(
            entries,
            network_approved=bool(payload.get("network_approved")),
            mailto=payload.get("mailto") or mailto,
            claims=payload.get("claims"),
        )
        if payload.get("annotate") and payload.get("bib_text"):
            res["annotated_bib"] = annotate_bib_text(payload["bib_text"], res["results"])
        print(json.dumps(res, ensure_ascii=False))
        return 0

    if not args.bib_path:
        ap.error("Provide a .bib file or --stdin-json")
    p = Path(args.bib_path)
    text = p.read_text(encoding="utf-8")
    res = verify_batch(parse_bib(text), network_approved=args.approve_network, mailto=mailto)
    if args.annotate:
        p.write_text(annotate_bib_text(text, res["results"]), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["needs_human_review"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

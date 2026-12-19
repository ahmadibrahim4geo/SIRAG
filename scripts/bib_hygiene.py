# -*- coding: utf-8 -*-
"""SIRAG BibTeX Hygiene, Reference Interop (BibTeX/RIS/CSL-JSON), and Fulltext Status (S3).

Pure Python 3.9+ standard library. Zero network calls by default.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    from scripts.citation_verifier_batch import norm_doi, norm_str, parse_bib
except ImportError:
    from citation_verifier_batch import norm_doi, norm_str, parse_bib

_REQUIRED_FIELDS = {
    "article": ("author", "title", "journal", "year"),
    "inproceedings": ("author", "title", "booktitle", "year"),
    "book": ("title", "publisher", "year"),
    "phdthesis": ("author", "title", "school", "year"),
    "mastersthesis": ("author", "title", "school", "year"),
    "misc": ("title",),
}


def lint_bib(bib_text: str) -> dict[str, Any]:
    entries = parse_bib(bib_text)
    issues: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    seen_dois: dict[str, str] = {}
    seen_titles: dict[str, str] = {}

    if bib_text.count("{") != bib_text.count("}"):
        issues.append({"key": "*", "severity": "error", "code": "UNBALANCED_BRACES", "message": "Unbalanced curly braces in BibTeX file"})

    for e in entries:
        key = e["key"]
        if key in seen_keys:
            issues.append({"key": key, "severity": "error", "code": "DUPLICATE_KEY", "message": f"Duplicate citation key '{key}'"})
        seen_keys.add(key)

        req = _REQUIRED_FIELDS.get(e["entry_type"], ("title", "year"))
        for f in req:
            if not e["fields"].get(f):
                issues.append({"key": key, "severity": "warning", "code": "MISSING_FIELD", "message": f"Missing '{f}' for @{e['entry_type']}"})

        raw_doi = e["fields"].get("doi", "")
        if raw_doi and raw_doi.lower().startswith("http"):
            issues.append({"key": key, "severity": "warning", "code": "DOI_URL_PREFIX", "message": "Store bare DOI (10.xxxx/...) without https://doi.org/ prefix"})
        if e["doi"]:
            if e["doi"] in seen_dois:
                issues.append({"key": key, "severity": "error", "code": "DUPLICATE_DOI", "message": f"Duplicate DOI {e['doi']} (already in '{seen_dois[e['doi']]}')"})
            else:
                seen_dois[e["doi"]] = key

        nt = norm_str(e["title"])
        if nt:
            if nt in seen_titles:
                issues.append({"key": key, "severity": "warning", "code": "DUPLICATE_TITLE", "message": f"Normalized title matches '{seen_titles[nt]}'"})
            else:
                seen_titles[nt] = key

    return {
        "schema_version": "1.0",
        "entries_count": len(entries),
        "error_count": sum(1 for x in issues if x["severity"] == "error"),
        "warning_count": sum(1 for x in issues if x["severity"] == "warning"),
        "clean": len(issues) == 0,
        "issues": issues,
    }


def read_ris(ris_text: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    cur: dict[str, Any] = {"authors": []}
    for raw in ris_text.splitlines():
        m = re.match(r"^([A-Z0-9]{2})\s{2}-\s?(.*)$", raw.strip())
        if not m:
            continue
        tag, val = m.group(1), m.group(2).strip()
        if tag == "TY":
            cur = {"type": val, "authors": []}
        elif tag in ("AU", "A1"):
            cur["authors"].append(val)
        elif tag in ("TI", "T1"):
            cur["title"] = val
        elif tag in ("JO", "JF", "T2"):
            cur["journal"] = val
        elif tag in ("PY", "Y1"):
            ym = re.search(r"\d{4}", val)
            cur["year"] = int(ym.group(0)) if ym else None
        elif tag == "DO":
            cur["doi"] = norm_doi(val) or val
        elif tag == "ID":
            cur["key"] = val
        elif tag == "ER":
            if cur.get("title") or cur.get("doi"):
                cur.setdefault("key", f"ris_{len(records) + 1}")
                records.append(cur)
            cur = {"authors": []}
    return records


def to_csl_json(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for i, r in enumerate(records, start=1):
        authors = r.get("authors")
        if not authors and r.get("author"):
            authors = [a.strip() for a in re.split(r"\s+and\s+", str(r["author"]), flags=re.IGNORECASE) if a.strip()]
        csl_authors = []
        for a in (authors or []):
            if "," in a:
                fam, giv = [p.strip() for p in a.split(",", 1)]
                csl_authors.append({"family": fam, "given": giv})
            else:
                parts = a.split()
                csl_authors.append({"family": parts[-1], "given": " ".join(parts[:-1])} if len(parts) > 1 else {"literal": a})
        item: dict[str, Any] = {
            "id": r.get("key") or r.get("id") or f"ref_{i}",
            "type": "article-journal",
            "title": r.get("title") or "",
            "author": csl_authors,
        }
        if r.get("year"):
            item["issued"] = {"date-parts": [[int(r["year"])]]}
        if r.get("doi"):
            item["DOI"] = norm_doi(r["doi"]) or r["doi"]
        if r.get("journal") or (r.get("fields") or {}).get("journal"):
            item["container-title"] = r.get("journal") or r["fields"]["journal"]
        out.append(item)
    return out


def to_ris(records: list[dict[str, Any]]) -> str:
    blocks = []
    for r in records:
        lines = ["TY  - JOUR", f"ID  - {r.get('key') or r.get('id') or 'ref'}"]
        if r.get("title"):
            lines.append(f"TI  - {r['title']}")
        authors = r.get("authors") or ([a.strip() for a in re.split(r"\s+and\s+", str(r.get("author", "")), flags=re.IGNORECASE) if a.strip()])
        for a in authors:
            lines.append(f"AU  - {a}")
        if r.get("journal") or (r.get("fields") or {}).get("journal"):
            lines.append(f"JO  - {r.get('journal') or r['fields']['journal']}")
        if r.get("year"):
            lines.append(f"PY  - {r['year']}")
        if r.get("doi"):
            lines.append(f"DO  - {r['doi']}")
        lines.append("ER  -")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def convert_references(content: str, source_format: str, target_format: str) -> dict[str, Any]:
    sf = source_format.lower()
    tf = target_format.lower()
    if sf == "bibtex":
        records = parse_bib(content)
    elif sf == "ris":
        records = read_ris(content)
    elif sf == "csl-json":
        raw = json.loads(content)
        records = [
            {
                "key": x.get("id", f"csl_{i}"),
                "title": x.get("title", ""),
                "authors": [f"{a.get('family', '')}, {a.get('given', '')}".strip(", ") if a.get("family") else a.get("literal", "") for a in (x.get("author") or [])],
                "year": (((x.get("issued") or {}).get("date-parts") or [[None]])[0][0]),
                "doi": norm_doi(x.get("DOI")),
                "journal": x.get("container-title", ""),
            }
            for i, x in enumerate(raw, start=1)
        ]
    else:
        raise ValueError(f"Unsupported source_format: {source_format}")

    if tf == "csl-json":
        converted: Any = to_csl_json(records)
    elif tf == "ris":
        converted = to_ris(records)
    elif tf == "bibtex":
        lines = []
        for r in records:
            auth = " and ".join(r.get("authors") or ([r["author"]] if r.get("author") else []))
            lines.append(
                f"@article{{{r.get('key', 'ref')},\n"
                f"  title = {{{r.get('title', '')}}},\n"
                f"  author = {{{auth}}},\n"
                f"  year = {{{r.get('year', '')}}}"
                + (f",\n  doi = {{{r['doi']}}}" if r.get("doi") else "")
                + "\n}"
            )
        converted = "\n\n".join(lines) + ("\n" if lines else "")
    else:
        raise ValueError(f"Unsupported target_format: {target_format}")
    return {"schema_version": "1.0", "source_format": sf, "target_format": tf, "count": len(records), "output": converted}


def fulltext_status(records: list[dict[str, Any]], local_files: list[str] | None = None) -> dict[str, Any]:
    """Inventory included records lacking local full-text PDFs/Markdown with lawful access pointers."""
    local_stems = {Path(p).stem.lower() for p in (local_files or [])}
    have, missing = [], []
    for r in records:
        key = str(r.get("key") or r.get("id") or "")
        doi = norm_doi(r.get("doi"))
        doi_slug = doi.replace("/", "_").lower() if doi else ""
        matched = key.lower() in local_stems or (doi_slug and doi_slug in local_stems)
        if matched:
            have.append(key)
        else:
            links = {}
            if doi:
                links["doi_landing"] = f"https://doi.org/{doi}"
                links["unpaywall_api_query"] = f"https://api.unpaywall.org/v2/{doi}"
            if r.get("title"):
                links["europe_pmc_search"] = f"https://europepmc.org/search?query={re.sub(r'\\s+', '+', str(r['title'])[:120])}"
            missing.append({"key": key, "title": r.get("title"), "doi": doi, "access_pointers": links, "network_fetched": False})
    return {
        "schema_version": "1.0",
        "total_included": len(records),
        "have_fulltext_count": len(have),
        "missing_fulltext_count": len(missing),
        "have_fulltext_keys": have,
        "missing_fulltext": missing,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG BibTeX Hygiene & Interop")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        p = json.loads(sys.stdin.read() or "{}")
        act = p.get("action")
        if act == "lint":
            res = lint_bib(p.get("bib_text", ""))
        elif act == "convert":
            res = convert_references(p.get("content", ""), p.get("source_format", "bibtex"), p.get("target_format", "csl-json"))
        elif act == "fulltext_status":
            res = fulltext_status(p.get("records") or [], p.get("local_files") or [])
        else:
            raise ValueError(f"Unsupported bib_hygiene action: {act}")
        print(json.dumps(res, ensure_ascii=False))
        return 0
    ap.error("Use --stdin-json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

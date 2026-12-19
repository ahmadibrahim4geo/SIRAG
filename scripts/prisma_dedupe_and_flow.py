# -*- coding: utf-8 -*-
"""SIRAG PRISMA 2020 Multi-Format Deduplicator & Checked Flow Generator (S4).

1. Deduplicates exports from RIS, CSV, and BibTeX by normalized DOI and
   (normalized title + first author surname + year) into a screening table
   and deduplication counts receipt.
2. Validates PRISMA 2020 counts arithmetic AND requires an explicit `search_log`
   entry (`{source, platform, query, date_run, hits, limits}`) for every
   database/register count (refusing missing/placeholder queries, malformed
   dates, or mismatched hit totals unless `allow_unlogged=True`).
3. Renders checked Mermaid (`flowchart TD`), Graphviz DOT, and a PRISMA-S
   supplementary search strategy Markdown table.

Pure Python 3.9+ standard library.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    from scripts.citation_verifier_batch import first_surname, norm_doi, norm_str, parse_bib
    from scripts.bib_hygiene import read_ris
except ImportError:
    from citation_verifier_batch import first_surname, norm_doi, norm_str, parse_bib
    from bib_hygiene import read_ris

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_PLACEHOLDER_RE = re.compile(r"^(?:todo|tbd|placeholder|\.\.\.|n/a|none|query)$", re.IGNORECASE)


def _read_csv_records(csv_text: str, source_label: str) -> list[dict[str, Any]]:
    reader = csv.DictReader(io.StringIO(csv_text))
    rows = []
    for idx, row in enumerate(reader, start=1):
        norm_row = {str(k).strip().lower(): (v or "").strip() for k, v in row.items() if k is not None}
        title = norm_row.get("title") or norm_row.get("ti") or ""
        doi = norm_doi(norm_row.get("doi") or norm_row.get("do"))
        author = norm_row.get("authors") or norm_row.get("author") or norm_row.get("au") or ""
        yr_raw = norm_row.get("year") or norm_row.get("py") or ""
        ym = re.search(r"\d{4}", yr_raw)
        rows.append(
            {
                "id": norm_row.get("id") or f"{source_label}_{idx}",
                "source": source_label,
                "title": title,
                "author": author,
                "year": int(ym.group(0)) if ym else None,
                "doi": doi,
                "abstract": norm_row.get("abstract") or norm_row.get("ab") or "",
            }
        )
    return rows


def dedupe_exports(sources: list[dict[str, Any]]) -> dict[str, Any]:
    """Deduplicate multi-format search exports (`ris`, `csv`, `bibtex`, or `records`)."""
    raw_all: list[dict[str, Any]] = []
    per_source_counts: dict[str, int] = {}

    for src in sources:
        sname = str(src.get("source") or "source")
        fmt = str(src.get("format") or "records").lower()
        content = src.get("content") or ""
        if fmt == "ris":
            parsed = [{**r, "source": sname, "author": "; ".join(r.get("authors") or [])} for r in read_ris(str(content))]
        elif fmt == "bibtex":
            parsed = [{**r, "source": sname} for r in parse_bib(str(content))]
        elif fmt == "csv":
            parsed = _read_csv_records(str(content), sname)
        elif fmt == "records":
            parsed = [{**r, "source": sname, "doi": norm_doi(r.get("doi"))} for r in (src.get("records") or [])]
        else:
            raise ValueError(f"Unsupported export format: {fmt}")
        per_source_counts[sname] = len(parsed)
        raw_all.extend(parsed)

    seen_doi: dict[str, str] = {}
    seen_sig: dict[tuple[str, str, int | None], str] = {}
    unique_records: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []

    for idx, rec in enumerate(raw_all, start=1):
        rid = f"R{idx:05d}"
        doi = norm_doi(rec.get("doi"))
        nt = norm_str(rec.get("title", ""))
        sur = first_surname(rec.get("author") or rec.get("authors"))
        yr = rec.get("year")
        sig = (nt, sur, yr) if nt else None

        dup_of = None
        dup_reason = None
        if doi and doi in seen_doi:
            dup_of = seen_doi[doi]
            dup_reason = f"exact_doi:{doi}"
        elif sig and sig in seen_sig:
            dup_of = seen_sig[sig]
            dup_reason = "normalized_title_author_year"

        if dup_of:
            duplicates.append({"id": rid, "duplicate_of": dup_of, "reason": dup_reason, "source": rec.get("source"), "title": rec.get("title")})
        else:
            if doi:
                seen_doi[doi] = rid
            if sig:
                seen_sig[sig] = rid
            unique_records.append(
                {
                    "id": rid,
                    "source": rec.get("source"),
                    "doi": doi,
                    "title": rec.get("title", ""),
                    "author": rec.get("author", ""),
                    "year": yr,
                    "abstract": rec.get("abstract", ""),
                    "screen_title_abstract": "",
                    "screen_full_text": "",
                    "exclusion_reason": "",
                }
            )

    return {
        "schema_version": "1.0",
        "total_identified": len(raw_all),
        "duplicates_removed": len(duplicates),
        "unique_for_screening": len(unique_records),
        "per_source_counts": per_source_counts,
        "unique_records": unique_records,
        "duplicates": duplicates,
    }


def validate_prisma_counts(spec: dict[str, Any], *, allow_unlogged: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    ident = spec.get("identification") or {}
    databases = int(ident.get("databases", 0))
    registers = int(ident.get("registers", 0))
    other_methods = int(ident.get("other_methods", 0))
    total_db_reg = databases + registers

    search_log = spec.get("search_log") or []
    if not allow_unlogged and total_db_reg > 0:
        if not isinstance(search_log, list) or not search_log:
            errors.append("PRISMA item 7 violation: database/register counts require a non-empty search_log")
        else:
            logged_hits = 0
            for i, entry in enumerate(search_log, start=1):
                q = str(entry.get("query") or "").strip()
                d = str(entry.get("date_run") or "").strip()
                src = str(entry.get("source") or "").strip()
                hits = entry.get("hits")
                if not src:
                    errors.append(f"search_log[{i}] missing source name")
                if not q or len(q) < 3 or _PLACEHOLDER_RE.match(q):
                    errors.append(f"search_log[{i}] missing or placeholder query string")
                if not _DATE_RE.match(d):
                    errors.append(f"search_log[{i}] malformed date_run '{d}' (expected YYYY-MM-DD)")
                if not isinstance(hits, int) or hits < 0:
                    errors.append(f"search_log[{i}] invalid hits count")
                else:
                    logged_hits += hits
            if logged_hits != total_db_reg:
                errors.append(f"search_log hits total ({logged_hits}) does not equal databases+registers ({total_db_reg})")

    rem_dup = int(spec.get("removed_before_screening", {}).get("duplicates", 0))
    rem_auto = int(spec.get("removed_before_screening", {}).get("automation_ineligible", 0))
    rem_other = int(spec.get("removed_before_screening", {}).get("other_reasons", 0))
    expected_screened = total_db_reg - (rem_dup + rem_auto + rem_other)

    scr = spec.get("screening") or {}
    screened = int(scr.get("records_screened", expected_screened))
    excluded_ta = int(scr.get("records_excluded", 0))
    sought = int(scr.get("reports_sought", screened - excluded_ta))
    not_retrieved = int(scr.get("reports_not_retrieved", 0))
    assessed = int(scr.get("reports_assessed", sought - not_retrieved))
    ft_reasons = scr.get("reports_excluded_reasons") or {}
    ft_excluded = sum(int(v) for v in ft_reasons.values()) if isinstance(ft_reasons, dict) else int(scr.get("reports_excluded", 0))
    reports_included = int(spec.get("included", {}).get("reports_included", assessed - ft_excluded))
    studies_included = int(spec.get("included", {}).get("studies_included", reports_included))

    if screened != expected_screened:
        errors.append(f"Arithmetic mismatch: records_screened ({screened}) != identified ({total_db_reg}) - removed ({rem_dup + rem_auto + rem_other})")
    if screened - excluded_ta != sought:
        errors.append(f"Arithmetic mismatch: records_screened ({screened}) - records_excluded ({excluded_ta}) != reports_sought ({sought})")
    if sought - not_retrieved != assessed:
        errors.append(f"Arithmetic mismatch: reports_sought ({sought}) - reports_not_retrieved ({not_retrieved}) != reports_assessed ({assessed})")
    if assessed - ft_excluded != reports_included:
        errors.append(f"Arithmetic mismatch: reports_assessed ({assessed}) - reports_excluded ({ft_excluded}) != reports_included ({reports_included})")
    if studies_included < 0 or (reports_included > 0 and studies_included == 0) or studies_included > reports_included:
        errors.append(f"Arithmetic mismatch: studies_included ({studies_included}) inconsistent with reports_included ({reports_included})")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "computed": {
            "databases": databases,
            "registers": registers,
            "other_methods": other_methods,
            "removed_duplicates": rem_dup,
            "removed_automation": rem_auto,
            "removed_other": rem_other,
            "records_screened": screened,
            "records_excluded": excluded_ta,
            "reports_sought": sought,
            "reports_not_retrieved": not_retrieved,
            "reports_assessed": assessed,
            "reports_excluded": ft_excluded,
            "reports_excluded_reasons": ft_reasons if isinstance(ft_reasons, dict) else {},
            "reports_included": reports_included,
            "studies_included": studies_included,
        },
    }


def render_prisma_mermaid(computed: dict[str, Any]) -> str:
    reasons_str = "; ".join(f"{k}: n={v}" for k, v in (computed.get("reports_excluded_reasons") or {}).items()) or "None"
    return "\n".join(
        [
            "flowchart TD",
            f'  ID["Identification<br/>Databases (n = {computed["databases"]})<br/>Registers (n = {computed["registers"]})"]',
            f'  REM["Removed before screening:<br/>Duplicates (n = {computed["removed_duplicates"]})<br/>Automation (n = {computed["removed_automation"]})<br/>Other (n = {computed["removed_other"]})"]',
            f'  SCR["Records screened<br/>(n = {computed["records_screened"]})"]',
            f'  EXC1["Records excluded<br/>(n = {computed["records_excluded"]})"]',
            f'  SOUGHT["Reports sought for retrieval<br/>(n = {computed["reports_sought"]})"]',
            f'  NORET["Reports not retrieved<br/>(n = {computed["reports_not_retrieved"]})"]',
            f'  ASSESS["Reports assessed for eligibility<br/>(n = {computed["reports_assessed"]})"]',
            f'  EXC2["Reports excluded (n = {computed["reports_excluded"]})<br/>{reasons_str}"]',
            f'  INC["Studies included in review (n = {computed["studies_included"]})<br/>Reports of included studies (n = {computed["reports_included"]})"]',
            "  ID --> REM",
            "  ID --> SCR",
            "  SCR --> EXC1",
            "  SCR --> SOUGHT",
            "  SOUGHT --> NORET",
            "  SOUGHT --> ASSESS",
            "  ASSESS --> EXC2",
            "  ASSESS --> INC",
        ]
    ) + "\n"


def render_prisma_dot(computed: dict[str, Any]) -> str:
    return "\n".join(
        [
            "digraph PRISMA2020 {",
            '  node [shape=box, fontname="Arial"];',
            f'  ID [label="Databases (n={computed["databases"]})\\nRegisters (n={computed["registers"]})"];',
            f'  SCR [label="Records screened (n={computed["records_screened"]})"];',
            f'  SOUGHT [label="Reports sought (n={computed["reports_sought"]})"];',
            f'  ASSESS [label="Reports assessed (n={computed["reports_assessed"]})"];',
            f'  INC [label="Studies included (n={computed["studies_included"]})\\nReports included (n={computed["reports_included"]})"];',
            "  ID -> SCR -> SOUGHT -> ASSESS -> INC;",
            "}",
        ]
    ) + "\n"


def render_search_strategy_table(search_log: list[dict[str, Any]]) -> str:
    lines = ["| Source | Platform | Date Run | Exact Query String | Limits | Hits |", "|---|---|---|---|---|---:|"]
    for row in search_log:
        q = str(row.get("query", "")).replace("|", "\\|")
        lim = str(row.get("limits", "None")).replace("|", "\\|")
        lines.append(f"| {row.get('source','')} | {row.get('platform','')} | {row.get('date_run','')} | `{q}` | {lim} | {row.get('hits',0)} |")
    return "\n".join(lines) + "\n"


def generate_prisma_flow(spec: dict[str, Any], *, fmt: str = "mermaid", allow_unlogged: bool = False) -> dict[str, Any]:
    chk = validate_prisma_counts(spec, allow_unlogged=allow_unlogged)
    if not chk["valid"]:
        return {"schema_version": "1.0", "status": "INVALID_PRISMA_FLOW", "errors": chk["errors"], "diagram": None}
    diag = render_prisma_dot(chk["computed"]) if fmt == "dot" else render_prisma_mermaid(chk["computed"])
    return {
        "schema_version": "1.0",
        "status": "VALID_PRISMA_2020",
        "format": fmt,
        "computed": chk["computed"],
        "diagram": diag,
        "search_strategy_table_md": render_search_strategy_table(spec.get("search_log") or []),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG PRISMA 2020 Deduplicator & Flow Generator")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        p = json.loads(sys.stdin.read() or "{}")
        act = p.get("action")
        if act == "dedupe":
            res = dedupe_exports(p.get("sources") or [])
        elif act == "prisma_flow":
            res = generate_prisma_flow(p.get("spec") or {}, fmt=p.get("format", "mermaid"), allow_unlogged=bool(p.get("allow_unlogged")))
        else:
            raise ValueError(f"Unsupported prisma_dedupe_and_flow action: {act}")
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("status") != "INVALID_PRISMA_FLOW" else 1
    ap.error("Use --stdin-json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

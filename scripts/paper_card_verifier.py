# -*- coding: utf-8 -*-
"""SIRAG Paper Card Deterministic Verifier (S2).

Verifies structured reading cards against page-marked Markdown sources:
every claim must carry page, verbatim quote, and exact printed numbers;
derived numbers are checked with an AST-restricted safe arithmetic evaluator
(no eval()). Generates independent review packets and merges reviewer verdicts
so claims are `accepted` only when both `verified` AND `supported`.

Pure Python 3.9+ standard library (zero third-party dependencies).
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import operator
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

_PAGE_RE = re.compile(r"<!--\s*page\s*:\s*(\d+)\s*-->", re.IGNORECASE)
_NUM_RE = re.compile(r"(?<![A-Za-z0-9_])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?(?![A-Za-z0-9_])")

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_SAFE_FUNCS = {"abs": abs, "round": round}


def norm_text(text: str) -> str:
    s = unicodedata.normalize("NFKC", str(text or ""))
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u2212", "-")
    s = s.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = re.sub(r"-\s*\n\s*", "", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def norm_number(token: str) -> str:
    s = unicodedata.normalize("NFKC", str(token or "")).strip()
    s = s.replace("\u2212", "-").replace(",", "").replace(" ", "")
    return s


def parse_pages(markdown_text: str) -> dict[int, str]:
    matches = list(_PAGE_RE.finditer(markdown_text))
    if not matches:
        return {1: markdown_text} if markdown_text.strip() else {}
    pages: dict[int, str] = {}
    for idx, m in enumerate(matches):
        page_num = int(m.group(1))
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(markdown_text)
        pages[page_num] = markdown_text[start:end]
    return pages


def number_in_page(num_token: str, page_text: str) -> bool:
    target = norm_number(num_token)
    if not target:
        return False
    norm_page = norm_number(page_text)
    if target in norm_page:
        return True
    # Also tolerate trailing zeros mismatch (e.g., 5.0 vs 5)
    t_no_pct = target.rstrip("%")
    try:
        t_val = float(t_no_pct)
    except ValueError:
        return False
    for m in _NUM_RE.finditer(page_text):
        cand = norm_number(m.group(0))
        if target.endswith("%") and not cand.endswith("%"):
            continue
        try:
            if math.isclose(float(cand.rstrip("%")), t_val, rel_tol=1e-9, abs_tol=1e-9):
                return True
        except ValueError:
            continue
    return False


def safe_eval(expr: str) -> float:
    """Safely evaluate simple arithmetic expressions via AST whitelist (no eval)."""
    cleaned = str(expr or "").strip().replace("%", "").replace(",", "")
    if not cleaned or len(cleaned) > 120:
        raise ValueError("Invalid derivation expression length")
    tree = ast.parse(cleaned, mode="eval")

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 12:
                raise ValueError("Exponent out of safe range")
            return float(_BIN_OPS[type(node.op)](left, right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return float(_UNARY_OPS[type(node.op)](_eval(node.operand)))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
            args = [_eval(a) for a in node.args]
            return float(_SAFE_FUNCS[node.func.id](*args))
        raise ValueError(f"Unsupported AST node in derivation: {type(node).__name__}")

    return _eval(tree)


def _extract_numeric_tokens(text: str) -> list[str]:
    return [m.group(0) for m in _NUM_RE.finditer(str(text or ""))]


def entailment_gate(claims: list[dict[str, Any]]) -> dict[str, Any]:
    """Determine which claims require full-text entailment checking.

    Defaults to checkable when flags are omitted to preserve backwards compatibility.
    """
    checkable_ids: list[str] = []
    skipped_ids: list[str] = []
    for c in claims or []:
        cid = str(c.get("id", ""))
        dv = c.get("directly_verifiable", True)
        ua = c.get("unambiguously_attributed", True)
        if dv is True and ua is True:
            checkable_ids.append(cid)
        else:
            skipped_ids.append(cid)
    return {
        "total": len(claims or []),
        "checkable_ids": checkable_ids,
        "skipped_ids": skipped_ids,
        "run_fulltext_check": bool(checkable_ids),
    }


def _check_provenance_fields(
    prov_fields: dict[str, Any],
    default_page: int | None,
    pages: dict[int, str],
) -> tuple[list[str], list[str]]:
    """Validate optional per-field verbatim provenance entries (with row_anchor & boolean asymmetry)."""
    issues: list[str] = []
    ungrounded: list[str] = []
    for fname, meta in prov_fields.items():
        if not isinstance(meta, dict):
            ungrounded.append(str(fname))
            issues.append(f"Provenance field '{fname}' must be an object")
            continue
        bool_val = meta.get("boolean_value")
        target = str(meta.get("target_text", "") or "").strip()
        if bool_val is False and not target:
            # Explicit absence/omission does not require citing an unrelated quote.
            continue
        if bool_val is True and not target:
            ungrounded.append(str(fname))
            issues.append(f"Boolean true field '{fname}' requires verbatim target_text")
            continue
        if not target:
            continue
        pno = meta.get("page", default_page)
        if not isinstance(pno, int) or pno not in pages:
            ungrounded.append(str(fname))
            issues.append(f"Provenance field '{fname}' references missing page {pno}")
            continue
        page_text = pages[pno]
        anchor = str(meta.get("row_anchor", "") or "").strip()
        if anchor:
            norm_anchor = norm_text(anchor)
            norm_target = norm_text(target)
            matched_line = any(
                norm_anchor in norm_text(line) and norm_target in norm_text(line)
                for line in page_text.splitlines()
            )
            if not matched_line:
                if norm_anchor not in norm_text(page_text) or norm_target not in norm_text(page_text):
                    ungrounded.append(str(fname))
                    issues.append(f"Provenance field '{fname}' failed row_anchor/target_text check on page {pno}")
                else:
                    ungrounded.append(str(fname))
                    issues.append(f"Provenance field '{fname}' target_text not co-located with row_anchor on page {pno}")
        elif norm_text(target) not in norm_text(page_text):
            ungrounded.append(str(fname))
            issues.append(f"Provenance field '{fname}' target_text not found verbatim on page {pno}")
    return issues, ungrounded


def _derivation_ok(derived: dict[str, Any], evidence_numbers: set[str]) -> bool:
    val_raw = str(derived.get("value", "")).strip()
    expr = str(derived.get("from", "")).strip()
    if not val_raw or not expr:
        return False
    # Every operand in `from` (except common constants like 100 or 2) should trace to evidence numbers
    expr_nums = [norm_number(t).rstrip("%") for t in _extract_numeric_tokens(expr)]
    ev_plain = {norm_number(t).rstrip("%") for t in evidence_numbers}
    allowed_constants = {"1", "2", "10", "100", "1000", "0"}
    if not expr_nums or not any(n in ev_plain for n in expr_nums):
        return False
    for n in expr_nums:
        if n not in ev_plain and n not in allowed_constants:
            return False
    try:
        expected = float(norm_number(val_raw).rstrip("%"))
        actual = safe_eval(expr)
    except Exception:
        return False
    # Allow rounding tolerance up to 1 decimal place of printed value
    decimals = len(val_raw.rstrip("%").split(".")[1]) if "." in val_raw else 0
    tol = max(1e-6, 0.55 * (10 ** (-decimals)))
    return abs(actual - expected) <= tol


def check_claim(claim_obj: dict[str, Any], pages: dict[int, str], quality_grade: str | None = None) -> dict[str, Any]:
    cid = str(claim_obj.get("id", ""))
    claim_text = str(claim_obj.get("claim", ""))
    evidence_list = claim_obj.get("evidence") or []
    derived_list = claim_obj.get("derived_numbers") or []

    if not isinstance(evidence_list, list) or not evidence_list:
        return {"id": cid, "status": "no-evidence", "issues": ["Claim has no evidence entries"], "check_pdf_warning": quality_grade not in (None, "good")}

    issues: list[str] = []
    status = "verified"
    ev_numbers: set[str] = set()

    for ev in evidence_list:
        page_num = ev.get("page")
        quote = str(ev.get("quote", "")).strip()
        nums = ev.get("numbers") or []
        if not isinstance(page_num, int) or page_num not in pages:
            status = "page-missing"
            issues.append(f"Page {page_num} not found in source")
            continue
        page_text = pages[page_num]
        if not quote or norm_text(quote) not in norm_text(page_text):
            if status == "verified":
                status = "quote-not-found"
            issues.append(f"Quote not found verbatim on page {page_num}")
        for num in nums:
            ev_numbers.add(norm_number(num))
            if not number_in_page(str(num), page_text):
                if status == "verified":
                    status = "number-not-found"
                issues.append(f"Number '{num}' not found on page {page_num}")

    derived_values: set[str] = set()
    for d in derived_list:
        val = norm_number(str(d.get("value", "")))
        if val:
            derived_values.add(val)
            derived_values.add(val.rstrip("%"))
        if not _derivation_ok(d, ev_numbers):
            if status == "verified":
                status = "bad-derivation"
            issues.append(f"Derived value '{d.get('value')}' failed safe arithmetic check from '{d.get('from')}'")

    # Ensure every numeric token stated in claim text is backed by evidence or a verified derivation
    ev_plain = {n.rstrip("%") for n in ev_numbers}
    for tok in _extract_numeric_tokens(claim_text):
        nt = norm_number(tok)
        nt_plain = nt.rstrip("%")
        if nt not in ev_numbers and nt_plain not in ev_plain and nt not in derived_values and nt_plain not in derived_values:
            if status == "verified":
                status = "unsupported-number"
            issues.append(f"Claim mentions number '{tok}' without matching evidence or derived_numbers entry")

    ungrounded_fields: list[str] = []
    prov_fields = claim_obj.get("provenance_fields")
    if isinstance(prov_fields, dict) and prov_fields:
        default_page = evidence_list[0].get("page") if isinstance(evidence_list[0], dict) else None
        p_issues, ungrounded_fields = _check_provenance_fields(prov_fields, default_page, pages)
        if p_issues:
            if status == "verified":
                status = "ungrounded-field"
            issues.extend(p_issues)

    return {
        "id": cid,
        "status": status,
        "issues": issues,
        "ungrounded_fields": ungrounded_fields,
        "check_pdf_warning": quality_grade not in (None, "good"),
    }


def verify_paper_card(
    card: dict[str, Any],
    source_markdown: str,
    *,
    quality_grade: str | None = "good",
    reviewer_verdicts: dict[str, dict[str, Any]] | None = None,
    doc_count: int = 1,
    max_repair_rounds: int = 2,
) -> dict[str, Any]:
    pages = parse_pages(source_markdown)
    claims = card.get("claims") or []
    gate = entailment_gate(claims)
    results = []
    accepted_count = 0
    verified_count = 0
    ungrounded_field_counts: dict[str, int] = {}

    for c in claims:
        r = check_claim(c, pages, quality_grade=quality_grade)
        if r["status"] == "verified":
            verified_count += 1
        for uf in r.get("ungrounded_fields") or []:
            ungrounded_field_counts[uf] = ungrounded_field_counts.get(uf, 0) + 1
        verdict_obj = (reviewer_verdicts or {}).get(r["id"])
        verdict = verdict_obj.get("verdict") if isinstance(verdict_obj, dict) else None
        r["review_verdict"] = verdict or "PENDING_INDEPENDENT_REVIEW"
        r["review_reason"] = verdict_obj.get("reason") if isinstance(verdict_obj, dict) else None
        r["accepted"] = (r["status"] == "verified" and verdict == "supported")
        if r["accepted"]:
            accepted_count += 1
        results.append(r)

    all_verified = bool(claims) and verified_count == len(claims)
    all_accepted = bool(claims) and accepted_count == len(claims)
    overall = "ACCEPTED" if all_accepted else ("VERIFIED_AWAITING_REVIEW" if all_verified and not reviewer_verdicts else "NEEDS_REVISION")
    rejected_records = len(claims) - verified_count
    scaling_note = "LIGHTWEIGHT_PASS_RECOMMENDED" if (doc_count > 10 or len(pages) > 100) else "FULL_VERIFICATION"
    return {
        "schema_version": "1.0",
        "paper": card.get("paper"),
        "title": card.get("title"),
        "quality_grade": quality_grade,
        "pages_indexed": len(pages),
        "claims_total": len(claims),
        "checkable_claims_count": len(gate["checkable_ids"]),
        "run_fulltext_check": gate["run_fulltext_check"],
        "verified_count": verified_count,
        "rejected_records": rejected_records,
        "ungrounded_field_counts": ungrounded_field_counts,
        "accepted_count": accepted_count,
        "max_repair_rounds": max_repair_rounds,
        "scaling_note": scaling_note,
        "status": overall,
        "results": results,
    }


def build_review_packet(card: dict[str, Any], source_markdown: str) -> str:
    pages = parse_pages(source_markdown)
    lines = [f"# Independent Paper Card Review Packet: {card.get('title') or card.get('paper')}", ""]
    lines.append("Return JSON mapping each claim `id` to `{\"verdict\": \"supported|misattributed|overstated|unclear\", \"reason\": \"...\"}`.")
    lines.append("")
    for c in card.get("claims") or []:
        lines.append(f"## Claim `{c.get('id')}` ({c.get('kind', 'result')})")
        lines.append(f"- **Claim:** {c.get('claim')}")
        for ev in c.get("evidence") or []:
            pno = ev.get("page")
            lines.append(f"- **Page {pno} Quote:** `{ev.get('quote')}` | Numbers: {ev.get('numbers', [])}")
            ctx = (pages.get(pno) or "")[:500].replace("\n", " ")
            lines.append(f"  - *Context excerpt:* {ctx}")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG Paper Card Deterministic Verifier")
    ap.add_argument("card", nargs="?", help="Path to paper card JSON")
    ap.add_argument("--source", help="Path to page-marked Markdown file")
    ap.add_argument("--review", help="Optional JSON file of independent reviewer verdicts")
    ap.add_argument("--review-packet", help="Write independent review packet Markdown to path")
    ap.add_argument("--stdin-json", action="store_true", help="Read payload JSON from stdin")
    ap.add_argument("--template", action="store_true", help="Print a starter card JSON template")
    args = ap.parse_args(argv)

    if args.template:
        tpl = {
            "paper": "example.md",
            "title": "Example study title",
            "claims": [
                {
                    "id": "c1",
                    "kind": "result",
                    "claim": "Mean air temperature increased from 26.1 to 27.4 degC.",
                    "evidence": [{"page": 1, "quote": "increased from 26.1 to 27.4 degC", "numbers": ["26.1", "27.4"]}],
                    "derived_numbers": [{"value": "1.3", "from": "27.4 - 26.1"}],
                }
            ],
        }
        print(json.dumps(tpl, ensure_ascii=False, indent=2))
        return 0

    if args.stdin_json:
        payload = json.loads(sys.stdin.read() or "{}")
        card = payload.get("card") or {}
        src_md = str(payload.get("source_markdown") or "")
        if not src_md and payload.get("source_path"):
            src_md = Path(payload["source_path"]).read_text(encoding="utf-8")
        verdicts = payload.get("reviewer_verdicts")
        grade = payload.get("quality_grade", "good")
        doc_count = int(payload.get("doc_count", 1))
        max_repair_rounds = int(payload.get("max_repair_rounds", 2))
        out = verify_paper_card(
            card,
            src_md,
            quality_grade=grade,
            reviewer_verdicts=verdicts,
            doc_count=doc_count,
            max_repair_rounds=max_repair_rounds,
        )
        if payload.get("include_review_packet"):
            out["review_packet_markdown"] = build_review_packet(card, src_md)
        print(json.dumps(out, ensure_ascii=False))
        return 0

    if not args.card or not args.source:
        ap.error("Provide card JSON and --source Markdown, or use --stdin-json / --template")
    card = json.loads(Path(args.card).read_text(encoding="utf-8"))
    src_md = Path(args.source).read_text(encoding="utf-8")
    verdicts = json.loads(Path(args.review).read_text(encoding="utf-8")) if args.review else None
    if args.review_packet:
        Path(args.review_packet).write_text(build_review_packet(card, src_md), encoding="utf-8")
    res = verify_paper_card(card, src_md, reviewer_verdicts=verdicts)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["status"] in ("ACCEPTED", "VERIFIED_AWAITING_REVIEW") else 1


if __name__ == "__main__":
    raise SystemExit(main())

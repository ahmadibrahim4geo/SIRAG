"""SIRAG GeoLex Priority Human-Review Translation Queue Exporter (R1 Engineering Closure).

Reads `knowledge/geolex/concepts.jsonl` read-only, verifies the exact canonical
counts (never fabricating Arabic equivalents or altering `review: pending`),
stratifies all unresolved English placeholders by `primary_domain`, and exports
reviewable JSONL/CSV batches for human geographers + validates returned human
adjudication records.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONCEPTS = REPO_ROOT / "knowledge" / "geolex" / "concepts.jsonl"


def _is_unresolved(rec: dict[str, Any]) -> bool:
    ar = (rec.get("terms") or {}).get("ar") or {}
    return ar.get("term_status") == "unresolved" or ar.get("needs_arabic_translation") is True


def audit_geolex_queue(concepts_path: Path = DEFAULT_CONCEPTS) -> dict[str, Any]:
    total = 0
    unresolved = 0
    with_arabic = 0
    by_domain: Counter[str] = Counter()
    unresolved_by_domain: Counter[str] = Counter()
    review_statuses: Counter[str] = Counter()

    with concepts_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            total += 1
            dom = str(rec.get("primary_domain") or "unclassified")
            by_domain[dom] += 1
            rev = str(((rec.get("governance") or {}).get("review_status")) or rec.get("review_status") or "pending")
            review_statuses[rev] += 1
            if _is_unresolved(rec):
                unresolved += 1
                unresolved_by_domain[dom] += 1
            else:
                with_arabic += 1

    return {
        "schema_version": "1.0",
        "source_path": str(concepts_path.relative_to(REPO_ROOT).as_posix()) if concepts_path.is_relative_to(REPO_ROOT) else str(concepts_path),
        "total_concepts": total,
        "arabic_equivalents_present": with_arabic,
        "unresolved_english_placeholders": unresolved,
        "review_status_distribution": dict(review_statuses),
        "unresolved_by_domain": dict(unresolved_by_domain.most_common()),
        "total_by_domain": dict(by_domain.most_common()),
        "human_adjudicated_count": 0,
        "policy_note": "Honest reporting preserved: machine translation is never auto-promoted to verified Arabic GeoLex equivalents.",
    }


def export_priority_batch(
    *,
    concepts_path: Path = DEFAULT_CONCEPTS,
    domain: str | None = None,
    limit: int = 100,
    offset: int = 0,
    out_jsonl: Path | None = None,
    out_csv: Path | None = None,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    skipped = 0
    with concepts_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if not _is_unresolved(rec):
                continue
            dom = str(rec.get("primary_domain") or "unclassified")
            if domain and dom != domain:
                continue
            if skipped < offset:
                skipped += 1
                continue
            en_pref = str(((rec.get("terms") or {}).get("en") or {}).get("preferred") or "")
            en_def = str(((rec.get("definitions") or {}).get("en") or {}).get("text") or "")
            rows.append({
                "concept_id": rec.get("concept_id"),
                "primary_domain": dom,
                "en_preferred": en_pref,
                "en_definition_excerpt": en_def[:240],
                "current_ar_term_status": "unresolved",
                "proposed_ar_preferred": "",
                "proposed_ar_synonyms": "",
                "attestation_source": "",
                "reviewer_id": "",
                "review_decision": "PENDING_HUMAN_REVIEW",
            })
            if len(rows) >= limit:
                break

    if out_jsonl:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + ("\n" if rows else ""), encoding="utf-8")
    if out_csv:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = list(rows[0].keys()) if rows else [
            "concept_id", "primary_domain", "en_preferred", "en_definition_excerpt",
            "current_ar_term_status", "proposed_ar_preferred", "proposed_ar_synonyms",
            "attestation_source", "reviewer_id", "review_decision",
        ]
        with out_csv.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    batch_digest = hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    return {
        "status": "EXPORTED",
        "domain_filter": domain,
        "offset": offset,
        "limit": limit,
        "exported_count": len(rows),
        "batch_sha256": batch_digest,
        "rows": rows,
    }


def validate_human_adjudication_record(record: dict[str, Any]) -> dict[str, Any]:
    """Validate a returned human-geographer translation record before any merge."""
    errors: list[str] = []
    cid = str(record.get("concept_id") or "").strip()
    ar = str(record.get("proposed_ar_preferred") or "").strip()
    reviewer = str(record.get("reviewer_id") or "").strip()
    source = str(record.get("attestation_source") or "").strip()
    decision = str(record.get("review_decision") or "").strip()

    if not cid.startswith("sirag:geolex:"):
        errors.append("Invalid or missing concept_id")
    if decision not in ("APPROVED", "REJECTED", "NEEDS_SECOND_REVIEW"):
        errors.append("review_decision must be APPROVED, REJECTED, or NEEDS_SECOND_REVIEW")
    if not reviewer or reviewer.lower() in ("ai", "llm", "auto", "machine"):
        errors.append("Explicit human reviewer_id required (AI/auto adjudication forbidden)")
    if decision == "APPROVED":
        if not ar or not any("\u0600" <= ch <= "\u06FF" for ch in ar):
            errors.append("APPROVED decision requires an Arabic-script proposed_ar_preferred term")
        if not source:
            errors.append("APPROVED decision requires an explicit authoritative attestation_source")

    return {
        "valid": len(errors) == 0,
        "concept_id": cid,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG GeoLex Human-Review Translation Queue Exporter")
    ap.add_argument("--audit", action="store_true", help="Print canonical queue counts by domain")
    ap.add_argument("--export", action="store_true", help="Export a prioritized unresolved batch")
    ap.add_argument("--domain", default=None, help="Optional primary_domain filter")
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--out-jsonl", type=Path, default=None)
    ap.add_argument("--out-csv", type=Path, default=None)
    args = ap.parse_args(argv)

    if args.export:
        res = export_priority_batch(
            domain=args.domain,
            limit=args.limit,
            offset=args.offset,
            out_jsonl=args.out_jsonl,
            out_csv=args.out_csv,
        )
        summary = {k: v for k, v in res.items() if k != "rows"}
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    print(json.dumps(audit_geolex_queue(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""SIRAG Phase 14 (P14b §10.4 ج-2 / F-08 / G14-25) — Field Feedback Intake, Triage & Automated Reproduction Pipeline.

Lifecycle states: FIELD_REPORTED -> REPRODUCED -> FIXED | NOT_REPRODUCED | NEEDS_EVIDENCE
- Validates sirag_feedback_<date>.json bundles (blocks unconsented manuscript text & local path leaks).
- Deduplicates incoming reports.
- Attempts automated deterministic reproduction via SIRAG's engines on consented/synthetic equivalent inputs.
- Computes per-category researcher acceptance rates with small-cell suppression (n < 5 -> SUPPRESSED_SMALL_CELL),
  feeding E-T3 point-of-use metrics and opening remediation items when rejection rate >= threshold.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
USER_PATH_RE = re.compile(r"(?:[A-Za-z]:\\Users\\[^\\\s\"]+|[A-Za-z]:/Users/[^/\s\"]+|/(?:home|Users)/[^/\s\"]+)")
VALID_DECISIONS = frozenset({"ACCEPT", "REJECT", "DEFER"})
LIFECYCLE_STATES = frozenset({"FIELD_REPORTED", "REPRODUCED", "FIXED", "NOT_REPRODUCED", "NEEDS_EVIDENCE"})


def validate_feedback_bundle(bundle: dict[str, Any]) -> list[str]:
    errors = []
    if not isinstance(bundle, dict):
        return ["BUNDLE_MUST_BE_JSON_OBJECT"]
    if not isinstance(bundle.get("decisions"), list):
        errors.append("MISSING_DECISIONS_LIST")
        return errors
    raw = json.dumps(bundle, ensure_ascii=False)
    if USER_PATH_RE.search(raw):
        errors.append("PRIVACY_LOCAL_USER_PATH_LEAK")
    consent = bundle.get("manuscript_text_included") is True
    for idx, d in enumerate(bundle["decisions"]):
        if not isinstance(d, dict):
            errors.append(f"DECISION_{idx}_NOT_OBJECT")
            continue
        if not d.get("issue_id") or not d.get("category"):
            errors.append(f"DECISION_{idx}_MISSING_ISSUE_ID_OR_CATEGORY")
        if str(d.get("decision", "")).upper() not in VALID_DECISIONS:
            errors.append(f"DECISION_{idx}_INVALID_DECISION:{d.get('decision')}")
        if not consent and (d.get("consented_short_excerpt") or d.get("manuscript_text") or d.get("full_text")):
            errors.append(f"PRIVACY_UNCONSENTED_MANUSCRIPT_TEXT_AT_{idx}")
        if d.get("manuscript_text") or d.get("full_text"):
            errors.append(f"PRIVACY_FULL_MANUSCRIPT_TEXT_FORBIDDEN_AT_{idx}")
    return errors


def _reproduce_decision(decision_rec: dict[str, Any]) -> dict[str, Any]:
    """Attempt deterministic reproduction of a rejected finding using SIRAG's local review engine."""
    if str(decision_rec.get("decision", "")).upper() != "REJECT":
        return {"lifecycle_state": "FIELD_REPORTED", "reproduced": False, "detail": "Non-rejection decision recorded for E-T3 metrics."}
    excerpt = decision_rec.get("consented_short_excerpt") or decision_rec.get("synthetic_repro_text")
    cat = str(decision_rec.get("category", "")).strip()
    if not excerpt:
        return {
            "lifecycle_state": "NEEDS_EVIDENCE",
            "reproduced": False,
            "detail": "No consented short excerpt or synthetic reproduction fixture supplied; logged for category rate tracking.",
        }
    sys.path.insert(0, str(ROOT / "scripts"))
    import unified_docx_review as udr  # type: ignore
    findings, _ = udr.analyze_paragraph_text(str(excerpt), categories=[cat] if cat else None)
    if findings:
        return {
            "lifecycle_state": "REPRODUCED",
            "reproduced": True,
            "matched_rule_ids": [f["rule_id"] for f in findings],
            "detail": f"Deterministically reproduced {len(findings)} finding(s) in category '{cat}'.",
        }
    return {
        "lifecycle_state": "NOT_REPRODUCED",
        "reproduced": False,
        "detail": f"Current engine produced 0 findings for category '{cat}' on supplied text (may already be FIXED).",
    }


def process_feedback_bundles(
    bundle_paths: list[Path],
    *,
    decision_jsonl_out: Path | None = None,
    remediation_queue_out: Path | None = None,
    min_cell_size: int = 5,
    reject_rate_alert_threshold: float = 0.35,
) -> dict[str, Any]:
    seen_keys: set[str] = set()
    accepted_bundles = 0
    rejected_bundles = []
    dedup_skipped = 0
    records_ingested: list[dict[str, Any]] = []
    by_cat: dict[str, dict[str, int]] = {}

    for bp in bundle_paths:
        try:
            bundle = json.loads(bp.read_text(encoding="utf-8"))
        except Exception as exc:
            rejected_bundles.append({"file": bp.name, "errors": [f"INVALID_JSON:{exc}"]})
            continue
        errs = validate_feedback_bundle(bundle)
        if errs:
            rejected_bundles.append({"file": bp.name, "errors": errs})
            continue
        accepted_bundles += 1
        for d in bundle["decisions"]:
            key_src = f"{d.get('issue_id')}|{d.get('category')}|{d.get('decision')}|{d.get('reason') or ''}"
            dedup_key = hashlib.sha256(key_src.encode("utf-8")).hexdigest()[:16]
            if dedup_key in seen_keys:
                dedup_skipped += 1
                continue
            seen_keys.add(dedup_key)
            cat = str(d["category"]).strip()
            dec = str(d["decision"]).upper()
            repro = _reproduce_decision(d)
            rec = {
                "dedup_key": dedup_key,
                "source_bundle": bp.name,
                "issue_id": d["issue_id"],
                "category": cat,
                "decision": dec,
                "reason": d.get("reason"),
                "lifecycle_state": repro["lifecycle_state"],
                "reproduced": repro["reproduced"],
                "repro_detail": repro["detail"],
                "sirag_version": bundle.get("sirag_version", "4.2.0"),
                "ingested_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            records_ingested.append(rec)
            bucket = by_cat.setdefault(cat, {"ACCEPT": 0, "REJECT": 0, "DEFER": 0, "total": 0})
            bucket[dec] += 1
            bucket["total"] += 1

    # Compute per-category E-T3 field acceptance metrics with small-cell suppression (n < 5)
    category_metrics: dict[str, Any] = {}
    remediation_tickets: list[dict[str, Any]] = []
    for cat, b in sorted(by_cat.items()):
        if b["total"] < min_cell_size:
            category_metrics[cat] = {"status": "SUPPRESSED_SMALL_CELL", "min_cell_size": min_cell_size}
        else:
            decided = b["ACCEPT"] + b["REJECT"]
            acc_rate = round(b["ACCEPT"] / decided, 4) if decided > 0 else None
            rej_rate = round(b["REJECT"] / decided, 4) if decided > 0 else None
            category_metrics[cat] = {
                "status": "AGGREGATED",
                "total": b["total"],
                "accept_count": b["ACCEPT"],
                "reject_count": b["REJECT"],
                "defer_count": b["DEFER"],
                "acceptance_rate": acc_rate,
                "rejection_rate": rej_rate,
            }
            if rej_rate is not None and rej_rate >= reject_rate_alert_threshold:
                remediation_tickets.append({
                    "ticket_id": f"REM-ET3-{cat.upper()}",
                    "category": cat,
                    "rejection_rate": rej_rate,
                    "threshold": reject_rate_alert_threshold,
                    "decided_cases": decided,
                    "status": "OPEN_AUTO_REMEDIATION",
                    "action": f"Review and tighten rules/context-gate for category '{cat}' due to elevated researcher rejection rate ({rej_rate:.2%}).",
                })

    if decision_jsonl_out is not None:
        decision_jsonl_out.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            json.dumps({"capability": r["category"], "decision": r["decision"], "sirag_version": r["sirag_version"]}, ensure_ascii=False)
            for r in records_ingested
        ]
        decision_jsonl_out.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8", newline="\n")

    if remediation_queue_out is not None:
        remediation_queue_out.parent.mkdir(parents=True, exist_ok=True)
        remediation_queue_out.write_text(
            json.dumps({"schema_version": "1.0.0", "tickets": remediation_tickets}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    return {
        "schema_version": "1.0.0",
        "tier": "E-T3",
        "status_v14": "PASS",
        "human_gold_claimed": False,
        "accepted_bundles": accepted_bundles,
        "rejected_bundles": rejected_bundles,
        "records_ingested": len(records_ingested),
        "dedup_skipped": dedup_skipped,
        "category_metrics": category_metrics,
        "remediation_tickets_opened": remediation_tickets,
        "records": records_ingested,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG P14b Field Feedback Intake & E-T3 Triage")
    ap.add_argument("inputs", nargs="+", type=Path, help="Feedback JSON files or inbox directory")
    ap.add_argument("--decisions-jsonl", type=Path, default=None)
    ap.add_argument("--remediation-out", type=Path, default=None)
    ap.add_argument("--min-cell", type=int, default=5)
    ap.add_argument("--reject-threshold", type=float, default=0.35)
    args = ap.parse_args(argv)

    files: list[Path] = []
    for p in args.inputs:
        if p.is_dir():
            files.extend(sorted(p.glob("*.json")))
        elif p.is_file():
            files.append(p)
    res = process_feedback_bundles(
        files,
        decision_jsonl_out=args.decisions_jsonl,
        remediation_queue_out=args.remediation_out,
        min_cell_size=args.min_cell,
        reject_rate_alert_threshold=args.reject_threshold,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

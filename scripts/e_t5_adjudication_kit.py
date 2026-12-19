"""SIRAG E-T5 Human Gold Adjudication Kit (R4/R7 Starter Infrastructure).

Validates blinded dual-rater human adjudication packets and computes exact
inter-rater agreement (observed agreement, Cohen's kappa, PABAK). Strictly
rejects AI/LLM rater IDs and reports `verified_human_gold_records = 0` when no
signed human batches are supplied.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = REPO_ROOT / "benchmarks" / "manifests" / "e_t5_human_gold_protocol.json"
DISALLOWED_RATER_TOKENS = {"ai", "llm", "gpt", "claude", "gemini", "auto", "synthetic", "bot"}


def _is_human_rater_id(rater_id: str) -> bool:
    clean = rater_id.strip().lower()
    if len(clean) < 3:
        return False
    tokens = {tok for tok in clean.replace("-", "_").split("_") if tok}
    return not (tokens & DISALLOWED_RATER_TOKENS)


def evaluate_adjudication_batch(records: list[dict[str, Any]]) -> dict[str, Any]:
    if not records:
        return {
            "status": "NO_HUMAN_RECORDS_SUPPLIED",
            "verified_human_gold_records": 0,
            "invalid_records": [],
            "observed_agreement": None,
            "cohens_kappa": None,
            "pabak": None,
        }

    valid: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    for idx, rec in enumerate(records):
        errs: list[str] = []
        ra = str(rec.get("rater_a_id") or "")
        rb = str(rec.get("rater_b_id") or "")
        la = rec.get("rater_a_label")
        lb = rec.get("rater_b_label")
        if not _is_human_rater_id(ra) or not _is_human_rater_id(rb):
            errs.append("Non-human or missing rater_id")
        if ra.strip().lower() == rb.strip().lower():
            errs.append("Independent dual raters required (rater_a_id == rater_b_id)")
        if la is None or lb is None:
            errs.append("Both rater_a_label and rater_b_label required")
        if la != lb and not _is_human_rater_id(str(rec.get("adjudicator_id") or "")):
            errs.append("Disagreement requires explicit human adjudicator_id")
        if errs:
            invalid.append({"index": idx, "item_id": rec.get("item_id"), "errors": errs})
        else:
            valid.append(rec)

    if not valid:
        return {
            "status": "REJECTED_INVALID_BATCH",
            "verified_human_gold_records": 0,
            "invalid_records": invalid,
            "observed_agreement": None,
            "cohens_kappa": None,
            "pabak": None,
        }

    n = len(valid)
    agree = sum(1 for r in valid if r["rater_a_label"] == r["rater_b_label"])
    po = agree / n
    ca = Counter(r["rater_a_label"] for r in valid)
    cb = Counter(r["rater_b_label"] for r in valid)
    labels = set(ca.keys()) | set(cb.keys())
    pe = sum((ca[k] / n) * (cb[k] / n) for k in labels)
    kappa = 1.0 if pe == 1.0 else round((po - pe) / (1.0 - pe), 4)
    pabak = round(2.0 * po - 1.0, 4)

    return {
        "status": "PASS" if not invalid else "PARTIAL",
        "verified_human_gold_records": len(valid),
        "invalid_records": invalid,
        "observed_agreement": round(po, 4),
        "cohens_kappa": kappa,
        "pabak": pabak,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG E-T5 Human Gold Adjudication Kit")
    ap.add_argument("--protocol", action="store_true", help="Print the E-T5 protocol manifest")
    ap.add_argument("--evaluate-json", type=Path, default=None, help="Evaluate a JSON list of human adjudication records")
    args = ap.parse_args(argv)
    if args.evaluate_json:
        recs = json.loads(args.evaluate_json.read_text(encoding="utf-8"))
        print(json.dumps(evaluate_adjudication_batch(recs), ensure_ascii=False, indent=2))
        return 0
    print(PROTOCOL_PATH.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

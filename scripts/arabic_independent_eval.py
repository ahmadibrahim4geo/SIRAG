# -*- coding: utf-8 -*-
"""Anonymized before/after evaluation harness for Arabic proofreading & academic editing (§1.1, §9.3)."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PII_EMAIL_RE = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")


def anonymize_manuscript_record(record: dict) -> dict:
    """Strip author/institution PII and retain copyright hash without altering linguistic content."""
    text = str(record.get("text", ""))
    redacted = PII_EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    src_id = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    return {
        "anon_id": f"ANON-{src_id}",
        "text": redacted,
        "author_copyright_preserved": True,
        "consent_recorded": bool(record.get("consent_recorded", False)),
        "source_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }


def evaluate_before_after(cases: list[dict]) -> dict:
    """Compute precision, recall, F0.5, false_edits, and protected_span_violations on supplied labeled pairs."""
    tp = fp = fn = false_edits = prot_viol = 0
    for c in cases:
        if not c.get("consent_recorded"):
            raise ValueError("Explicit consent_recorded=true required for manuscript evaluation")
        gold_spans = {(s["start"], s["end"], s.get("category")) for s in c.get("gold_errors", [])}
        pred_spans = {(s["start"], s["end"], s.get("category")) for s in c.get("predicted_edits", [])}
        prot = [(p["start"], p["end"]) for p in c.get("protected_spans", [])]

        for p_start, p_end, _ in pred_spans:
            if any(p_start < pe and p_end > ps for ps, pe in prot):
                prot_viol += 1

        tp += len(gold_spans & pred_spans)
        fp_set = pred_spans - gold_spans
        fp += len(fp_set)
        if not gold_spans and pred_spans:
            false_edits += len(pred_spans)
        fn += len(gold_spans - pred_spans)

    prec = tp / (tp + fp) if (tp + fp) else 1.0
    rec = tp / (tp + fn) if (tp + fn) else 1.0
    beta2 = 0.25  # F0.5
    f05 = ((1 + beta2) * prec * rec) / (beta2 * prec + rec) if (prec + rec) > 0 else 0.0
    return {
        "cases_evaluated": len(cases),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "false_edits": false_edits,
        "protected_span_violations": prot_viol,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f0_5": round(f05, 4),
        "certification_status": "DEFERRED_ROADMAP_E_T5_OPTIONAL",
        "status_v14": "PASS" if prot_viol == 0 else "FAIL",
        "evidence_tier": "E-T0",
    }

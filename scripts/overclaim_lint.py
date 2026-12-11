"""SIRAG P13 / AUD-12 — Overclaim Lint & Critical Governance Gate (addendum §7-G7).

1. Markdown warning scan: flags absolute completion/certainty claims without an evidence pointer
   on the same line (warning mode by default; --strict exits 1).
2. Critical governance integrity checks (--strict-critical):
   - Rejects AI/SILVER promotion to HUMAN_GOLD / INDEPENDENT_HUMAN_REVIEWED / EXPERT_REVIEWED
     when human_reviewed is false or actor is AI.
   - Rejects unredacted local user home paths (C:\\Users\\..., /home/..., /Users/...) in receipt JSONs.
   - Provides validate_claim_evidence_record() & validate_score_record() helpers tested by CI.

Usage: python overclaim_lint.py execution reports [--strict] [--strict-critical] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ABSOLUTE = [
    r"بالكامل", r"نهائيًا", r"نهائيا", r"تمامًا", r"مضمون", r"يضمن", r"لا يمكن أن يفشل",
    r"يُغلق\s+(?:الخطر|البند)?\s*(?:نهائيًا|بالكامل)", r"\b100\s?%", r"\bfully\b", r"\bguarantee[sd]?\b",
    r"\bcompletely\b", r"\bzero risk\b", r"\bfully (?:verified|closed)\b",
]
EVIDENCE = re.compile(
    r"(receipt[\w.-]*\.json|test-results|CI\s*\d{6,}|Run\s*`?\d{6,}|#L\d+|\.jsonl?\b|sha256|evidence_locator|\d+/\d+\s*PASS)",
    re.IGNORECASE,
)
PATTERN = re.compile("|".join(ABSOLUTE), re.IGNORECASE)
NEGATION = re.compile(r"(?:(?:لا|ليس|ولا|غير|not|never)\s+\S*\s*$|do\s+not\s+[^.;:]{0,40}$)", re.IGNORECASE)

USER_PATH_LEAK_RE = re.compile(r"(?:[A-Za-z]:\\\\Users\\\\[^\\\s\"]+|[A-Za-z]:/Users/[^/\s\"]+|/(?:home|Users)/[^/\s\"]+)")
HUMAN_ONLY_TIERS = {"HUMAN_GOLD", "INDEPENDENT_HUMAN_REVIEWED", "EXPERT_REVIEWED"}

STATUS_V14_ALLOWED = frozenset({
    "PASS",
    "PARTIAL",
    "FAIL",
    "NOT_RUN",
    "BLOCKED_EXTERNAL",
    "DEFERRED_ROADMAP",
    "NOT_APPLICABLE",
    "SUPERSEDED",
})

# P14 §10.4 (ج-4): owner_burden critical rule — reject requesting human reviewers/specialists from owner
# or writing BLOCKED_HUMAN as an active current status.
OWNER_BURDEN_PATTERNS = [
    re.compile(r"(?:يُطلب|يطلب|مطلوب|يرجى|ينبغي|يجب)\s+(?:من\s+المالك\s+)?(?:إحضار|توفير|تعيين|استقدام)\s+(?:مراجع(?:ين)?|محك[ّ]?م(?:ين)?|متخصص(?:ين)?|خبراء)", re.IGNORECASE),
    re.compile(r"(?:ينتظر|مقفول\s+على|معلق\s+على)\s+(?:المراجع\s+البشري|مراجعة\s+بشرية|اعتماد\s+بشري|تحكيم\s+بشري)", re.IGNORECASE),
    re.compile(r"(?:requires?|awaiting|blocked\s+on)\s+(?:the\s+owner\s+to\s+(?:recruit|provide|supply|bring)\s+)?(?:independent\s+)?human\s+(?:reviewers?|specialists?|sign-?off|approval)\s+(?:from\s+owner|before\s+release)", re.IGNORECASE),
    re.compile(r"\bowner\s+must\s+(?:recruit|provide|obtain|arrange)\s+(?:human|expert|specialist)\s+review", re.IGNORECASE),
]
OWNER_BURDEN_NEGATION = re.compile(
    r"(?:لا\s+(?:يطلب|يُطلب|يشترط|يُشترط|توجد|يوجد|تنتظر|ينتظر)|دون\s+(?:مطالبة|اشتراط|طلب|أي)|بلا\s+|صفر\s+|إلغاء\s+|أُلغي|تاريخي|historical|legacy|never|not|no\s+longer|zero|eliminat|forbid|reject|منع|يُمنع|يحظر)",
    re.IGNORECASE,
)
HISTORICAL_EXEC_PHASES = frozenset({f"P{i:02d}" for i in range(1, 14)})


def validate_owner_burden_text(text: str, *, allow_historical_blocked_human: bool = False) -> list[str]:
    """Validate markdown/report text against P14 §10.4 ج-4 owner_burden critical rule."""
    errs: list[str] = []
    in_code = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if OWNER_BURDEN_NEGATION.search(line):
            continue
        for pat in OWNER_BURDEN_PATTERNS:
            m = pat.search(line)
            if m:
                errs.append(f"line {n}: OWNER_BURDEN_HUMAN_REQUEST: {m.group(0)}")
        if not allow_historical_blocked_human and re.search(r"\bBLOCKED_HUMAN\b", line):
            errs.append(f"line {n}: OWNER_BURDEN_ACTIVE_BLOCKED_HUMAN: {line.strip()[:140]}")
    return errs


def scan_owner_burden(paths: list[Path]) -> list[dict]:
    """Scan active P14+ markdown/JSON and CONSOLIDATED_BLOCKERS_MASTER.json for owner_burden & status_v14 violations."""
    criticals: list[dict] = []
    for root in paths:
        md_files = [root] if (root.is_file() and root.suffix == ".md") else sorted(root.rglob("*.md"))
        for mf in md_files:
            parts = set(mf.parts)
            is_historical_phase = bool(parts & HISTORICAL_EXEC_PHASES)
            # Legacy P01..P13 archives are preserved intact; enforce strictly on P14+ and active reports.
            if is_historical_phase:
                continue
            is_reports_legacy = "reports" in parts and not mf.name.startswith("P14")
            text = mf.read_text(encoding="utf-8", errors="replace")
            for err in validate_owner_burden_text(text, allow_historical_blocked_human=is_reports_legacy):
                criticals.append({"file": str(mf), "code": "OWNER_BURDEN_VIOLATION", "detail": err})

        json_files = [root] if (root.is_file() and root.suffix == ".json") else sorted(root.rglob("*.json"))
        for jf in json_files:
            parts = set(jf.parts)
            is_p14 = "P14" in parts
            is_blockers_master = jf.name == "CONSOLIDATED_BLOCKERS_MASTER.json"
            if not (is_p14 or is_blockers_master):
                # Still check any status_v14 key wherever present
                raw = jf.read_text(encoding="utf-8", errors="replace")
                if '"status_v14"' not in raw:
                    continue
            else:
                raw = jf.read_text(encoding="utf-8", errors="replace")
            try:
                data = json.loads(raw)
            except Exception as exc:
                if is_p14 or is_blockers_master:
                    criticals.append({"file": str(jf), "code": "INVALID_RECEIPT_JSON", "detail": str(exc)})
                continue

            if is_blockers_master and isinstance(data, dict):
                hb_count = (data.get("counts") or {}).get("human_review_blockers")
                if isinstance(hb_count, int) and hb_count > 0:
                    criticals.append({
                        "file": str(jf),
                        "code": "OWNER_BURDEN_BLOCKED_HUMAN",
                        "detail": f"CONSOLIDATED_BLOCKERS_MASTER.json counts.human_review_blockers={hb_count} (must be 0 per P14 §10.4 ج-1)",
                    })
                for idx, item in enumerate(data.get("human_review_blockers") or []):
                    if isinstance(item, dict) and item.get("status") == "BLOCKED_HUMAN":
                        criticals.append({
                            "file": str(jf),
                            "code": "OWNER_BURDEN_BLOCKED_HUMAN",
                            "detail": f"human_review_blockers[{idx}] still has active BLOCKED_HUMAN",
                        })

            def walk(obj, loc="$"):
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        cur = f"{loc}.{k}"
                        if k == "status_v14":
                            if not isinstance(v, str) or v not in STATUS_V14_ALLOWED:
                                criticals.append({
                                    "file": str(jf),
                                    "code": "INVALID_STATUS_V14",
                                    "detail": f"{cur}={v!r} not in canonical 8-value status_v14 dictionary",
                                })
                        if is_p14 and k in ("status", "status_v14") and v == "BLOCKED_HUMAN":
                            criticals.append({
                                "file": str(jf),
                                "code": "OWNER_BURDEN_BLOCKED_HUMAN",
                                "detail": f"Active BLOCKED_HUMAN forbidden in P14 artifact at {cur}",
                            })
                        walk(v, cur)
                elif isinstance(obj, list):
                    for i, x in enumerate(obj):
                        walk(x, f"{loc}[{i}]")

            walk(data)
    return criticals


def validate_claim_evidence_record(record: dict) -> list[str]:
    """Reject citation/claim records missing locator or promoting AI_CRITIC_REVIEWED to Human Gold."""
    errs = []
    tier = str(record.get("tier") or record.get("evidence_tier") or "").upper()
    actor_kind = str((record.get("actor") or {}).get("kind") or "").lower()
    human_rev = record.get("human_reviewed")
    if tier in HUMAN_ONLY_TIERS and (human_rev is not True or actor_kind == "ai"):
        errs.append(f"FORBIDDEN_HUMAN_GOLD_PROMOTION: tier={tier} with human_reviewed={human_rev!r}, actor={actor_kind!r}")
    if record.get("claim_id") and not (record.get("locator") or record.get("evidence_locator")):
        errs.append(f"MISSING_CITATION_LOCATOR: claim_id={record.get('claim_id')}")
    if record.get("claim_supported") is True and not (record.get("evidence_excerpt") or record.get("evidence_locator") or record.get("locator")):
        errs.append("UNSUPPORTED_CLAIM_WITHOUT_EVIDENCE")
    return errs


def validate_score_record(record: dict) -> list[str]:
    """Reject metric score claims that omit denominator or input sample size."""
    errs = []
    if "score" in record or "precision" in record or "accuracy" in record:
        has_denom = any(k in record and record[k] is not None for k in ("denominator", "n", "total", "n_sentences", "n_pairs", "decided"))
        if not has_denom:
            errs.append("SCORE_WITHOUT_DENOMINATOR_OR_INPUT_SIZE")
    return errs


def scan(paths: list[Path]) -> list[dict]:
    findings = []
    for root in paths:
        files = [root] if root.is_file() else [p for p in root.rglob("*.md")]
        for f in files:
            in_code = False
            for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if line.strip().startswith("```"):
                    in_code = not in_code
                    continue
                if in_code:
                    continue
                for m in PATTERN.finditer(line):
                    if NEGATION.search(line[: m.start()]):
                        continue
                    if EVIDENCE.search(line):
                        continue
                    findings.append({"file": str(f), "line": n, "phrase": m.group(0), "text": line.strip()[:200]})
    return findings


def scan_critical_receipts(paths: list[Path]) -> list[dict]:
    """Scan P13/P14 receipt JSONs for critical governance defects (fake Human Gold promotion, user-path leaks, owner_burden)."""
    criticals: list[dict] = []
    for root in paths:
        json_files = [root] if (root.is_file() and root.suffix == ".json") else [
            p for p in root.rglob("*.json") if ("P13" in p.parts or "P14" in p.parts)
        ]
        for jf in sorted(json_files):
            raw = jf.read_text(encoding="utf-8", errors="replace")
            for m in USER_PATH_LEAK_RE.finditer(raw):
                criticals.append({"file": str(jf), "code": "LOCAL_USER_PATH_LEAK", "detail": m.group(0)})
            try:
                data = json.loads(raw)
            except Exception as exc:
                criticals.append({"file": str(jf), "code": "INVALID_RECEIPT_JSON", "detail": str(exc)})
                continue
            if isinstance(data, dict):
                for err in validate_claim_evidence_record(data):
                    criticals.append({"file": str(jf), "code": "CRITICAL_INTEGRITY_VIOLATION", "detail": err})
    criticals.extend(scan_owner_burden(paths))
    return criticals


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--strict", action="store_true", help="Fail on any markdown warning finding")
    ap.add_argument("--strict-critical", action="store_true", help="Fail on critical governance/integrity/path-leak violations in receipts")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    found = scan(a.paths)
    criticals = scan_critical_receipts(a.paths)
    if a.json:
        a.json.write_text(json.dumps({"warnings": found, "criticals": criticals}, ensure_ascii=False, indent=2), encoding="utf-8")
    for x in found:
        print(f"{x['file']}:{x['line']}: absolute claim without evidence pointer: {x['phrase']}")
    for c in criticals:
        print(f"CRITICAL {c['file']}: [{c['code']}] {c['detail']}")
    print(f"overclaim_lint: {len(found)} warning(s), {len(criticals)} critical(s)")
    if a.strict and found:
        return 1
    if a.strict_critical and criticals:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""SIRAG P13 reference implementation — overclaim lint (addendum §7-G7).

Flags absolute completion/certainty claims in status documents when no evidence pointer
appears on the same line. Warning mode by default; --strict returns exit code 1.

Usage: python overclaim_lint.py execution reports [--strict] [--json out.json]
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
NEGATION = re.compile(r"(لا|ليس|ولا|not|never)\s+\S*\s*$", re.IGNORECASE)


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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    found = scan(a.paths)
    if a.json:
        a.json.write_text(json.dumps(found, ensure_ascii=False, indent=2), encoding="utf-8")
    for x in found:
        print(f"{x['file']}:{x['line']}: absolute claim without evidence pointer: {x['phrase']}")
    print(f"overclaim_lint: {len(found)} finding(s)")
    return 1 if (a.strict and found) else 0


if __name__ == "__main__":
    sys.exit(main())

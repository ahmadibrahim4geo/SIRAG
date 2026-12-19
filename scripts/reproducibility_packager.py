# -*- coding: utf-8 -*-
"""SIRAG Reproducibility Statement, CRediT Taxonomy & Artifact Readiness Packager (S6).

Pure Python 3.9+ standard library. Enforces honest availability claims:
- Rejects bare "available upon reasonable request" without legal/ethical justification.
- Validates the 14 canonical CRediT author contribution roles.
- Forbids claiming "fully reproducible" unless `re_executed_independently=True`.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

CREDIT_14_ROLES = {
    "Conceptualization",
    "Methodology",
    "Software",
    "Validation",
    "Formal analysis",
    "Investigation",
    "Resources",
    "Data curation",
    "Writing - original draft",
    "Writing - review & editing",
    "Visualization",
    "Supervision",
    "Project administration",
    "Funding acquisition",
}

_WEAK_DATA_RE = re.compile(r"upon\s+reasonable\s+request", re.IGNORECASE)


def build_reproducibility_statement(spec: dict[str, Any]) -> dict[str, Any]:
    issues: list[str] = []
    data_avail = spec.get("data_availability") or {}
    code_avail = spec.get("code_availability") or {}
    compute = spec.get("compute") or {}
    credit = spec.get("credit_roles") or {}
    ai_use = spec.get("ai_disclosure") or {}
    re_executed = bool(spec.get("re_executed_independently") is True)
    claims_full_repro = bool(spec.get("claim_fully_reproducible") is True)

    data_text = str(data_avail.get("statement") or "").strip()
    if not data_text:
        issues.append("Missing data_availability.statement")
    elif _WEAK_DATA_RE.search(data_text) and not data_avail.get("restriction_basis"):
        issues.append("Bare 'upon reasonable request' data statement without explicit legal/ethical restriction_basis and access contact.")

    if code_avail.get("repository_url") and not code_avail.get("environment_pinned"):
        issues.append("Code repository listed without pinned environment lock (requirements.txt / uv.lock / container digest).")

    if claims_full_repro and not re_executed:
        issues.append("Cannot claim 'fully reproducible' when re_executed_independently is False; state 'code available, not independently re-executed'.")

    invalid_roles = []
    for author, roles in credit.items():
        for r in (roles or []):
            norm_r = str(r).replace("–", "-").replace("—", "-").strip()
            if norm_r not in CREDIT_14_ROLES:
                invalid_roles.append(f"{author}: {r}")
    if invalid_roles:
        issues.append(f"Non-standard CRediT role(s): {', '.join(invalid_roles)}")

    sections = {
        "data_availability": data_text or "NOT_PROVIDED",
        "code_availability": (
            f"Code is available at {code_avail.get('repository_url')}"
            + (f" (release {code_avail.get('release_tag')})" if code_avail.get("release_tag") else "")
            + (f", archived at DOI {code_avail.get('archive_doi')}" if code_avail.get("archive_doi") else "")
            + (f", licensed under {code_avail.get('license')}" if code_avail.get("license") else "")
            + ("." if code_avail.get("repository_url") else "No public code repository declared.")
        ),
        "re_execution_status": "INDEPENDENTLY_RE_EXECUTED" if re_executed else "CODE_DECLARED_NOT_INDEPENDENTLY_RE_EXECUTED",
        "compute_and_environment": {
            "hardware": compute.get("hardware") or "NOT_DECLARED",
            "compute_hours": compute.get("compute_hours"),
            "seeds_and_runs": compute.get("seeds_and_runs") or "NOT_DECLARED",
            "environment_pinned": bool(code_avail.get("environment_pinned")),
            "citation_cff_present": bool(code_avail.get("citation_cff")),
        },
        "credit_contributions": credit,
        "competing_interests": spec.get("competing_interests") or "NOT_DECLARED",
        "funding": spec.get("funding") or "NOT_DECLARED",
        "ethics": spec.get("ethics") or "NOT_APPLICABLE_OR_UNDECLARED",
        "ai_tools_disclosure": ai_use.get("statement") or "NOT_DECLARED",
    }

    return {
        "schema_version": "1.0",
        "status": "READY" if not issues else "NEEDS_REVISION",
        "issue_count": len(issues),
        "issues": issues,
        "sections": sections,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG Reproducibility Statement Packager")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        p = json.loads(sys.stdin.read() or "{}")
        print(json.dumps(build_reproducibility_statement(p), ensure_ascii=False))
        return 0
    ap.error("Use --stdin-json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

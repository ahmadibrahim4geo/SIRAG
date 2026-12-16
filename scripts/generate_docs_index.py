#!/usr/bin/env python3
"""SIRAG Phase 14 (P14b / F-13 / G14-23) — Authoritative docs/INDEX.md generator & checker."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"

SUPERSEDED_MAP = {
    "PLAN_V3_RECONCILIATION.md": ("SUPERSEDED_BY", "docs/V10_CAPABILITY_REGISTRY.md & execution/P14/traceability_matrix.json", "Historical V3 reconciliation superseded by V4.1/P13/P14 unified governance."),
    "SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md": ("SUPERSEDED_BY", "SKILL.md & docs/SIRAG_P13_DELEGATED_REVIEW_AND_EVIDENCE_TIERS_ADDENDUM.ar.md", "Foundational v1.0 development plan; operational rules superseded by V4.1/P13/P14 policies (kept as architectural reference)."),
    "CONSOLIDATED_ACCEPTANCE_BACKLOG.md": ("SUPERSEDED_BY", "execution/P14/gap_register.json & execution/P14/CONSOLIDATED_BLOCKERS_MASTER.json", "Earlier backlog superseded by P14 unified status_v14 gap register (0 active BLOCKED_HUMAN)."),
}

HISTORICAL_SET = {
    "IMPLEMENTATION_TRACKER.md": "Historical phase-by-phase implementation tracker (see execution/P14/traceability_matrix.json for P14 state).",
    "REQUIREMENTS_TRACEABILITY.md": "Historical foundational traceability ledger (see execution/P14/traceability_matrix.json for P14 gates G14-01..25).",
    "SCHOOL_ACCESSIBILITY_PROJECT.md": "Worked example fixture documentation for spatial accessibility workflow.",
    "AVIATION_SOURCE_REPORT_GUIDE.md": "Worked domain example guide for aviation data-source reporting.",
    "SIRAG_ACADEMIC_NUMBERING_AND_INDEXING_EXPANSION_PLAN.md": "Historical expansion specification implemented in scripts/academic_document_repair.py.",
    "SIRAG_ACADEMIC_PRODUCTS_AND_ARABIC_REVIEW_EXPANSION.ar.md": "Historical expansion specification implemented in core/role-router/academic-product.mjs.",
    "SIRAG_EXISTING_DOCUMENT_NUMBERING_REPAIR_PLAN.md": "Historical repair plan implemented in scripts/academic_document_repair.py.",
    "SIRAG_INTERACTIVE_RESEARCH_ADVISORY_EXPANSION_PLAN.md": "Historical expansion plan implemented in core/role-router/advisory-session.mjs.",
    "SIRAG_LEXICON_AND_GAZETTEER_EXPANSION_PLAN.ar.md": "Historical expansion plan implemented in GeoLex 20,263 concepts & gazetteer 15,873 entries.",
    "CAPABILITY_MATRIX.md": "Historical capability matrix snapshot (canonical live counts derived in docs/V10_CAPABILITY_REGISTRY.md).",
    "BENCHMARKS_AND_QUALITY.md": "Historical benchmark overview (current receipts in execution/P13/ and execution/P14/).",
}


def classify_doc(filename: str) -> tuple[str, str, str]:
    if filename == "INDEX.md":
        return "CURRENT", "-", "Master lifecycle index of all files under docs/ (F-13)."
    if filename in SUPERSEDED_MAP:
        return SUPERSEDED_MAP[filename]
    if filename in HISTORICAL_SET:
        return "HISTORICAL", "-", HISTORICAL_SET[filename]
    return "CURRENT", "-", "Active normative guide, protocol, or technical reference."


def build_index_markdown() -> tuple[str, dict]:
    files = sorted(p.name for p in DOCS_DIR.iterdir() if p.is_file())
    if "INDEX.md" not in files:
        files = sorted(files + ["INDEX.md"])
    counts = {"CURRENT": 0, "SUPERSEDED_BY": 0, "HISTORICAL": 0}
    rows = []
    for name in files:
        status, replaced_by, note = classify_doc(name)
        counts[status] += 1
        st_badge = f"`{status}`" if status != "SUPERSEDED_BY" else f"`SUPERSEDED_BY` ({replaced_by})"
        rows.append(f"| [`{name}`](./{name}) | {st_badge} | {note} |")

    md = "\n".join([
        "# SIRAG `docs/` Lifecycle Index (`F-13` / `G14-23`)",
        "",
        "- [Literature Review Assistant installation and usage](../integrations/literature-review-assistant/README.md).",
        "",
        "> **Purpose:** Prevents agents and contributors from applying superseded historical rules. Every file in `docs/` is explicitly classified as `CURRENT`, `SUPERSEDED_BY`, or `HISTORICAL`.",
        "",
        f"- **Total indexed files in `docs/`:** `{len(files)}`",
        f"- **CURRENT:** `{counts['CURRENT']}` | **SUPERSEDED_BY:** `{counts['SUPERSEDED_BY']}` | **HISTORICAL:** `{counts['HISTORICAL']}`",
        "- **Canonical Rule Priority:** `AGENTS.md` -> `SKILL.md` -> `docs/SIRAG_P13_DELEGATED_REVIEW_AND_EVIDENCE_TIERS_ADDENDUM.ar.md` (with P14 §10.4 eliminating active `BLOCKED_HUMAN`) -> `CURRENT` domain guides below.",
        "",
        "| File | Lifecycle Status | Scope & Notes |",
        "|---|---|---|",
        *rows,
        "",
    ])
    return md, {"total": len(files), "counts": counts}


def apply_superseded_headers() -> list[str]:
    updated = []
    for fname, (_, replaced_by, note) in SUPERSEDED_MAP.items():
        p = DOCS_DIR / fname
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8")
        marker = "<!-- SIRAG-LIFECYCLE: SUPERSEDED_BY -->"
        if marker in txt:
            continue
        banner = (
            f"{marker}\n"
            f"> **Lifecycle Notice (`SUPERSEDED_BY`):** Replaced for active execution by `{replaced_by}`. {note}\n\n"
        )
        p.write_text(banner + txt, encoding="utf-8", newline="\n")
        updated.append(fname)
    return updated


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Generate or check docs/INDEX.md")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    md, meta = build_index_markdown()
    idx_path = DOCS_DIR / "INDEX.md"
    if args.check:
        if not idx_path.is_file():
            print(json.dumps({"status": "FAIL", "reason": "docs/INDEX.md missing"}))
            return 1
        actual = idx_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        ok = actual == md
        print(json.dumps({"status": "PASS" if ok else "FAIL", **meta}))
        return 0 if ok else 1
    headers_added = apply_superseded_headers()
    idx_path.write_text(md, encoding="utf-8", newline="\n")
    print(json.dumps({"status": "PASS", "written": "docs/INDEX.md", "superseded_headers_added": headers_added, **meta}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

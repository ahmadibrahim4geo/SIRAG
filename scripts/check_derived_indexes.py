"""SIRAG P13 G6 — Derived SQLite/FTS5 index drift check.

Verifies every tracked derived index matches its canonical JSONL source record counts.
Exits non-zero on any drift so CI blocks stale tracked indexes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _jsonl_count(paths: list[Path]) -> int:
    total = 0
    for p in paths:
        if not p.exists():
            raise FileNotFoundError(f"Missing source: {p}")
        with p.open("r", encoding="utf-8") as f:
            total += sum(1 for line in f if line.strip())
    return total


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_all(repo: Path = ROOT) -> dict:
    checks = []
    # 1. GeoLex index.sqlite (ignored in Git on fresh CI checkouts; verified when present)
    geolex_db = repo / "knowledge/geolex/index.sqlite"
    geolex_concepts = repo / "knowledge/geolex/concepts.jsonl"
    geolex_acronyms = repo / "knowledge/geolex/acronyms.json"
    if geolex_db.exists():
        con = sqlite3.connect(geolex_db)
        try:
            db_concepts = con.execute("SELECT count(*) FROM concepts").fetchone()[0]
            db_fts = con.execute("SELECT count(*) FROM concepts_fts").fetchone()[0]
            db_acronyms = con.execute("SELECT count(*) FROM acronyms").fetchone()[0]
        finally:
            con.close()
        src_concepts = _jsonl_count([geolex_concepts])
        ac_raw = json.loads(geolex_acronyms.read_text(encoding="utf-8"))
        if isinstance(ac_raw, dict):
            src_acronyms = len(ac_raw.get("entries", ac_raw.get("acronyms", ac_raw)))
        else:
            src_acronyms = len(ac_raw)
        checks.append({
            "index": "knowledge/geolex/index.sqlite",
            "sha256": _sha256(geolex_db),
            "tables": {
                "concepts": {"source": src_concepts, "indexed": db_concepts, "drift": src_concepts - db_concepts},
                "concepts_fts": {"source": src_concepts, "indexed": db_fts, "drift": src_concepts - db_fts},
                "acronyms": {"source": src_acronyms, "indexed": db_acronyms, "drift": src_acronyms - db_acronyms},
            },
            "ok": db_concepts == src_concepts and db_fts == src_concepts and db_acronyms == src_acronyms,
        })
    else:
        checks.append({
            "index": "knowledge/geolex/index.sqlite",
            "status": "SKIPPED_NOT_BUILT_IN_CHECKOUT",
            "ok": True,
        })

    # 1b. Gazetteer & Geoscience Entities SQLite index (ignored in Git on fresh CI checkouts; verified when present)
    ent_db = repo / "knowledge/geolex/entities_index.sqlite"
    gaz_json = repo / "knowledge/arabic/diacritization/geographical_names/gazetteer.json"
    geo_jsonl = repo / "knowledge/geoscience/geoscience_entities.jsonl"
    if ent_db.exists():
        con = sqlite3.connect(ent_db)
        try:
            db_gaz = con.execute("SELECT count(*) FROM gazetteer_entries").fetchone()[0]
            db_geo = con.execute("SELECT count(*) FROM geoscience_entries").fetchone()[0]
        finally:
            con.close()
        src_gaz = len(json.loads(gaz_json.read_text(encoding="utf-8")).get("entries", []))
        src_geo = _jsonl_count([geo_jsonl])
        checks.append({
            "index": "knowledge/geolex/entities_index.sqlite",
            "sha256": _sha256(ent_db),
            "tables": {
                "gazetteer_entries": {"source": src_gaz, "indexed": db_gaz, "drift": src_gaz - db_gaz},
                "geoscience_entries": {"source": src_geo, "indexed": db_geo, "drift": src_geo - db_geo},
            },
            "ok": db_gaz == src_gaz and db_geo == src_geo,
        })
    else:
        checks.append({
            "index": "knowledge/geolex/entities_index.sqlite",
            "status": "SKIPPED_NOT_BUILT_IN_CHECKOUT",
            "ok": True,
        })

    # 2. ACR FTS5 index
    acr_db = repo / "knowledge/academic-content-reduction/indexes/acr_fts5.sqlite"
    acr_rules = repo / "knowledge/academic-content-reduction/rules/rules.jsonl"
    acr_kb_files = sorted((repo / "knowledge/academic-content-reduction/banks").glob("KB*/seed.jsonl"))
    con = sqlite3.connect(acr_db)
    try:
        db_rules = con.execute("SELECT count(*) FROM rules_fts").fetchone()[0]
        db_kb = con.execute("SELECT count(*) FROM kb_fts").fetchone()[0]
    finally:
        con.close()
    src_rules = _jsonl_count([acr_rules])
    src_kb = _jsonl_count(acr_kb_files)
    checks.append({
        "index": "knowledge/academic-content-reduction/indexes/acr_fts5.sqlite",
        "sha256": _sha256(acr_db),
        "tables": {
            "rules_fts": {"source": src_rules, "indexed": db_rules, "drift": src_rules - db_rules},
            "kb_fts": {"source": src_kb, "indexed": db_kb, "drift": src_kb - db_kb},
        },
        "ok": db_rules == src_rules and db_kb == src_kb,
    })

    # 3. ALKP FTS5 index (Phase 15B)
    alkp_root = repo / "knowledge/arabic/linguistic-pack"
    alkp_db = alkp_root / "indexes/alkp_fts5.sqlite"
    if alkp_db.exists():
        alkp_rules_files = sorted((alkp_root / "rules").glob("AL*.jsonl"))
        alkp_lessons_idx = alkp_root / "lessons/lessons_index.jsonl"
        alkp_variants = alkp_root / "exceptions/permissible_variants_and_disputes.jsonl"
        alkp_examples_files = [p for p in sorted((alkp_root / "examples").glob("*.jsonl")) if "scenario" not in p.name]
        con = sqlite3.connect(alkp_db)
        try:
            db_alkp_rules = con.execute("SELECT count(*) FROM rules_fts").fetchone()[0]
            db_alkp_lessons = con.execute("SELECT count(*) FROM lessons_fts").fetchone()[0]
            db_alkp_variants = con.execute("SELECT count(*) FROM variants_fts").fetchone()[0]
            db_alkp_examples = con.execute("SELECT count(*) FROM examples_fts").fetchone()[0]
        finally:
            con.close()
        src_alkp_rules = _jsonl_count(alkp_rules_files)
        src_alkp_lessons = _jsonl_count([alkp_lessons_idx])
        src_alkp_variants = _jsonl_count([alkp_variants])
        src_alkp_examples = _jsonl_count(alkp_examples_files)
        checks.append({
            "index": "knowledge/arabic/linguistic-pack/indexes/alkp_fts5.sqlite",
            "sha256": _sha256(alkp_db),
            "tables": {
                "rules_fts": {"source": src_alkp_rules, "indexed": db_alkp_rules, "drift": src_alkp_rules - db_alkp_rules},
                "lessons_fts": {"source": src_alkp_lessons, "indexed": db_alkp_lessons, "drift": src_alkp_lessons - db_alkp_lessons},
                "variants_fts": {"source": src_alkp_variants, "indexed": db_alkp_variants, "drift": src_alkp_variants - db_alkp_variants},
                "examples_fts": {"source": src_alkp_examples, "indexed": db_alkp_examples, "drift": src_alkp_examples - db_alkp_examples},
            },
            "ok": (
                db_alkp_rules == src_alkp_rules
                and db_alkp_lessons == src_alkp_lessons
                and db_alkp_variants == src_alkp_variants
                and db_alkp_examples == src_alkp_examples
            ),
        })
    else:
        checks.append({
            "index": "knowledge/arabic/linguistic-pack/indexes/alkp_fts5.sqlite",
            "status": "SKIPPED_NOT_BUILT_IN_CHECKOUT",
            "ok": True,
        })

    all_ok = all(c["ok"] for c in checks)
    return {"status": "PASS" if all_ok else "FAIL", "checks": checks}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=ROOT)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    res = check_all(args.repo)
    text = json.dumps(res, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

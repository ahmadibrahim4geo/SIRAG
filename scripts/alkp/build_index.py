"""Deterministic SQLite FTS5 index builder & verifier for ALKP (P15B-11)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from typing import Any

from scripts.alkp import ALKP_DIR, ROOT

DEFAULT_DB_PATH = ALKP_DIR / "indexes" / "alkp_fts5.sqlite"


def normalize_ar_search(text: str) -> str:
    """Normalize Arabic text for derived FTS5 indexing only (never mutates source files)."""
    if not text:
        return ""
    import unicodedata
    s = unicodedata.normalize("NFC", text)
    # Strip harakat + tatweel
    s = "".join(ch for ch in s if ch != "\u0640" and not (0x064B <= ord(ch) <= 0x0655 or ord(ch) == 0x0670))
    s = s.translate(str.maketrans("أإآٱىة", "اااايه"))
    return " ".join(s.split())


def _safe_target(path: Path) -> Path:
    if str(path).startswith(("\\\\", "//")):
        raise ValueError(f"UNC paths are forbidden: {path}")
    for p in (path, *path.parents):
        if p.exists() and p.is_symlink():
            raise ValueError(f"Symlink path forbidden for ALKP index: {p}")
    return path


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_alkp_index(
    pack_dir: Path = ALKP_DIR,
    db_path: Path = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Deterministically build SQLite FTS5 index from verified ALKP JSONL sources (never held-out splits)."""
    pack_dir = _safe_target(pack_dir.resolve(strict=True))
    db_path = _safe_target(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Collect deterministic records (sorted by ID)
    rules: list[dict[str, Any]] = []
    for rfile in sorted((pack_dir / "rules").glob("AL*.jsonl")):
        for line in rfile.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rules.append(json.loads(line))
    rules.sort(key=lambda r: r["rule_id"])

    lessons_meta: list[dict[str, Any]] = [
        json.loads(line)
        for line in (pack_dir / "lessons" / "lessons_index.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    lessons_meta.sort(key=lambda l: l["lesson_id"])

    # Read injectable summary from each lesson file
    lesson_summaries: dict[str, str] = {}
    for l in lessons_meta:
        lpath = pack_dir / l["file_path"]
        txt = lpath.read_text(encoding="utf-8")
        summary = ""
        for line in txt.splitlines():
            if line.startswith("> **ملخص للحقن"):
                summary = line.split(":**", 1)[-1].strip()
                break
        lesson_summaries[l["lesson_id"]] = summary

    variants = [
        json.loads(line)
        for line in (pack_dir / "exceptions" / "permissible_variants_and_disputes.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    variants.sort(key=lambda v: v["variant_id"])

    academy = [
        json.loads(line)
        for line in (pack_dir / "exceptions" / "academy_decisions.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    academy.sort(key=lambda a: a["decision_id"])

    examples: list[dict[str, Any]] = []
    for efile in sorted((pack_dir / "examples").glob("*.jsonl")):
        if "scenario" in efile.name:
            continue
        for line in efile.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                if str(rec.get("split_id", "DEV")).startswith("HELD_OUT"):
                    raise ValueError(f"Split leakage blocked in index build: {rec.get('example_id')}")
                examples.append(rec)
    examples.sort(key=lambda e: e["example_id"])

    # Compute source fingerprint
    src_hasher = hashlib.sha256()
    for r in rules:
        src_hasher.update(r["content_sha256"].encode("ascii"))
    source_digest = src_hasher.hexdigest()

    # Build in temp file then atomically move
    fd, tmp_name = tempfile.mkstemp(prefix=".alkp-", suffix=".sqlite", dir=str(db_path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with closing(sqlite3.connect(tmp_path)) as con:
            con.execute("PRAGMA journal_mode=OFF")
            con.execute("PRAGMA synchronous=OFF")
            con.execute("PRAGMA page_size=4096")
            con.execute("""
                CREATE TABLE metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            con.execute("""
                CREATE TABLE rules (
                    rule_id TEXT PRIMARY KEY,
                    lesson_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    title_ar TEXT NOT NULL,
                    summary_ar TEXT NOT NULL,
                    evidence_kind TEXT NOT NULL,
                    record_json TEXT NOT NULL
                )
            """)
            con.execute("""
                CREATE VIRTUAL TABLE rules_fts USING fts5(
                    rule_id UNINDEXED,
                    category,
                    title_ar,
                    summary_ar,
                    terminology,
                    subtopics,
                    search_norm,
                    tokenize='unicode61'
                )
            """)
            con.execute("""
                CREATE TABLE lessons (
                    lesson_id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    title_ar TEXT NOT NULL,
                    level TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    injectable_summary TEXT NOT NULL,
                    meta_json TEXT NOT NULL
                )
            """)
            con.execute("""
                CREATE VIRTUAL TABLE lessons_fts USING fts5(
                    lesson_id UNINDEXED,
                    category,
                    title_ar,
                    terminology,
                    injectable_summary,
                    search_norm,
                    tokenize='unicode61'
                )
            """)
            con.execute("""
                CREATE TABLE variants (
                    variant_id TEXT PRIMARY KEY,
                    rule_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    record_json TEXT NOT NULL
                )
            """)
            con.execute("""
                CREATE VIRTUAL TABLE variants_fts USING fts5(
                    variant_id UNINDEXED,
                    forms,
                    rule_note,
                    search_norm,
                    tokenize='unicode61'
                )
            """)
            con.execute("""
                CREATE TABLE academy_decisions (
                    decision_id TEXT PRIMARY KEY,
                    institution TEXT NOT NULL,
                    institution_kind TEXT NOT NULL,
                    record_json TEXT NOT NULL
                )
            """)
            con.execute("""
                CREATE VIRTUAL TABLE examples_fts USING fts5(
                    example_id UNINDEXED,
                    rule_id UNINDEXED,
                    category,
                    example_kind,
                    acceptability,
                    branch_id,
                    text,
                    analysis,
                    search_norm,
                    tokenize='unicode61'
                )
            """)

            for r in rules:
                con.execute(
                    "INSERT INTO rules VALUES (?,?,?,?,?,?,?)",
                    (r["rule_id"], r["lesson_id"], r["category"], r["title_ar"], r["summary_ar"], r["evidence_kind"], json.dumps(r, ensure_ascii=False)),
                )
                norm_blob = normalize_ar_search(" ".join([
                    r["title_ar"], r["summary_ar"], " ".join(r["terminology"]),
                    " ".join(r["subtopics"]), " ".join(r["allowed_variants"]),
                    " ".join(ex["text"] for ex in r["examples"]),
                ]))
                con.execute(
                    "INSERT INTO rules_fts VALUES (?,?,?,?,?,?,?)",
                    (r["rule_id"], r["category"], r["title_ar"], r["summary_ar"], " ".join(r["terminology"]), " ".join(r["subtopics"]), norm_blob),
                )

            for l in lessons_meta:
                summ = lesson_summaries.get(l["lesson_id"], "")
                con.execute(
                    "INSERT INTO lessons VALUES (?,?,?,?,?,?,?)",
                    (l["lesson_id"], l["category"], l["title_ar"], l["level"], l["file_path"], summ, json.dumps(l, ensure_ascii=False)),
                )
                norm_blob = normalize_ar_search(" ".join([l["title_ar"], " ".join(l["terminology"]), summ]))
                con.execute(
                    "INSERT INTO lessons_fts VALUES (?,?,?,?,?,?)",
                    (l["lesson_id"], l["category"], l["title_ar"], " ".join(l["terminology"]), summ, norm_blob),
                )

            for v in variants:
                con.execute(
                    "INSERT INTO variants VALUES (?,?,?,?,?)",
                    (v["variant_id"], v["rule_id"], v["category"], v["classification"], json.dumps(v, ensure_ascii=False)),
                )
                forms_s = " ".join(v["forms"])
                con.execute(
                    "INSERT INTO variants_fts VALUES (?,?,?,?)",
                    (v["variant_id"], forms_s, v["rule_note"], normalize_ar_search(f"{forms_s} {v['rule_note']}")),
                )

            for a in academy:
                con.execute(
                    "INSERT INTO academy_decisions VALUES (?,?,?,?)",
                    (a["decision_id"], a["institution"], a["institution_kind"], json.dumps(a, ensure_ascii=False)),
                )

            for ex in examples:
                con.execute(
                    "INSERT INTO examples_fts VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        ex["example_id"], ex["rule_id"], ex["category"], ex["example_kind"],
                        ex["acceptability"], ex["branch_id"], ex["text"], ex["analysis"],
                        normalize_ar_search(f"{ex['text']} {ex['analysis']} {ex['discipline']}"),
                    ),
                )

            meta = {
                "pack_version": "2.0-M0",
                "schema_version": "1.0",
                "rules_count": str(len(rules)),
                "lessons_count": str(len(lessons_meta)),
                "variants_count": str(len(variants)),
                "academy_count": str(len(academy)),
                "examples_count": str(len(examples)),
                "source_digest": source_digest,
                "split_isolation": "TANZIL_DEV_ONLY_NO_HELDOUT",
            }
            for k, v in sorted(meta.items()):
                con.execute("INSERT INTO metadata VALUES (?,?)", (k, v))
            con.commit()
        os.replace(tmp_path, db_path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)

    return {
        "status": "PASS",
        "db_path": str(db_path.relative_to(ROOT)) if db_path.is_relative_to(ROOT) else db_path.name,
        "sha256": _sha256_file(db_path),
        "rules_indexed": len(rules),
        "lessons_indexed": len(lessons_meta),
        "variants_indexed": len(variants),
        "academy_indexed": len(academy),
        "examples_indexed": len(examples),
        "source_digest": source_digest,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pack-dir", type=Path, default=ALKP_DIR)
    ap.add_argument("--out", type=Path, default=DEFAULT_DB_PATH)
    args = ap.parse_args(argv)
    print(json.dumps(build_alkp_index(args.pack_dir, args.out), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

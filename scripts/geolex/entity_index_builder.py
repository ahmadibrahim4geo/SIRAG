"""Derived SQLite index builder for SIRAG Gazetteer (15,873) & Geoscience Entities (4,741).

Eliminates per-call 9.9 MB JSON/JSONL parsing in entity_resolver.py while preserving
automatic stale/missing/corrupt index recovery via index_meta (size + mtime_ns + sha256).
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GAZ_PATH = ROOT / "knowledge/arabic/diacritization/geographical_names/gazetteer.json"
GEO_ENT_PATH = ROOT / "knowledge/geoscience/geoscience_entities.jsonl"
ENTITY_INDEX_PATH = ROOT / "knowledge/geolex/entities_index.sqlite"
ENTITY_INDEX_SCHEMA_VERSION = "1"

HARAKAT_RE = re.compile(r"[\u064b-\u0652\u0670]")


def _norm_ar_bare(text: str) -> str:
    s = HARAKAT_RE.sub("", str(text or "")).strip()
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي")
    return re.sub(r"\s+", " ", s).lower()


def _tokenize_geo_name(entry: dict) -> set[str]:
    names = [
        entry.get("unvocalized", ""),
        entry.get("endonym", ""),
        re.sub(r"\s*\([^)]*\)", "", str(entry.get("unvocalized", ""))).strip(),
    ]
    ex = entry.get("exonym")
    if isinstance(ex, dict):
        names.extend(str(v) for v in ex.values() if v)
    elif isinstance(ex, str):
        names.append(ex)
    return {_norm_ar_bare(n) for n in names if n}


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_entity_sqlite_index(
    gaz_path: Path = GAZ_PATH,
    geo_ent_path: Path = GEO_ENT_PATH,
    index_path: Path = ENTITY_INDEX_PATH,
) -> dict:
    started = time.perf_counter()
    if not gaz_path.is_file():
        raise FileNotFoundError(f"Missing gazetteer JSON: {gaz_path}")
    index_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".entities-", dir=index_path.parent) as td:
        tmp_db = Path(td) / "entities_index.sqlite"
        gaz_count, geo_count = _populate_entity_db(gaz_path, geo_ent_path, tmp_db)
        tmp_db.replace(index_path)
    return {
        "index_path": str(index_path),
        "gazetteer_indexed": gaz_count,
        "geoscience_indexed": geo_count,
        "build_ms": round((time.perf_counter() - started) * 1000.0, 2),
    }


def _populate_entity_db(gaz_path: Path, geo_ent_path: Path, tmp_db: Path) -> tuple[int, int]:
    conn = sqlite3.connect(str(tmp_db))
    try:
        conn.execute("PRAGMA journal_mode=OFF")
        conn.execute("PRAGMA synchronous=OFF")
        conn.executescript(
            """
            CREATE TABLE index_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE gazetteer_entries (
                entry_idx INTEGER PRIMARY KEY,
                payload_json TEXT NOT NULL
            );
            CREATE TABLE gazetteer_keys (
                norm_key TEXT NOT NULL,
                entry_idx INTEGER NOT NULL
            );
            CREATE INDEX idx_gaz_norm_key ON gazetteer_keys(norm_key);

            CREATE TABLE geoscience_entries (
                entry_idx INTEGER PRIMARY KEY,
                payload_json TEXT NOT NULL
            );
            CREATE TABLE geoscience_keys (
                norm_key TEXT NOT NULL,
                entry_idx INTEGER NOT NULL
            );
            CREATE INDEX idx_geo_norm_key ON geoscience_keys(norm_key);
            """
        )

        gaz_data = json.loads(gaz_path.read_text(encoding="utf-8"))
        gaz_entries = []
        gaz_keys = []
        for idx, e in enumerate(gaz_data.get("entries", [])):
            gaz_entries.append((idx, json.dumps(e, ensure_ascii=False)))
            for k in _tokenize_geo_name(e):
                if k:
                    gaz_keys.append((k, idx))
        conn.executemany("INSERT INTO gazetteer_entries VALUES (?,?)", gaz_entries)
        conn.executemany("INSERT INTO gazetteer_keys VALUES (?,?)", gaz_keys)

        geo_entries = []
        geo_keys = []
        if geo_ent_path.is_file():
            with geo_ent_path.open("r", encoding="utf-8") as fh:
                for idx, line in enumerate(fh):
                    line = line.strip()
                    if not line:
                        continue
                    rec = json.loads(line)
                    names = [rec.get("name_original", "")] + list((rec.get("names_by_language") or {}).values())
                    keys = {_norm_ar_bare(n) for n in names if n}
                    base = re.sub(
                        r"\s+(formation|shale|limestone|sandstone|chalk|group)$",
                        "",
                        rec.get("name_original", ""),
                        flags=re.IGNORECASE,
                    ).strip()
                    if base:
                        keys.add(_norm_ar_bare(base))
                    geo_entries.append((idx, line))
                    for k in keys:
                        if k:
                            geo_keys.append((k, idx))
        conn.executemany("INSERT INTO geoscience_entries VALUES (?,?)", geo_entries)
        conn.executemany("INSERT INTO geoscience_keys VALUES (?,?)", geo_keys)

        g_stat = gaz_path.stat()
        meta_rows = [
            ("schema_version", ENTITY_INDEX_SCHEMA_VERSION),
            ("gaz_size", str(g_stat.st_size)),
            ("gaz_mtime_ns", str(g_stat.st_mtime_ns)),
            ("gaz_sha256", _file_sha256(gaz_path)),
        ]
        if geo_ent_path.is_file():
            e_stat = geo_ent_path.stat()
            meta_rows.extend([
                ("geo_size", str(e_stat.st_size)),
                ("geo_mtime_ns", str(e_stat.st_mtime_ns)),
                ("geo_sha256", _file_sha256(geo_ent_path)),
            ])
        else:
            meta_rows.extend([("geo_size", "0"), ("geo_mtime_ns", "0"), ("geo_sha256", "")])
        conn.executemany("INSERT OR REPLACE INTO index_meta VALUES (?,?)", meta_rows)
        conn.commit()
    finally:
        conn.close()
    return len(gaz_entries), len(geo_entries)


if __name__ == "__main__":
    print(json.dumps(build_entity_sqlite_index(), ensure_ascii=False, indent=2))

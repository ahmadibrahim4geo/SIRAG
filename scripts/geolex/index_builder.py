"""SQLite FTS5 & exact-key index builder for SIRAG GeoLex (§2 & §11).

Generates local knowledge/geolex/index.sqlite from knowledge/geolex/concepts.jsonl
and knowledge/geolex/acronyms.json. Rebuilt automatically on demand if absent.
"""
import hashlib
import json
import re
import sqlite3
import tempfile
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONCEPTS_PATH = ROOT / "knowledge/geolex/concepts.jsonl"
ACRONYMS_PATH = ROOT / "knowledge/geolex/acronyms.json"
INDEX_PATH = ROOT / "knowledge/geolex/index.sqlite"
INDEX_SCHEMA_VERSION = "2"


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

HARAKAT_RE = re.compile(r"[\u064b-\u065f\u0670]")


def _fold_latin(text: str) -> str:
    """Fold Latin diacritics (e.g., French é/è/ê/ô/ç) for accent-insensitive FTS5 matching."""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def norm_text(text: str | None) -> str:
    if not text:
        return ""
    s = HARAKAT_RE.sub("", str(text)).lower()
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", " ", s).strip()


def build_sqlite_index(
    concepts_path: Path = CONCEPTS_PATH,
    acronyms_path: Path = ACRONYMS_PATH,
    index_path: Path = INDEX_PATH,
) -> dict:
    started = time.perf_counter()
    if not concepts_path.exists():
        raise FileNotFoundError(f"Missing GeoLex JSONL: {concepts_path}")

    index_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".geolex-", dir=index_path.parent) as directory:
        temporary_index = Path(directory) / "index.sqlite"
        concept_count, acronym_count = _populate_index(concepts_path, acronyms_path, temporary_index)
        temporary_index.replace(index_path)

    return {
        "index_path": str(index_path),
        "concepts_indexed": concept_count,
        "acronyms_indexed": acronym_count,
        "build_ms": round((time.perf_counter() - started) * 1000.0, 2),
    }


def _populate_index(concepts_path: Path, acronyms_path: Path, tmp_path: Path) -> tuple[int, int]:
    conn = sqlite3.connect(str(tmp_path))
    try:
        conn.execute("PRAGMA journal_mode=OFF")
        conn.execute("PRAGMA synchronous=OFF")
        conn.executescript(
            """
            CREATE TABLE index_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE concepts (
                concept_id TEXT PRIMARY KEY,
                primary_domain TEXT NOT NULL,
                geology_track TEXT,
                domain_pack TEXT,
                en_preferred TEXT NOT NULL,
                en_norm TEXT NOT NULL,
                ar_preferred TEXT NOT NULL,
                ar_norm TEXT NOT NULL,
                ar_vocalized TEXT,
                term_status TEXT NOT NULL,
                license_status TEXT NOT NULL,
                release_status TEXT NOT NULL,
                acronyms_text TEXT,
                acronyms_lower TEXT NOT NULL DEFAULT '',
                payload_json TEXT NOT NULL
            );
            CREATE INDEX idx_concepts_domain ON concepts(primary_domain);
            CREATE INDEX idx_concepts_track ON concepts(geology_track);
            CREATE INDEX idx_concepts_pack ON concepts(domain_pack);
            CREATE INDEX idx_concepts_en_norm ON concepts(en_norm);
            CREATE INDEX idx_concepts_ar_norm ON concepts(ar_norm);
            CREATE INDEX idx_concepts_acronyms_lower ON concepts(acronyms_lower);

            CREATE VIRTUAL TABLE concepts_fts USING fts5(
                concept_id UNINDEXED,
                en_preferred,
                ar_preferred,
                ar_norm,
                alt_terms,
                acronyms_text,
                definition_text,
                primary_domain UNINDEXED
            );

            CREATE TABLE acronyms (
                acronym TEXT NOT NULL,
                acronym_norm TEXT NOT NULL,
                expanded_en TEXT NOT NULL,
                expanded_ar TEXT NOT NULL,
                concept_id TEXT,
                primary_domain TEXT NOT NULL,
                entry_type TEXT NOT NULL,
                disambiguation_note TEXT,
                payload_json TEXT NOT NULL
            );
            CREATE INDEX idx_acronyms_norm ON acronyms(acronym_norm);
            """
        )

        concept_rows = []
        fts_rows = []
        with concepts_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                terms = rec.get("terms", {})
                en_obj = terms.get("en", {})
                ar_obj = terms.get("ar", {})
                en_pref = en_obj.get("preferred", "")
                ar_pref = ar_obj.get("preferred", "")
                alts: list[str] = []
                for lang_key, obj in terms.items():
                    if isinstance(obj, dict):
                        pref = obj.get("preferred")
                        if pref:
                            pref_s = str(pref)
                            alts.append(pref_s)
                            if lang_key == "fr":
                                folded = _fold_latin(pref_s)
                                if folded != pref_s:
                                    alts.append(folded)
                        for a in obj.get("alternatives") or []:
                            if isinstance(a, dict) and a.get("term"):
                                alts.append(str(a["term"]))
                            elif isinstance(a, str):
                                alts.append(a)
                acronyms = list(en_obj.get("acronyms") or [])
                acr_str = " ".join(acronyms)
                defs = rec.get("definitions", {})
                def_parts = [str(v.get("text", "")) for v in defs.values() if isinstance(v, dict)]
                def_text = " | ".join(p for p in def_parts if p)

                cid = rec["concept_id"]
                pdom = rec["primary_domain"]
                gtrack = rec.get("geology_track")
                dpack = rec.get("domain_pack")
                en_n = norm_text(en_pref)
                ar_n = norm_text(ar_pref)
                concept_rows.append((
                    cid,
                    pdom,
                    gtrack,
                    dpack,
                    en_pref,
                    en_n,
                    ar_pref,
                    ar_n,
                    ar_obj.get("vocalized"),
                    ar_obj.get("term_status", "proposed"),
                    rec.get("license_status", "redistributable"),
                    rec.get("release_status", "draft"),
                    acr_str,
                    acr_str.lower(),
                    line,
                ))
                fts_rows.append((
                    cid,
                    en_pref,
                    ar_pref,
                    ar_n,
                    norm_text(" | ".join(dict.fromkeys(alts))),
                    acr_str,
                    def_text,
                    pdom,
                ))

        conn.executemany(
            "INSERT INTO concepts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            concept_rows,
        )
        conn.executemany(
            "INSERT INTO concepts_fts VALUES (?,?,?,?,?,?,?,?)",
            fts_rows,
        )

        acro_count = 0
        if acronyms_path.exists():
            acro_data = json.loads(acronyms_path.read_text(encoding="utf-8"))
            acro_rows = []
            for a in acro_data.get("entries", []):
                acro_rows.append((
                    a["acronym"],
                    norm_text(a["acronym"]),
                    a["expanded_en"],
                    a["expanded_ar"],
                    a.get("concept_id"),
                    a["primary_domain"],
                    a.get("type", "acronym"),
                    a.get("disambiguation_note", ""),
                    json.dumps(a, ensure_ascii=False),
                ))
            conn.executemany("INSERT INTO acronyms VALUES (?,?,?,?,?,?,?,?,?)", acro_rows)
            acro_count = len(acro_rows)

        c_stat = concepts_path.stat()
        meta_rows = [
            ("schema_version", INDEX_SCHEMA_VERSION),
            ("concepts_size", str(c_stat.st_size)),
            ("concepts_mtime_ns", str(c_stat.st_mtime_ns)),
            ("concepts_sha256", _file_sha256(concepts_path)),
        ]
        if acronyms_path.exists():
            a_stat = acronyms_path.stat()
            meta_rows.extend([
                ("acronyms_size", str(a_stat.st_size)),
                ("acronyms_mtime_ns", str(a_stat.st_mtime_ns)),
                ("acronyms_sha256", _file_sha256(acronyms_path)),
            ])
        else:
            meta_rows.extend([
                ("acronyms_size", "0"),
                ("acronyms_mtime_ns", "0"),
                ("acronyms_sha256", ""),
            ])
        conn.executemany("INSERT OR REPLACE INTO index_meta(key, value) VALUES (?, ?)", meta_rows)

        conn.commit()
    finally:
        conn.close()

    return len(concept_rows), acro_count


if __name__ == "__main__":
    print(json.dumps(build_sqlite_index(), ensure_ascii=False, indent=2))

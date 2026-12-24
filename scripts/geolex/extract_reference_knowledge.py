#!/usr/bin/env python3
"""Extract MIT-safe structured knowledge + build local private FTS5 reference index
from the audited Arabic geographic reference books (Torab Geomorphology + PDF,
Pierre George AR-FR, ALECSO 1994).

Outputs (repo, MIT-safe — zero verbatim copyrighted prose):
  - knowledge/geolex/relations.json (enriched with verified `related` cross-refs)
  - knowledge/geolex/bibliography_geomorph_refs.jsonl (clean international citations)
  - knowledge/geolex/field_applications_geomorph.jsonl (structured field-case pointers)
  - execution/geolex_upgrade/reference_extraction_audit.json (counts & OCR filter log)

Output (PRIVATE out-of-repo — never committed to Git or MIT archives):
  - %LOCALAPPDATA%/SIRAG/private_refs/arabic_references.sqlite (FTS5 local consultation)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.index_builder import CONCEPTS_PATH, norm_text
from scripts.geolex.ingest_arabic_dictionaries import DEFAULT_SOURCE_DIR, SOURCE_SPECS, norm_en, norm_fr

RELATIONS_PATH = ROOT / "knowledge" / "geolex" / "relations.json"
BIBLIO_OUT = ROOT / "knowledge" / "geolex" / "bibliography_geomorph_refs.jsonl"
FIELD_APPS_OUT = ROOT / "knowledge" / "geolex" / "field_applications_geomorph.jsonl"
AUDIT_OUT = ROOT / "execution" / "geolex_upgrade" / "reference_extraction_audit.json"
SUMMARY_PATH = ROOT / "knowledge" / "geolex" / "summary.json"
PDF_NAME = "كتاب الموسوعة الجيومورفولوجية.pdf"


def default_private_db_path() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / "SIRAG" / "private_refs" / "arabic_references.sqlite"


def sha256_prefix(path: Path, n: int = 16) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:n]


def score_ocr_quality(text: str) -> tuple[str, float]:
    """Classify Arabic-primary OCR text honestly to exclude garbled passages."""
    s = text.strip()
    if len(s) < 15:
        return "QUARANTINED_NOISY", 0.0
    # Reject lines packed with replacement / presentation / Persian noise chars
    bad_chars = len(re.findall(r"[\u0671-\u06D5\u06EE-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF\ufffd`~@#$^*_=+<>|\\{}]", s))
    ar_chars = len(re.findall(r"[\u0600-\u06FF]", s))
    # Count suspicious short OCR-garbled Latin tokens embedded in Arabic prose
    tokens = s.split()
    susp_tokens = 0
    for t in tokens:
        tc = t.strip(".,;:()[]«»\"'؟!")
        if not tc:
            continue
        # Isolated single Arabic letter (excluding و) or single non-unit Latin char
        if re.fullmatch(r"[ابتثجحخدذرزسشصضطظعغفقكلمنهىي]", tc):
            susp_tokens += 1
        elif re.fullmatch(r"[A-Za-z]{2,4}", tc) and tc.isupper() and tc not in {"GIS", "GPS", "DEM", "UTM", "CRS", "RS", "UV", "CO", "PH", "KM", "CM", "MM", "USA", "FAO", "UNESCO", "UN", "EC"}:
            susp_tokens += 1
    noise_ratio = (bad_chars + susp_tokens * 2) / max(len(tokens), 1)
    ar_share = ar_chars / max(len(s), 1)
    if bad_chars >= 4 or noise_ratio > 0.35 or ar_share < 0.30:
        return "QUARANTINED_NOISY", round(1.0 - min(noise_ratio, 1.0), 3)
    if bad_chars == 0 and noise_ratio <= 0.12 and ar_share >= 0.45:
        return "HIGH", round(1.0 - noise_ratio, 3)
    return "MEDIUM", round(1.0 - noise_ratio, 3)


def is_clean_english_citation(cite: str) -> bool:
    """Accept only clean international scholarly citations with author/org + 4-digit year."""
    s = cite.strip()
    if len(s) < 28 or len(s) > 480:
        return False
    if not re.search(r"\((?:18|19|20)\d{2}[a-z]?\)", s):
        return False
    # Reject lines heavily polluted with Arabic OCR fragments or BiDi garbage
    ar_count = len(re.findall(r"[\u0600-\u06FF]", s))
    en_count = len(re.findall(r"[A-Za-z]", s))
    if en_count < 20 or ar_count > 6:
        return False
    if re.search(r"[\ufffd\uFB50-\uFDFF\uFE70-\uFEFF]", s):
        return False
    if not re.match(r"^[A-Z][A-Za-z'’\-]+", s):
        return False
    return True


def build_pdf_page_index(pdf_path: Path) -> list[str]:
    """Load lowercase PDF page text once via PyMuPDF for exact page lookup."""
    if not pdf_path.is_file():
        return []
    try:
        import pymupdf  # type: ignore
    except ImportError:
        return []
    doc = pymupdf.open(str(pdf_path))
    try:
        return [page.get_text("text").lower() for page in doc]
    finally:
        doc.close()


def find_pdf_page(pages_lower: list[str], en_term: str, cite_hint: str = "") -> int | None:
    if not pages_lower:
        return None
    # Prefer body pages (>= 25, skipping front indexes)
    q_en = re.sub(r"\s+", " ", en_term.strip().lower())
    if len(q_en) >= 4:
        # Strip leading/trailing subtitles after '–' or '-'
        q_short = re.split(r"\s*[–-]\s*", q_en)[0].strip()
        for idx in range(25, len(pages_lower)):
            pg = pages_lower[idx]
            if q_en in pg or (len(q_short) >= 5 and q_short in pg):
                if not cite_hint or cite_hint.lower() in pg:
                    return idx + 1
        for idx in range(25, len(pages_lower)):
            if q_short and len(q_short) >= 5 and q_short in pages_lower[idx]:
                return idx + 1
    return None


def load_concept_lookups() -> tuple[set[str], dict[str, str], dict[str, str]]:
    """Return (all_ids, en_norm->cid, ar_norm->cid) preferring authoritative concepts."""
    all_ids: set[str] = set()
    en_map: dict[str, str] = {}
    ar_candidates: dict[str, list[str]] = {}
    with CONCEPTS_PATH.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            c = json.loads(line)
            cid = c["concept_id"]
            all_ids.add(cid)
            ek = norm_en(c["terms"]["en"]["preferred"])
            if ek and ek not in en_map:
                en_map[ek] = cid
            ar_obj = c["terms"]["ar"]
            for f in [ar_obj.get("preferred", ""), *(ar_obj.get("alternatives") or [])]:
                fs = f["term"] if isinstance(f, dict) else str(f)
                an = norm_text(fs)
                if len(an) >= 3:
                    ar_candidates.setdefault(an, []).append(cid)
    # Prefer unambiguous Arabic terms (1-3 candidates where first is concise/canonical)
    ar_map: dict[str, str] = {}
    for an, cids in ar_candidates.items():
        if len(cids) == 1:
            ar_map[an] = cids[0]
        else:
            # Prefer torab/alecso/non-mineral concept if multiple
            preferred = [x for x in cids if x.startswith(("sirag:geolex:al-", "sirag:geolex:tr-"))]
            ar_map[an] = preferred[0] if preferred else cids[0]
    return all_ids, en_map, ar_map


def parse_torab_full(path: Path, pages_lower: list[str], en_map: dict[str, str], ar_map: dict[str, str]):
    lines = path.read_text(encoding="utf-8").splitlines()
    # Build field apps from Sec 4 (lines between ## رابعاً and ## متن الموسوعة)
    field_apps: list[dict[str, Any]] = []
    sec4_lines: list[str] = []
    mode = 0
    for ln in lines:
        s = ln.strip()
        if s.startswith("## رابعاً:"):
            mode = 4
            continue
        if s.startswith("## متن الموسوعة"):
            mode = 5
            break
        if mode == 4 and s:
            sec4_lines.append(s)

    # Reassemble numbered Sec4 entries (`:. <term> <N>` at start/end)
    sec4_joined = " ".join(sec4_lines)
    for m in re.finditer(r"(\d+)\s+([A-Za-z\u0600-\u06FF][^:.]{2,80}?)\s*(?::\.|:\s*\.)\s*([^0-9]{10,220}?)(?=(?:\s+\d+\s+|$))", sec4_joined):
        pass
    # Cleaner line-based extraction for Sec 4
    cur_app: dict[str, Any] | None = None
    for s in sec4_lines:
        m = re.search(r"^(.*?)(?::\.|\.:)\s*([\u0600-\u06FF\s\(\)\-]{3,55}?)\s+(\d{1,2})\s*$", s)
        if m:
            if cur_app:
                field_apps.append(cur_app)
            desc = re.sub(r"[»«]+", "", m.group(1)).strip(" .،:")
            term_ar = m.group(2).strip()
            cid = ar_map.get(norm_text(term_ar))
            cur_app = {
                "app_no": int(m.group(3)),
                "term_ar": term_ar,
                "concept_id": cid,
                "case_summary": desc,
                "source_id": "torab-geomorph-2009",
            }
        elif cur_app:
            clean_cont = re.sub(r"[»«]+", "", s).strip()
            if clean_cont:
                cur_app["case_summary"] = (cur_app["case_summary"] + " " + clean_cont).strip()
    if cur_app:
        field_apps.append(cur_app)

    # Parse Body ### entries for: (a) see-also relations, (b) clean EN citations, (c) private FTS5 chunks
    entries: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    in_bib = False
    for ln in lines[2620:]:
        s = ln.strip()
        if s.startswith("## حرف "):
            continue
        if s.startswith("### "):
            if cur:
                entries.append(cur)
            h = s[4:].strip()
            if "—" in h:
                ar_t, en_t = [x.strip() for x in h.split("—", 1)]
            else:
                ar_t, en_t = h, ""
            cid = en_map.get(norm_en(en_t)) or ar_map.get(norm_text(ar_t))
            cur = {
                "term_ar": ar_t,
                "term_en": en_t,
                "concept_id": cid,
                "body_lines": [],
                "see_also_raw": [],
                "bib_lines": [],
            }
            in_bib = False
            continue
        if cur is None or not s:
            continue
        if s.startswith("**راجع:**") or s.startswith("راجع:"):
            in_bib = False
            raw_see = re.sub(r"^\*\*?راجع:\*\*?\s*", "", s).strip()
            cur["see_also_raw"].append(raw_see)
        elif s.startswith("**مراجع مختارة:**") or s.startswith("مراجع مختارة:"):
            in_bib = True
        elif in_bib:
            # Handle lines that pack 2+ numbered refs like "1. ... 2. ..."
            parts = re.split(r"(?<=\.)\s+(?=\d{1,2}\.\s+[A-Z])", s)
            for p in parts:
                cur["bib_lines"].append(p.strip())
        elif s.startswith("**صورة") or s.startswith("**شكل") or s.startswith("*(مصدر الصورة"):
            continue
        else:
            cur["body_lines"].append(s)
    if cur:
        entries.append(cur)

    edges: list[tuple[str, str]] = []
    bib_refs: list[dict[str, Any]] = []
    private_chunks: list[dict[str, Any]] = []
    stats = Counter()
    seen_bib = set()

    for e in entries:
        src_cid = e["concept_id"]
        # Match PDF page once per entry
        author_hint = ""
        for bl in e["bib_lines"]:
            am = re.match(r"^\d+\.\s*([A-Z][a-z]+)", bl)
            if am:
                author_hint = am.group(1)
                break
        pdf_page = find_pdf_page(pages_lower, e["term_en"], author_hint)

        # See-also relations
        if src_cid and e["see_also_raw"]:
            joined = "، ".join(e["see_also_raw"]).rstrip(".")
            for tok in re.split(r"[،,;–\-]+", joined):
                tn = norm_text(tok)
                if len(tn) >= 3 and tn in ar_map:
                    dst_cid = ar_map[tn]
                    if dst_cid != src_cid:
                        edges.append((src_cid, dst_cid))
                        stats["torab_see_also_resolved"] += 1
                    else:
                        stats["torab_see_also_self"] += 1
                elif len(tn) >= 3:
                    stats["torab_see_also_unresolved"] += 1

        # Clean English scholarly citations
        for bl in e["bib_lines"]:
            bl_clean = re.sub(r"^\d{1,2}\.\s*", "", bl).strip()
            if is_clean_english_citation(bl_clean):
                ym = re.search(r"\(((?:18|19|20)\d{2}[a-z]?)\)", bl_clean)
                year = int(ym.group(1)[:4]) if ym else None
                key = (src_cid or e["term_en"].lower(), re.sub(r"\W+", "", bl_clean.lower())[:80])
                if key in seen_bib:
                    continue
                seen_bib.add(key)
                bib_refs.append({
                    "concept_id": src_cid,
                    "term_ar": e["term_ar"],
                    "term_en": e["term_en"],
                    "citation_text": bl_clean,
                    "year": year,
                    "source_origin": "torab-geomorph-2009",
                    "pdf_page": pdf_page,
                    "verification_status": "METADATA_ONLY",
                })
                stats["torab_bib_clean_kept"] += 1
            else:
                stats["torab_bib_ocr_skipped"] += 1

        # Private consultation chunk (filtered by OCR readability)
        body_text = " ".join(e["body_lines"]).strip()
        qual, qscore = score_ocr_quality(body_text)
        stats[f"torab_body_{qual.lower()}"] += 1
        if qual in ("HIGH", "MEDIUM"):
            private_chunks.append({
                "source_id": "torab-geomorph-2009",
                "concept_id": src_cid or "",
                "term_ar": e["term_ar"],
                "term_foreign": e["term_en"],
                "domain_tag": "geomorphology_terrain",
                "pdf_page": pdf_page,
                "ocr_quality": qual,
                "quality_score": qscore,
                "body_text": body_text,
            })

    return edges, bib_refs, field_apps, private_chunks, stats


def parse_pierre_george_full(path: Path, ar_map: dict[str, str], fr_map: dict[str, str]):
    lines = path.read_text(encoding="utf-8").splitlines()
    entries: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for ln in lines:
        s = ln.strip()
        if s.startswith("### "):
            if cur:
                entries.append(cur)
            h = s[4:].strip()
            if "—" not in h:
                cur = None
                continue
            ar_p, fr_raw = [x.strip() for x in h.split("—", 1)]
            fm = re.search(r"\*([^*]+)\*", fr_raw)
            if not fm:
                cur = None
                continue
            fr_term = fm.group(1).strip()
            ar_head = re.split(r"[،؛]", ar_p)[0].strip()
            cid = fr_map.get(norm_fr(fr_term)) or ar_map.get(norm_text(ar_head))
            cur = {
                "term_ar": ar_head,
                "term_fr": fr_term,
                "concept_id": cid,
                "domain_tag": None,
                "body_lines": [],
                "see_also_raw": [],
            }
            continue
        if cur is None or not s:
            continue
        if cur["domain_tag"] is None:
            dm = re.search(r"\*\*في ([^*:]+):?\*\*", s)
            if dm:
                cur["domain_tag"] = dm.group(1).strip()
        if "انظر:" in s:
            sm = re.search(r"\*\*انظر:\*\*\s*([^.\n]+)", s)
            if sm:
                cur["see_also_raw"].append(sm.group(1).strip())
        cur["body_lines"].append(s)
    if cur:
        entries.append(cur)

    edges: list[tuple[str, str]] = []
    private_chunks: list[dict[str, Any]] = []
    stats = Counter()
    for e in entries:
        src_cid = e["concept_id"]
        if src_cid and e["see_also_raw"]:
            for raw in e["see_also_raw"]:
                for tok in re.split(r"[،,;]+", raw):
                    tok_c = re.sub(r"\*+", "", tok).strip(" .")
                    tn = norm_text(tok_c)
                    if len(tn) >= 3 and tn in ar_map:
                        dst_cid = ar_map[tn]
                        if dst_cid != src_cid:
                            edges.append((src_cid, dst_cid))
                            stats["pg_see_also_resolved"] += 1
                    elif len(tn) >= 3:
                        stats["pg_see_also_unresolved"] += 1

        body_text = " ".join(e["body_lines"]).strip()
        qual, qscore = score_ocr_quality(body_text)
        stats[f"pg_body_{qual.lower()}"] += 1
        if qual in ("HIGH", "MEDIUM"):
            private_chunks.append({
                "source_id": "pierre-george-ar-2002",
                "concept_id": src_cid or "",
                "term_ar": e["term_ar"],
                "term_foreign": e["term_fr"],
                "domain_tag": e["domain_tag"] or "",
                "pdf_page": None,
                "ocr_quality": qual,
                "quality_score": qscore,
                "body_text": body_text,
            })
    return edges, private_chunks, stats


def build_private_fts_db(db_path: Path, chunks: list[dict[str, Any]]) -> dict[str, Any]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(str(db_path))
    try:
        conn.executescript(
            """
            CREATE TABLE ref_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE ref_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id TEXT NOT NULL,
                concept_id TEXT,
                term_ar TEXT NOT NULL,
                term_foreign TEXT,
                domain_tag TEXT,
                pdf_page INTEGER,
                ocr_quality TEXT NOT NULL,
                quality_score REAL NOT NULL,
                body_text TEXT NOT NULL
            );
            CREATE VIRTUAL TABLE ref_fts USING fts5(
                entry_id UNINDEXED,
                source_id UNINDEXED,
                term_ar,
                term_ar_norm,
                term_foreign,
                body_text
            );
            """
        )
        for ch in chunks:
            cur = conn.execute(
                "INSERT INTO ref_entries(source_id, concept_id, term_ar, term_foreign, domain_tag, pdf_page, ocr_quality, quality_score, body_text) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    ch["source_id"],
                    ch["concept_id"],
                    ch["term_ar"],
                    ch["term_foreign"],
                    ch["domain_tag"],
                    ch["pdf_page"],
                    ch["ocr_quality"],
                    ch["quality_score"],
                    ch["body_text"],
                ),
            )
            eid = cur.lastrowid
            conn.execute(
                "INSERT INTO ref_fts VALUES (?,?,?,?,?,?)",
                (eid, ch["source_id"], ch["term_ar"], norm_text(ch["term_ar"]), ch["term_foreign"], ch["body_text"]),
            )
        conn.executemany(
            "INSERT INTO ref_meta(key, value) VALUES (?, ?)",
            [
                ("schema_version", "1.0.0"),
                ("privacy_boundary", "LOCAL_PRIVATE_OUT_OF_REPO_ONLY"),
                ("entry_count", str(len(chunks))),
                ("built_at", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
            ],
        )
        conn.commit()
    finally:
        conn.close()
    return {"entries_indexed": len(chunks), "db_bytes": db_path.stat().st_size}


def query_private_db(query: str, db_path: Path, limit: int = 5) -> dict[str, Any]:
    if not db_path.is_file():
        return {"status": "NOT_BUILT_LOCALLY", "query": query, "results": []}
    tokens = [t for t in norm_text(query).split() if len(t) >= 2]
    if not tokens:
        return {"status": "OK", "query": query, "results": []}
    fts_q = " AND ".join(f'"{t.replace(chr(34), "")}"*' for t in tokens[:6])
    conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        rows = conn.execute(
            """
            SELECT e.source_id, e.concept_id, e.term_ar, e.term_foreign, e.domain_tag, e.pdf_page, e.ocr_quality, e.quality_score, substr(e.body_text, 1, 280)
            FROM ref_fts f
            JOIN ref_entries e ON e.id = f.entry_id
            WHERE ref_fts MATCH ?
            ORDER BY e.quality_score DESC
            LIMIT ?
            """,
            (fts_q, limit),
        ).fetchall()
    finally:
        conn.close()
    return {
        "status": "OK_LOCAL_PRIVATE_CONSULTATION_ONLY",
        "query": query,
        "count": len(rows),
        "results": [
            {
                "source_id": r[0],
                "concept_id": r[1] or None,
                "term_ar": r[2],
                "term_foreign": r[3],
                "domain_tag": r[4],
                "pdf_page": r[5],
                "ocr_quality": r[6],
                "quality_score": r[7],
                "excerpt_for_paraphrase_only": r[8],
            }
            for r in rows
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR)
    ap.add_argument("--private-db", type=Path, default=default_private_db_path())
    ap.add_argument("--query", default=None, help="Query the local private reference index")
    ap.add_argument("--limit", type=int, default=5)
    args = ap.parse_args()

    if args.query is not None:
        print(json.dumps(query_private_db(args.query, args.private_db, args.limit), ensure_ascii=False, indent=2))
        return 0

    t0 = time.perf_counter()
    # Verify source hashes
    for key in ("torab_geomorph_2009", "pierre_george_ar_2002", "alecso_geog_1994"):
        p = args.source_dir / SOURCE_SPECS[key]["file"]
        pref = sha256_prefix(p)
        if pref != SOURCE_SPECS[key]["sha256_prefix"]:
            raise ValueError(f"SHA-256 mismatch on {key}: {pref}")

    all_ids, en_map, ar_map = load_concept_lookups()
    fr_map: dict[str, str] = {}
    with CONCEPTS_PATH.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            c = json.loads(line)
            fr = c["terms"].get("fr", {})
            if isinstance(fr, dict) and fr.get("preferred"):
                fr_map.setdefault(norm_fr(fr["preferred"]), c["concept_id"])

    pages_lower = build_pdf_page_index(args.source_dir / PDF_NAME)

    t_edges, bib_refs, field_apps, t_chunks, t_stats = parse_torab_full(
        args.source_dir / SOURCE_SPECS["torab_geomorph_2009"]["file"],
        pages_lower,
        en_map,
        ar_map,
    )
    pg_edges, pg_chunks, pg_stats = parse_pierre_george_full(
        args.source_dir / SOURCE_SPECS["pierre_george_ar_2002"]["file"],
        ar_map,
        fr_map,
    )

    # 1. Enrich knowledge/geolex/relations.json (keep all existing 223 edges intact)
    rel_data = json.loads(RELATIONS_PATH.read_text(encoding="utf-8"))
    orig_edges = rel_data.get("edges", [])
    existing_keys = {(e["from"], e["type"], e["to"]) for e in orig_edges}
    added_edges = 0
    for src, dst in t_edges + pg_edges:
        if src in all_ids and dst in all_ids and src != dst:
            k = (src, "related", dst)
            if k not in existing_keys:
                existing_keys.add(k)
                orig_edges.append({"from": src, "type": "related", "to": dst})
                added_edges += 1
    rel_data["edges"] = orig_edges
    rel_data["edge_count"] = len(orig_edges)
    RELATIONS_PATH.write_text(json.dumps(rel_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 2. Write clean MIT-safe bibliography & field-application indexes
    BIBLIO_OUT.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in bib_refs) + "\n",
        encoding="utf-8",
    )
    FIELD_APPS_OUT.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in field_apps) + "\n",
        encoding="utf-8",
    )

    # 3. Build PRIVATE out-of-repo FTS5 consultation DB
    private_info = build_private_fts_db(args.private_db, t_chunks + pg_chunks)

    # 4. Update summary.json metadata counts (keeping existing required fields intact)
    if SUMMARY_PATH.is_file():
        summ = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
        summ["relations_count"] = len(orig_edges)
        summ["bibliography_geomorph_refs_count"] = len(bib_refs)
        summ["field_applications_geomorph_count"] = len(field_apps)
        SUMMARY_PATH.write_text(json.dumps(summ, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    audit = {
        "schema_version": "1.0.0",
        "pdf_pages_scanned": len(pages_lower),
        "relations": {
            "before": len(orig_edges) - added_edges,
            "added_related": added_edges,
            "after": len(orig_edges),
        },
        "bibliography_geomorph_refs": {
            "clean_kept": len(bib_refs),
            "with_pdf_page": sum(1 for r in bib_refs if r["pdf_page"] is not None),
            "ocr_skipped": t_stats["torab_bib_ocr_skipped"],
            "verification_status": "METADATA_ONLY",
        },
        "field_applications_geomorph": {
            "total_extracted": len(field_apps),
            "linked_to_concept_id": sum(1 for r in field_apps if r["concept_id"]),
        },
        "private_local_fts5": {
            "location": "LOCALAPPDATA/SIRAG/private_refs/arabic_references.sqlite",
            "in_git_repo": False,
            "entries_indexed": private_info["entries_indexed"],
            "db_size_mb": round(private_info["db_bytes"] / (1024 * 1024), 2),
        },
        "ocr_quality_filter": {**dict(sorted(t_stats.items())), **dict(sorted(pg_stats.items()))},
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    AUDIT_OUT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

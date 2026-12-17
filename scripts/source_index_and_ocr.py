#!/usr/bin/env python3
"""SIRAG Phase 14 (P14.06 / P14-CI-04) — Project-Isolated SQLite/FTS5 Source Library & Local Tesseract OCR Bridge.

Indexes authorized local DOCX/PDF/TXT/MD reference sources with provenance, SHA-256,
access levels (FULLTEXT_COMPARED / ABSTRACT_ONLY / METADATA_ONLY / SOURCE_INACCESSIBLE),
per-page OCR confidence tagging (OCR_LOW_CONFIDENCE), deduplication, and explicit index purge.
Zero unauthorized network calls; never transmits unpublished manuscripts externally.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_for_fts(text: str) -> str:
    s = re.sub(r"[\u0640\u064B-\u065F\u0670]", "", text or "")
    s = re.sub(r"[أإآٱ]", "ا", s).replace("ى", "ي")
    return s


def find_tesseract_binary() -> str | None:
    hit = shutil.which("tesseract")
    if hit:
        return hit
    for cand in (
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR" / "tesseract.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "SIRAG" / "tools" / "tesseract" / "tesseract.exe",
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    ):
        if cand.is_file():
            return str(cand)
    return None


def ocr_image_with_tesseract(image_path: Path, langs: str = "ara+eng+fra", tesseract_bin: str | None = None) -> dict[str, Any]:
    """Run local Tesseract OCR returning text and mean word confidence [0, 1]."""
    tbin = tesseract_bin or find_tesseract_binary()
    if not tbin:
        return {"status": "OCR_UNAVAILABLE", "text": "", "confidence": 0.0, "low_confidence": True}
    cmd = [tbin, str(image_path), "stdout", "-l", langs, "--psm", "6", "tsv"]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if proc.returncode != 0:
        return {"status": "OCR_FAILED", "text": "", "confidence": 0.0, "low_confidence": True, "stderr": proc.stderr[:200]}
    words = []
    confs = []
    for line in proc.stdout.splitlines()[1:]:
        parts = line.split("\t")
        if len(parts) < 12:
            continue
        txt = parts[11].strip()
        try:
            c = float(parts[10])
        except ValueError:
            c = -1.0
        if txt and c >= 0:
            words.append(txt)
            confs.append(c / 100.0)
    mean_conf = round(sum(confs) / len(confs), 4) if confs else 0.0
    return {
        "status": "OCR_OK",
        "text": " ".join(words),
        "confidence": mean_conf,
        "word_count": len(words),
        "low_confidence": mean_conf < 0.80 or len(words) == 0,
    }


def _import_ocr_router():
    root = Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from adapters.ocr.ocr_router import list_available_ocr_engines, ocr_image
    return list_available_ocr_engines, ocr_image


def extract_source_pages(
    path: Path,
    *,
    enable_ocr: bool = False,
    ocr_langs: str = "ara+eng+fra",
    ocr_engine: str = "auto",
    ocr_profile: str = "auto",
    waraqa_model: str = "v1",
) -> dict[str, Any]:
    """Extract per-page text from DOCX, PDF (with optional hybrid local OCR for scanned pages), TXT, or MD."""
    ext = path.suffix.lower()
    pages: list[dict[str, Any]] = []
    method = "NATIVE_TEXT"
    ocr_confs: list[float] = []
    unreadable_pages: list[int] = []
    ocr_engines_used: set[str] = set()

    if ext == ".pdf":
        import pymupdf as fitz
        tbin = find_tesseract_binary() if enable_ocr else None
        if enable_ocr:
            list_engines_fn, router_ocr_fn = _import_ocr_router()
            avail = list_engines_fn(waraqa_model)
            has_any_ocr = bool(avail.get("any_ready")) or bool(tbin)
        else:
            router_ocr_fn = None
            has_any_ocr = False
        with fitz.open(str(path)) as doc:
            for idx, page in enumerate(doc, start=1):
                txt = (page.get_text("text") or "").strip()
                if len(txt) >= 15:
                    pages.append({"page_no": idx, "text": txt, "method": "NATIVE_TEXT", "confidence": 1.0, "low_confidence": False})
                elif enable_ocr and has_any_ocr and router_ocr_fn is not None:
                    with tempfile.TemporaryDirectory(prefix="sirag-ocr-") as td:
                        img_path = Path(td) / f"page_{idx}.png"
                        pix = page.get_pixmap(dpi=220)
                        pix.save(str(img_path))
                        if ocr_engine == "tesseract":
                            res = ocr_image_with_tesseract(img_path, langs=ocr_langs, tesseract_bin=tbin)
                            res.setdefault("engine", "tesseract")
                        else:
                            res = router_ocr_fn(
                                img_path,
                                langs=ocr_langs,
                                engine=ocr_engine,
                                profile=ocr_profile,
                                waraqa_model=waraqa_model,
                                tesseract_bin=tbin,
                            )
                    method = "OCR" if not any(p["method"] == "NATIVE_TEXT" for p in pages) else "MIXED_NATIVE_OCR"
                    if res["status"] == "OCR_OK" and (res.get("text") or "").strip():
                        used_eng = str(res.get("engine") or "tesseract")
                        ocr_engines_used.add(used_eng)
                        conf_val = res.get("confidence")
                        if isinstance(conf_val, (int, float)):
                            ocr_confs.append(float(conf_val))
                        pages.append({
                            "page_no": idx,
                            "text": res["text"],
                            "method": "OCR",
                            "ocr_engine": used_eng,
                            "parts": res.get("parts") or {},
                            "confidence": float(conf_val) if isinstance(conf_val, (int, float)) else 0.0,
                            "confidence_semantics": res.get("confidence_semantics"),
                            "low_confidence": bool(res.get("low_confidence", False)),
                        })
                    else:
                        unreadable_pages.append(idx)
                        pages.append({"page_no": idx, "text": "", "method": "NONE", "confidence": 0.0, "low_confidence": True})
                else:
                    unreadable_pages.append(idx)
                    pages.append({"page_no": idx, "text": "", "method": "NONE", "confidence": 0.0, "low_confidence": True})
    elif ext == ".docx":
        from docx import Document
        doc = Document(str(path))
        full = "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())
        pages.append({"page_no": 1, "text": full, "method": "NATIVE_TEXT", "confidence": 1.0, "low_confidence": False})
    else:
        txt = path.read_text(encoding="utf-8", errors="replace").strip()
        pages.append({"page_no": 1, "text": txt, "method": "NATIVE_TEXT", "confidence": 1.0, "low_confidence": False})

    total_words = sum(len(re.findall(r"\S+", p["text"])) for p in pages)
    readable_pages = sum(1 for p in pages if p["text"].strip())
    mean_ocr_conf = round(sum(ocr_confs) / len(ocr_confs), 4) if ocr_confs else None
    access_level = "FULLTEXT_COMPARED" if readable_pages > 0 and total_words > 0 else "SOURCE_INACCESSIBLE"

    return {
        "source_id": path.name,
        "path": str(path),
        "sha256": file_sha256(path),
        "access_level": access_level,
        "extraction_method": method if readable_pages > 0 else "NONE",
        "ocr_engines_used": sorted(ocr_engines_used),
        "ocr_confidence": mean_ocr_conf,
        "total_pages": len(pages),
        "readable_pages": readable_pages,
        "unreadable_pages": unreadable_pages,
        "words_indexed": total_words,
        "pages": pages,
    }


def init_source_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS sources (
            source_id TEXT PRIMARY KEY,
            sha256 TEXT UNIQUE NOT NULL,
            path TEXT NOT NULL,
            origin TEXT DEFAULT 'local_authorized',
            license TEXT DEFAULT 'UNSPECIFIED_LOCAL',
            rights_status TEXT DEFAULT 'LOCAL_PROJECT_ONLY',
            doi TEXT,
            isbn TEXT,
            edition TEXT,
            accessed_at TEXT NOT NULL,
            access_level TEXT NOT NULL,
            extraction_method TEXT NOT NULL,
            ocr_confidence REAL,
            total_pages INTEGER NOT NULL,
            readable_pages INTEGER NOT NULL,
            words_indexed INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS source_pages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id TEXT NOT NULL,
            page_no INTEGER NOT NULL,
            method TEXT NOT NULL,
            confidence REAL NOT NULL,
            low_confidence INTEGER NOT NULL,
            text_original TEXT NOT NULL,
            text_normalized TEXT NOT NULL,
            FOREIGN KEY(source_id) REFERENCES sources(source_id) ON DELETE CASCADE
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS source_pages_fts USING fts5(
            source_id UNINDEXED,
            page_no UNINDEXED,
            text_normalized
        );
        """
    )
    return conn


def index_source_folder(
    folder: Path,
    db_path: Path,
    *,
    enable_ocr: bool = False,
    ocr_langs: str = "ara+eng+fra",
    ocr_engine: str = "auto",
    ocr_profile: str = "auto",
    waraqa_model: str = "v1",
) -> dict[str, Any]:
    conn = init_source_db(db_path)
    indexed = []
    dedup_skipped = []
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        for fp in sorted(folder.rglob("*")):
            if not fp.is_file() or fp.suffix.lower() not in (".pdf", ".docx", ".txt", ".md"):
                continue
            sha = file_sha256(fp)
            existing = conn.execute("SELECT source_id FROM sources WHERE sha256 = ?", (sha,)).fetchone()
            if existing:
                dedup_skipped.append({"file": fp.name, "duplicate_of": existing[0], "sha256": sha})
                continue
            rec = extract_source_pages(
                fp,
                enable_ocr=enable_ocr,
                ocr_langs=ocr_langs,
                ocr_engine=ocr_engine,
                ocr_profile=ocr_profile,
                waraqa_model=waraqa_model,
            )
            conn.execute(
                """INSERT OR REPLACE INTO sources
                   (source_id, sha256, path, accessed_at, access_level, extraction_method,
                    ocr_confidence, total_pages, readable_pages, words_indexed)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    rec["source_id"], rec["sha256"], rec["path"], now,
                    rec["access_level"], rec["extraction_method"], rec["ocr_confidence"],
                    rec["total_pages"], rec["readable_pages"], rec["words_indexed"],
                ),
            )
            for pg in rec["pages"]:
                norm = normalize_for_fts(pg["text"])
                conn.execute(
                    """INSERT INTO source_pages
                       (source_id, page_no, method, confidence, low_confidence, text_original, text_normalized)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (rec["source_id"], pg["page_no"], pg["method"], pg["confidence"], 1 if pg["low_confidence"] else 0, pg["text"], norm),
                )
                if norm.strip():
                    conn.execute(
                        "INSERT INTO source_pages_fts (source_id, page_no, text_normalized) VALUES (?, ?, ?)",
                        (rec["source_id"], pg["page_no"], norm),
                    )
            indexed.append({
                "source_id": rec["source_id"],
                "sha256": rec["sha256"],
                "access_level": rec["access_level"],
                "extraction_method": rec["extraction_method"],
                "ocr_confidence": rec["ocr_confidence"],
                "total_pages": rec["total_pages"],
                "readable_pages": rec["readable_pages"],
                "words_indexed": rec["words_indexed"],
            })
        conn.commit()
    finally:
        conn.close()
    return {
        "schema_version": "1.0.0",
        "status_v14": "PASS",
        "db_path": str(db_path),
        "indexed_count": len(indexed),
        "dedup_skipped_count": len(dedup_skipped),
        "sources": indexed,
        "dedup_skipped": dedup_skipped,
    }


def query_source_index(db_path: Path, query: str, limit: int = 10) -> list[dict[str, Any]]:
    conn = sqlite3.connect(str(db_path))
    try:
        q = normalize_for_fts(query)
        rows = conn.execute(
            """SELECT f.source_id, f.page_no, p.method, p.confidence, p.low_confidence,
                      substr(p.text_original, 1, 240)
               FROM source_pages_fts f
               JOIN source_pages p ON p.source_id = f.source_id AND p.page_no = f.page_no
               WHERE source_pages_fts MATCH ?
               LIMIT ?""",
            (q, limit),
        ).fetchall()
        return [
            {
                "source_id": r[0],
                "page_no": r[1],
                "extraction_method": r[2],
                "confidence": r[3],
                "ocr_low_confidence": bool(r[4]),
                "excerpt": r[5],
            }
            for r in rows
        ]
    finally:
        conn.close()


def purge_source_index(db_path: Path) -> dict[str, Any]:
    if db_path.is_file():
        db_path.unlink()
        return {"status": "PURGED", "db_path": str(db_path), "exists": False}
    return {"status": "ALREADY_ABSENT", "db_path": str(db_path), "exists": False}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG P14.06 Project Source Library & Local OCR Index")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_idx = sub.add_parser("index")
    p_idx.add_argument("folder", type=Path)
    p_idx.add_argument("--db", type=Path, required=True)
    p_idx.add_argument("--ocr", action="store_true")
    p_idx.add_argument("--langs", default="ara+eng+fra")
    p_idx.add_argument("--ocr-engine", default="auto", choices=["auto", "waraqa", "waraqa-py", "waraqa-rs", "paddleocr-vl", "tesseract"])
    p_idx.add_argument("--ocr-profile", default="auto", choices=["auto", "arabic_turath", "scientific_complex", "multilingual_light"])
    p_idx.add_argument("--waraqa-model", default="v1", choices=["v1", "v1-int8"])
    p_q = sub.add_parser("query")
    p_q.add_argument("--db", type=Path, required=True)
    p_q.add_argument("text")
    p_purge = sub.add_parser("purge")
    p_purge.add_argument("--db", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.cmd == "index":
        print(json.dumps(index_source_folder(
            args.folder,
            args.db,
            enable_ocr=args.ocr,
            ocr_langs=args.langs,
            ocr_engine=args.ocr_engine,
            ocr_profile=args.ocr_profile,
            waraqa_model=args.waraqa_model,
        ), ensure_ascii=False, indent=2))
    elif args.cmd == "query":
        print(json.dumps(query_source_index(args.db, args.text), ensure_ascii=False, indent=2))
    elif args.cmd == "purge":
        print(json.dumps(purge_source_index(args.db), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

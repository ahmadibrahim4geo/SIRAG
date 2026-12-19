# -*- coding: utf-8 -*-
"""SIRAG Local Page-Marked Paper Corpus & SQLite FTS5 Retrieval Engine (S2 + R5).

Converts authorized local documents to page-marked Markdown (`<!-- page: N -->`),
grades extraction quality (`good | tables-poor | math-poor | scan-poor`), routes
`scan-poor` documents to SIRAG's hybrid offline OCR (`adapters/ocr/ocr_router.py`),
and builds a local SQLite FTS5 (BM25 + optional RRF) index with zero external
network calls. Core Markdown/text indexing requires Python 3.9+ stdlib only;
PDF parsing uses optional `pymupdf4llm` or `pypdf` when installed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

_PAGE_RE = re.compile(r"<!--\s*page\s*:\s*(\d+)\s*-->", re.IGNORECASE)


def grade_pages(pages: list[str]) -> dict[str, Any]:
    if not pages:
        return {"grade": "scan-poor", "avg_chars_per_page": 0.0, "empty_pages": 0, "ocr_recommended": True}
    lengths = [len(p.strip()) for p in pages]
    avg = sum(lengths) / max(1, len(lengths))
    empty = sum(1 for n in lengths if n < 40)
    garbled = sum(p.count("\ufffd") for p in pages)
    math_symbols = sum(len(re.findall(r"[∑∫√±≈≠≤≥αβγδσμ]", p)) for p in pages)
    pipe_lines = sum(1 for p in pages for line in p.splitlines() if line.count("|") >= 2)

    if avg < 80 or (empty / len(pages)) >= 0.4:
        grade = "scan-poor"
        ocr_rec = True
    elif garbled >= 10:
        grade = "math-poor"
        ocr_rec = True
    elif math_symbols > 0 and "??" in " ".join(pages):
        grade = "math-poor"
        ocr_rec = False
    elif pipe_lines == 0 and any("table " in p.lower() or "جدول" in p for p in pages):
        grade = "tables-poor"
        ocr_rec = False
    else:
        grade = "good"
        ocr_rec = False

    return {
        "grade": grade,
        "pages": len(pages),
        "avg_chars_per_page": round(avg, 2),
        "empty_pages": empty,
        "garbled_chars": garbled,
        "ocr_recommended": ocr_rec,
        "ocr_route": "adapters/ocr/ocr_router.py" if ocr_rec else None,
    }


def convert_to_page_marked_markdown(path: Path) -> dict[str, Any]:
    suffix = path.suffix.lower()
    raw_bytes = path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    if suffix in (".md", ".txt"):
        text = raw_bytes.decode("utf-8", errors="replace")
        if not _PAGE_RE.search(text):
            text = f"<!-- page: 1 -->\n{text}"
        pages = [m.strip() for m in _PAGE_RE.split(text)[2::2]] if _PAGE_RE.search(text) else [text]
        quality = grade_pages(pages)
        return {
            "source_path": str(path),
            "source_sha256": sha256,
            "engine": "passthrough_text",
            "markdown": text,
            "quality": quality,
        }

    if suffix == ".pdf":
        pages_out: list[str] = []
        engine = "unavailable"
        try:
            import pypdf  # type: ignore

            reader = pypdf.PdfReader(str(path))
            for idx, page in enumerate(reader.pages, start=1):
                txt = page.extract_text() or ""
                pages_out.append(txt)
            engine = "pypdf"
        except Exception:
            return {
                "source_path": str(path),
                "source_sha256": sha256,
                "engine": "BLOCKED_MISSING_PDF_LIB",
                "markdown": "",
                "quality": {"grade": "scan-poor", "ocr_recommended": True, "ocr_route": "adapters/ocr/ocr_router.py"},
                "status": "BLOCKED",
                "reason": "Install optional pypdf/pymupdf4llm or invoke adapters/ocr/ocr_router.py for PDF extraction.",
            }

        quality = grade_pages(pages_out)
        md_parts = [f"<!-- page: {i} -->\n{p.strip()}" for i, p in enumerate(pages_out, start=1)]
        return {
            "source_path": str(path),
            "source_sha256": sha256,
            "engine": engine,
            "markdown": "\n\n".join(md_parts),
            "quality": quality,
        }

    raise ValueError(f"Unsupported local corpus document extension: {suffix}")


def _chunk_page_markdown(doc_id: str, markdown_text: str, max_chars: int = 1200) -> list[dict[str, Any]]:
    matches = list(_PAGE_RE.finditer(markdown_text))
    page_pairs: list[tuple[int, str]] = []
    if not matches:
        page_pairs.append((1, markdown_text))
    else:
        for idx, m in enumerate(matches):
            pno = int(m.group(1))
            start = m.end()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(markdown_text)
            page_pairs.append((pno, markdown_text[start:end]))

    chunks: list[dict[str, Any]] = []
    chunk_idx = 0
    for pno, body in page_pairs:
        paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        buf = ""
        for para in paras:
            if buf and len(buf) + len(para) + 2 > max_chars:
                chunk_idx += 1
                chunks.append({"doc_id": doc_id, "page": pno, "chunk_index": chunk_idx, "text": buf})
                buf = para
            else:
                buf = f"{buf}\n\n{para}".strip()
        if buf:
            chunk_idx += 1
            chunks.append({"doc_id": doc_id, "page": pno, "chunk_index": chunk_idx, "text": buf})
    return chunks


def open_corpus_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS documents (
            doc_id TEXT PRIMARY KEY,
            source_path TEXT,
            source_sha256 TEXT,
            quality_grade TEXT,
            ocr_recommended INTEGER
        )
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
            doc_id UNINDEXED,
            page UNINDEXED,
            chunk_index UNINDEXED,
            content,
            tokenize='unicode61'
        )
        """
    )
    conn.commit()
    return conn


def index_documents(db_path: Path, documents: list[dict[str, Any]]) -> dict[str, Any]:
    conn = open_corpus_db(db_path)
    try:
        indexed_docs = 0
        indexed_chunks = 0
        for doc in documents:
            doc_id = str(doc.get("doc_id") or Path(str(doc.get("source_path", "doc"))).stem)
            md = str(doc.get("markdown") or "")
            if not md and doc.get("source_path"):
                conv = convert_to_page_marked_markdown(Path(doc["source_path"]))
                md = conv["markdown"]
                sha = conv["source_sha256"]
                q = conv["quality"]
            else:
                sha = str(doc.get("source_sha256") or hashlib.sha256(md.encode("utf-8")).hexdigest())
                pages = [m.strip() for m in _PAGE_RE.split(md)[2::2]] if _PAGE_RE.search(md) else [md]
                q = grade_pages(pages)

            conn.execute("DELETE FROM chunks_fts WHERE doc_id = ?", (doc_id,))
            conn.execute(
                "INSERT OR REPLACE INTO documents(doc_id, source_path, source_sha256, quality_grade, ocr_recommended) VALUES (?,?,?,?,?)",
                (doc_id, str(doc.get("source_path") or ""), sha, q["grade"], 1 if q.get("ocr_recommended") else 0),
            )
            chunks = _chunk_page_markdown(doc_id, md)
            for ch in chunks:
                conn.execute(
                    "INSERT INTO chunks_fts(doc_id, page, chunk_index, content) VALUES (?,?,?,?)",
                    (ch["doc_id"], ch["page"], ch["chunk_index"], ch["text"]),
                )
            indexed_docs += 1
            indexed_chunks += len(chunks)
        conn.commit()
        return {"status": "INDEXED", "db_path": str(db_path), "documents_indexed": indexed_docs, "chunks_indexed": indexed_chunks}
    finally:
        conn.close()


def _sanitize_fts_query(query: str) -> str:
    tokens = [t for t in re.findall(r"[\w\u0600-\u06FF-]+", str(query or "")) if len(t) >= 2]
    if not tokens:
        return ""
    return " OR ".join(f'"{t}"' for t in tokens[:20])


def query_corpus(db_path: Path, query: str, *, limit: int = 10) -> dict[str, Any]:
    fts_q = _sanitize_fts_query(query)
    if not fts_q:
        return {"status": "EMPTY_QUERY", "hits": []}
    conn = open_corpus_db(db_path)
    try:
        rows = conn.execute(
            """
            SELECT c.doc_id, c.page, c.chunk_index, c.content, bm25(chunks_fts) AS rank, d.quality_grade, d.source_sha256
            FROM chunks_fts c
            LEFT JOIN documents d ON d.doc_id = c.doc_id
            WHERE chunks_fts MATCH ?
            ORDER BY rank ASC
            LIMIT ?
            """,
            (fts_q, max(1, min(50, int(limit)))),
        ).fetchall()
        hits = [
            {
                "doc_id": r[0],
                "page": int(r[1]),
                "chunk_index": int(r[2]),
                "excerpt": r[3][:500],
                "bm25_score": round(float(r[4]), 4),
                "quality_grade": r[5],
                "source_sha256": r[6],
            }
            for r in rows
        ]
        return {"status": "OK", "query": query, "fts_query": fts_q, "hits_count": len(hits), "hits": hits}
    finally:
        conn.close()


def reciprocal_rank_fusion(rankings: list[list[str]], k: int = 60) -> list[dict[str, Any]]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, item_id in enumerate(ranking, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)
    return [{"id": k_id, "rrf_score": round(v, 6)} for k_id, v in sorted(scores.items(), key=lambda x: (-x[1], x[0]))]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG Local Page-Marked Paper Corpus Engine")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        payload = json.loads(sys.stdin.read() or "{}")
        act = payload.get("action")
        if act == "convert":
            res = convert_to_page_marked_markdown(Path(payload["source_path"]))
        elif act == "index":
            res = index_documents(Path(payload["db_path"]), payload.get("documents") or [])
        elif act == "query":
            res = query_corpus(Path(payload["db_path"]), str(payload.get("query") or ""), limit=int(payload.get("limit", 10)))
        else:
            raise ValueError(f"Unsupported local_paper_corpus action: {act}")
        print(json.dumps(res, ensure_ascii=False))
        return 0
    ap.error("Use --stdin-json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

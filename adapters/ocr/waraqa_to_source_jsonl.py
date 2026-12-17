"""Convert authorized local Waraqa per-page JSONL output into Shamela-compatible provenance JSONL.

Honesty & Anti-Fabrication Gate:
  - Always tags converted records as `digitization: "ocr_waraqa_unverified"` and `verified_sample: False`
    so `scripts/shamela_bridge.py` classifies them strictly as Tier `S3` until human spot-checking verifies
    an edition sample.
  - Never fabricates S1/S2 vocalization authority or overwrites existing files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

VALID_TRACKS = frozenset((
    "grammar_morphology",
    "rhetoric_style",
    "lexicon_vocalization",
    "historical_geography_toponyms",
    "research",
))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def convert_waraqa_jsonl_to_shamela_draft(
    waraqa_jsonl: str | Path,
    output_jsonl: str | Path,
    *,
    book_id: str,
    title: str,
    author: str,
    edition: str,
    part: str = "1",
    track: str = "research",
    license_label: str = "LOCAL_AUTHORIZED_OCR_DRAFT",
    terms_url: str = "https://example.invalid/local-authorized-copy",
    source_pdf_sha256: str | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Build a Shamela-bridge-compatible S3 JSONL draft from Waraqa per-page JSONL."""
    if track not in VALID_TRACKS:
        raise ValueError(f"Unsupported track: {track}")
    for label, val in (("book_id", book_id), ("title", title), ("author", author), ("edition", edition), ("part", part)):
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"Non-empty {label} is required")

    src = Path(waraqa_jsonl).resolve(strict=True)
    if src.is_symlink() or not src.is_file():
        raise ValueError("Expected a regular local Waraqa JSONL file")
    dst = Path(output_jsonl)
    if dst.exists() and not overwrite:
        raise ValueError("Output JSONL already exists; overwrite forbidden without overwrite=True")

    input_sha = _sha256_file(src)
    rows_out: list[dict[str, Any]] = []
    skipped_empty = 0

    with src.open("r", encoding="utf-8-sig") as fh:
        for idx, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            raw = json.loads(line)
            if not isinstance(raw, dict):
                raise ValueError(f"Line {idx} is not a JSON object")
            page_no = str(raw.get("page_number") or raw.get("page") or idx)
            parts = raw.get("parts") if isinstance(raw.get("parts"), dict) else {}
            text = str(raw.get("text") or parts.get("body") or "").strip()
            footnotes = str(parts.get("footnotes") or "").strip()
            if not text and not footnotes:
                skipped_empty += 1
                continue
            combined = text if not footnotes else f"{text}\n\n[حاشية OCR]: {footnotes}".strip()
            rows_out.append({
                "book_id": book_id.strip(),
                "title": title.strip(),
                "author": author.strip(),
                "edition": edition.strip(),
                "part": part.strip(),
                "page": page_no,
                "track": track,
                "text": combined,
                "ocr_parts": {
                    "body": text,
                    "footnotes": footnotes,
                    "engine": str(raw.get("engine") or "waraqa"),
                },
                "rights": {
                    "local_text_search": True,
                    "license": license_label,
                    "terms_url": terms_url,
                    "excerpt_max_chars": 500,
                },
                "quality_review": {
                    "digitization": "ocr_waraqa_unverified",
                    "verified_sample": False,
                    "explicit_vocalization": False,
                    "locator": f"waraqa_jsonl:line={idx},page={page_no}",
                    "source_jsonl_sha256": input_sha,
                    "source_pdf_sha256": source_pdf_sha256,
                },
            })

    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8", newline="\n") as out:
        for row in rows_out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")

    return {
        "status": "PASS_S3_DRAFT_CREATED",
        "quality_tier": "S3",
        "input_sha256": input_sha,
        "output_path": str(dst),
        "output_sha256": _sha256_file(dst),
        "records_written": len(rows_out),
        "skipped_empty_pages": skipped_empty,
        "limitations": "Records are strictly tagged S3 (ocr_waraqa_unverified). Human sample verification is required before vocalization/S1-S2 use.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("waraqa_jsonl", type=Path)
    ap.add_argument("output_jsonl", type=Path)
    ap.add_argument("--book-id", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--author", required=True)
    ap.add_argument("--edition", required=True)
    ap.add_argument("--part", default="1")
    ap.add_argument("--track", default="research", choices=sorted(VALID_TRACKS))
    ap.add_argument("--source-pdf-sha256", default=None)
    args = ap.parse_args(argv)
    res = convert_waraqa_jsonl_to_shamela_draft(
        args.waraqa_jsonl,
        args.output_jsonl,
        book_id=args.book_id,
        title=args.title,
        author=args.author,
        edition=args.edition,
        part=args.part,
        track=args.track,
        source_pdf_sha256=args.source_pdf_sha256,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

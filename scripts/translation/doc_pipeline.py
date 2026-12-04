"""Long-context & document extraction/audit helpers for TR across DOCX, CSV, XLSX, MD, HTML, PDF (§3.7)."""
import csv
import io
import zipfile
from pathlib import Path

import defusedxml.ElementTree as DET
import lxml.etree as LET

from scripts.docx_review import parser, safe_members, tag
from .pipeline import audit_translation_pair

W_P = tag("p")
W_T = tag("t")


def extract_docx_segments(docx_path: str | Path) -> list[dict]:
    """Extract paragraph segments with stable IDs from DOCX safely via defusedxml."""
    p = Path(docx_path)
    segments = []
    with zipfile.ZipFile(p, "r") as zin:
        safe_members(zin)
        xml_parser = parser()
        for name in zin.namelist():
            if name in ("word/document.xml", "word/footnotes.xml", "word/endnotes.xml"):
                raw = zin.read(name)
                DET.fromstring(raw)
                tree = LET.fromstring(raw, xml_parser)
                for idx, para in enumerate(tree.iter(W_P), 1):
                    txt = "".join(t.text or "" for t in para.iter(W_T)).strip()
                    if txt:
                        segments.append({"segment_id": f"{name}#p{idx}", "part": name, "text": txt})
    return segments


def audit_long_document_chunks(
    source_segments: list[dict],
    target_segments: list[dict],
    direction: str = "en-ar",
    checkpoint_path: str | Path | None = None,
    resume: bool = False,
) -> dict:
    """Audit paired long-context chunks with atomic checkpoint/resume state."""
    import json
    import os

    done: dict[str, dict] = {}
    cpath = Path(checkpoint_path) if checkpoint_path else None
    if resume and cpath and cpath.exists():
        done = json.loads(cpath.read_text(encoding="utf-8"))

    results = []
    for s_seg, t_seg in zip(source_segments, target_segments):
        sid = s_seg["segment_id"]
        if sid in done:
            results.append(done[sid])
            continue
        res = audit_translation_pair(s_seg["text"], t_seg["text"], direction=direction)
        rec = {"segment_id": sid, "s7_status": res["s7_status"], "issue_count": len(res["issues"]), "issues": res["issues"]}
        done[sid] = rec
        results.append(rec)
        if cpath:
            cpath.parent.mkdir(parents=True, exist_ok=True)
            tmp = cpath.with_suffix(".tmp")
            tmp.write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, cpath)

    return {
        "segments_audited": len(results),
        "critical_segments": sum(1 for r in results if r["s7_status"] == "FAIL"),
        "results": results,
    }

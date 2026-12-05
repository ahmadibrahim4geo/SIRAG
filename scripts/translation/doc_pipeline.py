"""Read-only DOCX extraction and ID-aligned long-document translation audits."""
import hashlib
import json
import os
import re
from tempfile import NamedTemporaryFile
import zipfile
from pathlib import Path

import defusedxml.ElementTree as DET
import lxml.etree as LET

from scripts.docx_review import parser, safe_members, tag
from .pipeline import audit_translation_pair

W_P = tag("p")
W_T = tag("t")
PARAGRAPH_SEPARATORS = {tag("tab"): "\t", tag("br"): "\n", tag("cr"): "\n"}
STORY_PART = re.compile(r"word/(?:document|footnotes|endnotes|header\d+|footer\d+)\.xml")
CHECKPOINT_FORMAT = 2


def extract_docx_segments(docx_path: str | Path) -> list[dict]:
    """Extract paragraph segments with stable IDs from DOCX safely via defusedxml."""
    p = Path(docx_path)
    segments = []
    with zipfile.ZipFile(p, "r") as zin:
        safe_members(zin)
        xml_parser = parser()
        for name in zin.namelist():
            if STORY_PART.fullmatch(name):
                raw = zin.read(name)
                DET.fromstring(raw)
                tree = LET.fromstring(raw, xml_parser)
                for idx, para in enumerate(tree.iter(W_P), 1):
                    parts = (element for element in para.iter(W_T, *PARAGRAPH_SEPARATORS)
                             if next(element.iterancestors(W_P), None) is para)
                    txt = "".join(element.text or "" if element.tag == W_T else PARAGRAPH_SEPARATORS[element.tag]
                                  for element in parts).strip()
                    if txt:
                        segments.append({"segment_id": f"{name}#p{idx}", "part": name, "text": txt})
    return segments


def _segment_index(segments):
    index = {}
    for segment in segments:
        sid = segment.get("segment_id")
        text = segment.get("text")
        if not isinstance(sid, str) or not sid.strip() or sid in index:
            raise ValueError("Each document requires unique, non-empty segment IDs")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Segment {sid!r} requires non-empty text")
        index[sid] = text
    return index


def _write_checkpoint(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temporary:
        pending = Path(temporary.name)
        try:
            json.dump({"format": CHECKPOINT_FORMAT, "records": records}, temporary, ensure_ascii=False)
            temporary.close()
            os.replace(pending, path)
        finally:
            temporary.close()
            pending.unlink(missing_ok=True)


def audit_long_document_chunks(
    source_segments: list[dict],
    target_segments: list[dict],
    direction: str = "en-ar",
    checkpoint_path: str | Path | None = None,
    resume: bool = False,
) -> dict:
    """Pair segments by shared ID and reuse audit evidence for identical inputs only."""
    sources = _segment_index(source_segments)
    targets = _segment_index(target_segments)
    direction = direction.strip().lower()
    cached = {}
    done = {}
    cpath = Path(checkpoint_path) if checkpoint_path else None
    if resume and cpath and cpath.exists():
        checkpoint = json.loads(cpath.read_text(encoding="utf-8"))
        if checkpoint.get("format") == CHECKPOINT_FORMAT:
            cached = checkpoint["records"]

    results = []
    reused = 0
    pending = 0
    for sid, source in sources.items():
        if sid not in targets:
            continue
        target = targets[sid]
        fingerprint = hashlib.sha256(json.dumps([direction, source, target], ensure_ascii=False).encode("utf-8")).hexdigest()
        item = cached.pop(sid, {})
        if item.get("fingerprint") == fingerprint:
            reused += 1
        else:
            res = audit_translation_pair(source, target, direction=direction)
            item = {"fingerprint": fingerprint, "result": {"segment_id": sid, "s7_status": res["s7_status"],
                    "issue_count": len(res["issues"]), "issues": res["issues"]}}
            pending += 1
        done[sid] = item
        results.append(item["result"])
        if cpath and pending == 25:
            _write_checkpoint(cpath, {**cached, **done})
            pending = 0
    if cpath and pending:
        _write_checkpoint(cpath, {**cached, **done})

    source_only = [sid for sid in sources if sid not in targets]
    target_only = [sid for sid in targets if sid not in sources]
    critical = sum(result["s7_status"] == "FAIL" for result in results)
    if critical:
        status = "FAIL"
    elif source_only or target_only:
        status = "PARTIAL"
    else:
        status = "AUDITED" if results else "NOT_RUN"
    return {
        "status": status,
        "direction": direction,
        "segments_audited": len(results),
        "segments_reused": reused,
        "critical_segments": critical,
        "source_only_ids": source_only,
        "target_only_ids": target_only,
        "results": results,
    }

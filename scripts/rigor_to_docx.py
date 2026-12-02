"""Convert a structured SIRAG rigor manuscript/report JSON into an assembled Arabic/English DOCX."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import create_academic_docx as cad  # noqa: E402

GENRE_TO_DOCTYPE = {
    "source-report": "scientific-report",
    "scientific-report": "scientific-report",
    "research-paper": "research-paper",
    "literature-review": "research-paper",
    "scientific-review": "scientific-report",
    "research-proposal": "research-proposal",
    "thesis-chapter": "standalone-chapter",
    "thesis": "thesis",
}


def load_default_profile() -> dict:
    profiles = json.loads((ROOT / "templates" / "academic-documents" / "profiles.json").read_text(encoding="utf-8"))
    return profiles["fallback_ar"]


def build_docx_payload(spec: dict) -> tuple[dict, dict]:
    if not isinstance(spec, dict) or spec.get("creation_approved") is not True or spec.get("content_approved") is not True:
        raise ValueError("Explicit creation_approved=true and content_approved=true required")
    genre = spec.get("genre", "scientific-report")
    if genre not in GENRE_TO_DOCTYPE:
        raise ValueError(f"Unsupported academic genre: {genre}")
    title = cad.require_text(spec.get("title"), "title", 500)
    raw_sections = spec.get("sections")
    if not isinstance(raw_sections, list) or not raw_sections:
        raise ValueError("Non-empty sections list required")

    direction = "ltr" if spec.get("language") == "en" else "rtl"
    profile = spec.get("profile") or load_default_profile()

    source_ids = list(dict.fromkeys(spec.get("source_ids") or ["SYNTHETIC-REVIEWED"]))
    expected_outline = []
    sections_out = []
    total_words = 0

    for idx, sec in enumerate(raw_sections):
        sid = sec.get("id") or f"sec-{idx + 1}"
        heading = cad.require_text(sec.get("heading"), "heading", 500)
        level = sec.get("level", 1)
        expected_outline.append({"id": sid, "title": heading, "level": level})

        blocks = []
        paragraphs = sec.get("paragraphs")
        if paragraphs is None and isinstance(sec.get("body"), str) and sec["body"].strip():
            paragraphs = [p.strip() for p in sec["body"].split("\n\n") if p.strip()]
        for p_text in (paragraphs or []):
            total_words += len(p_text.split())
            blocks.append({"kind": "paragraph", "direction": direction, "text": p_text})

        for tbl in (sec.get("tables") or []):
            blocks.append({
                "kind": "table",
                "rtl": direction == "rtl",
                "caption": tbl["caption"],
                "source": tbl["source"],
                "rows": tbl["rows"],
            })

        sec_sources = sec.get("source_ids") or [source_ids[0]]
        for s_ref in sec_sources:
            if s_ref not in source_ids:
                source_ids.append(s_ref)

        sections_out.append({
            "id": sid,
            "status": sec.get("status", "COMPLETE"),
            "content_reviewed": sec.get("content_reviewed", True),
            "source_ids": sec_sources,
            "blocks": blocks,
        })

    refs = spec.get("references") or []
    if refs and not any(s["id"] == "references" for s in expected_outline):
        ref_heading = "References" if direction == "ltr" else "قائمة المراجع والمصادر"
        expected_outline.append({"id": "references", "title": ref_heading, "level": 1})
        sections_out.append({
            "id": "references",
            "status": "COMPLETE",
            "content_reviewed": True,
            "source_ids": [source_ids[0]],
            "blocks": [{"kind": "paragraph", "direction": direction, "text": r} for r in refs],
        })
        total_words += sum(len(r.split()) for r in refs)

    payload = {
        "creation_approved": True,
        "content_approved": True,
        "document_type": GENRE_TO_DOCTYPE[genre],
        "title": title,
        "title_page": spec.get("title_page", True),
        "toc": spec.get("toc", True),
        "page_number_footer": spec.get("page_number_footer", True),
        "profile": profile,
        "expected_outline": expected_outline,
        "source_ids": source_ids,
        "sections": sections_out,
    }
    if "numbering" in spec:
        payload["numbering"] = spec["numbering"]
    if "approved_assets" in spec:
        payload["approved_assets"] = spec["approved_assets"]

    words_per_page = 450 if direction == "ltr" else 320
    est_pages = round(total_words / words_per_page, 2)
    budget_info = {
        "total_words": total_words,
        "estimated_prose_pages": est_pages,
        "max_pages": spec.get("max_pages"),
        "within_prose_budget": (est_pages <= spec["max_pages"]) if isinstance(spec.get("max_pages"), (int, float)) else None,
        "actual_rendered_pages_verified": False,
    }
    return payload, budget_info


def convert_to_docx(spec: dict, target_docx: Path) -> dict:
    payload, budget_info = build_docx_payload(spec)
    res = cad.create_document(str(target_docx), payload)
    if res.get("status") == "BLOCKED":
        return res
    res["budget_check"] = budget_info
    return res


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_json")
    parser.add_argument("output_docx")
    args = parser.parse_args()
    data = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    print(json.dumps(convert_to_docx(data, Path(args.output_docx)), ensure_ascii=False, indent=2))

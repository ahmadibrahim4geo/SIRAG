"""Convert a structured SIRAG rigor manuscript/report JSON into an assembled Arabic/English DOCX."""
import argparse
import copy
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

OVERRIDABLE_KEYS = {
    "profile_id",
    "arabic_font",
    "latin_font",
    "body_pt",
    "heading_pts",
    "caption_pt",
    "table_pt",
    "line_spacing",
    "space_after_pt",
    "page_margins_cm",
    "page_size_cm",
    "body_alignment",
    "locale",
}


def load_profiles() -> dict:
    return json.loads((ROOT / "templates" / "academic-documents" / "profiles.json").read_text(encoding="utf-8"))


def load_default_profile() -> dict:
    return load_profiles()["fallback_ar"]


def resolve_profile(profile_id: str | None = None, inline_profile: dict | None = None, overrides: dict | None = None) -> dict:
    if inline_profile is not None:
        base = copy.deepcopy(inline_profile)
    else:
        profiles = load_profiles()
        pid = profile_id or "fallback_ar"
        if pid not in profiles:
            raise ValueError(f"Unknown academic formatting profile: {pid}")
        base = copy.deepcopy(profiles[pid])
    if overrides:
        if not isinstance(overrides, dict):
            raise ValueError("font_overrides must be an object")
        for k, v in overrides.items():
            if k not in OVERRIDABLE_KEYS:
                raise ValueError(f"Unsupported font override field: {k}")
            base[k] = copy.deepcopy(v)
    cad.validate_profile(base)
    return base


def build_docx_payload(spec: dict, profile_id: str | None = None) -> tuple[dict, dict, dict]:
    if not isinstance(spec, dict) or spec.get("creation_approved") is not True or spec.get("content_approved") is not True:
        raise ValueError("Explicit creation_approved=true and content_approved=true required")
    genre = spec.get("genre", "scientific-report")
    if genre not in GENRE_TO_DOCTYPE:
        raise ValueError(f"Unsupported academic genre: {genre}")
    title = cad.require_text(spec.get("title"), "title", 500)
    raw_sections = spec.get("sections")
    if not isinstance(raw_sections, list) or not raw_sections:
        raise ValueError("Non-empty sections list required")

    chosen_pid = profile_id or spec.get("profile_id")
    profile = resolve_profile(
        profile_id=chosen_pid,
        inline_profile=spec.get("profile"),
        overrides=spec.get("font_overrides"),
    )
    direction = "ltr" if spec.get("language") == "en" or str(profile.get("locale", "")).startswith("en") else "rtl"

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
        "direction": direction,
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
    font_notice = {
        "requested_profile_id": profile["profile_id"],
        "requested_arabic_font": profile["arabic_font"],
        "requested_latin_font": profile["latin_font"],
        "body_pt": profile["body_pt"],
        "line_spacing": profile["line_spacing"],
        "system_checked": False,
        "status": "NOT_VERIFIED_ON_HOST",
        "note": (
            f"Requested fonts ({profile['arabic_font']} / {profile['latin_font']}) are declared in OOXML without bundling proprietary font binaries; "
            "verify actual installation and rendered layout in Word or LibreOffice."
        ),
    }
    return payload, budget_info, font_notice


def convert_to_docx(spec: dict, target_docx: Path, profile_id: str | None = None) -> dict:
    payload, budget_info, font_notice = build_docx_payload(spec, profile_id=profile_id)
    res = cad.create_document(str(target_docx), payload)
    if res.get("status") == "BLOCKED":
        return res
    res["budget_check"] = budget_info
    res["font_availability_notice"] = font_notice
    return res


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_json")
    parser.add_argument("output_docx")
    parser.add_argument("--profile", dest="profile_id", default=None, help="Profile ID from templates/academic-documents/profiles.json")
    args = parser.parse_args()
    data = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    print(json.dumps(convert_to_docx(data, Path(args.output_docx), profile_id=args.profile_id), ensure_ascii=False, indent=2))

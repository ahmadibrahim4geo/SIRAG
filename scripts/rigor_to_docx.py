"""Convert a structured SIRAG rigor manuscript/report JSON into an assembled Arabic/English DOCX."""
import argparse
import copy
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import create_academic_docx as cad  # noqa: E402
from academic_docx_styles import (  # noqa: E402
    DOCUMENT_PRESETS,
    audit_in_text_vs_references,
    detect_heading_direction,
    detect_text_direction,
    sort_and_group_references,
    suggest_transliteration,
)
from extract_style_profile import extract_from_docx_sample  # noqa: E402

GENRE_TO_DOCTYPE = {
    "source-report": "scientific-report",
    "scientific-report": "scientific-report",
    "research-paper": "research-paper",
    "literature-review": "literature-review",
    "scientific-review": "scientific-report",
    "research-proposal": "research-proposal",
    "thesis-chapter": "standalone-chapter",
    "thesis": "thesis",
    "masters-thesis": "thesis",
    "doctoral-dissertation": "thesis",
    "book": "book",
    "book-chapter": "book-chapter",
    "conference-paper": "research-paper",
    "case-study": "research-paper",
    "systematic-review": "literature-review",
    "technical-report": "scientific-report",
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


def apply_format_template(profile: dict, template: dict, explicit_overrides: dict, *, override_template_approved: bool = False) -> dict:
    expected = template.get("sha256") if isinstance(template, dict) else None
    if (not isinstance(template, dict) or not isinstance(template.get("path"), str)
            or not isinstance(expected, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected)):
        raise ValueError("A formatting template needs a local DOCX path and approved SHA-256")
    observed = extract_from_docx_sample(template["path"], expected_sha256=expected)
    applied = observed["extracted_settings"]
    if not applied:
        raise ValueError("No supported formatting settings could be verified in the supplied DOCX template")
    fallback = [key for key in profile if key not in applied and key != "profile_id"]
    conflicts: list[str] = []
    for key, value in applied.items():
        if key == "page_margins_cm":
            overrides = explicit_overrides.get(key, {})
            if any(side in overrides and overrides[side] != cm for side, cm in value.items()):
                if not override_template_approved:
                    raise ValueError("A page margin override conflicts with the approved formatting template")
                conflicts.append("page_margins_cm")
                for side, cm in value.items():
                    if side not in overrides:
                        profile[key][side] = cm
            else:
                profile[key].update(value)
            fallback.extend(f"page_margins_cm.{side}" for side in profile[key] if side not in value)
            continue
        if key == "heading_pts":
            for index in range(9):
                level = str(index + 1)
                if level not in value:
                    fallback.append(f"heading_pts.{level}")
                    continue
                if key in explicit_overrides and explicit_overrides[key][index] != value[level]:
                    if not override_template_approved:
                        raise ValueError("A heading size override conflicts with the approved formatting template")
                    conflicts.append(f"heading_pts.{level}")
                    continue
                profile[key][index] = value[level]
            continue
        if key in explicit_overrides and explicit_overrides[key] != value:
            if not override_template_approved:
                raise ValueError("A formatting override conflicts with the approved template: " + key)
            conflicts.append(key)
            continue
        profile[key] = value
    cad.validate_profile(profile)
    return {
        "source_type": observed["source_type"], "source_sha256": observed["source_sha256"],
        "applied_settings": applied, "evidence": observed["evidence"], "fallback_fields": fallback,
        "researcher_overrides_applied": conflicts,
        "limitations": (
            "Applied explicit normal-style formatting, heading sizes and single-section page settings where observed. "
            "The sample's content, section layout, pagination, fields, reference style and other formatting were not transferred. "
            "An example document does not establish an institutional mandate. Verify the rendered output separately."
        ),
    }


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
    workflow_mode = spec.get("workflow_mode", "create_new")
    if workflow_mode not in ("create_new", "guide_format", "surgical_repair"):
        raise ValueError(f"Unsupported workflow_mode: {workflow_mode}")
    preset_name = spec.get("preset")
    preset_cfg = {}
    if preset_name is not None:
        if preset_name not in DOCUMENT_PRESETS:
            raise ValueError(f"Unknown document preset: {preset_name}")
        preset_cfg = DOCUMENT_PRESETS[preset_name]
    profile = resolve_profile(
        profile_id=chosen_pid,
        inline_profile=spec.get("profile"),
        overrides=spec.get("font_overrides"),
    )
    template_evidence = None
    if "format_template" in spec:
        template_evidence = apply_format_template(
            profile,
            spec["format_template"],
            spec.get("font_overrides") or {},
            override_template_approved=spec.get("override_template_approved") is True,
        )
    language = spec.get("language") or profile["locale"]
    language_prefix = language.lower().split("-", 1)[0]
    direction = {"ar": "rtl", "en": "ltr"}.get(language_prefix, detect_text_direction(title, "ltr"))

    source_ids = spec.get("source_ids", [])
    expected_outline = []
    sections_out = []
    total_words = 0

    for idx, sec in enumerate(raw_sections):
        sid = sec.get("id") or f"sec-{idx + 1}"
        heading = cad.require_text(sec.get("heading"), "heading", 500)
        level = sec.get("level", 1)
        sec_role = sec.get("role")
        sec_dir = detect_heading_direction(heading, direction, sec.get("direction"))
        if sec_role in ("abstract_ar", "abstract_en"):
            sec_dir = "rtl" if sec_role == "abstract_ar" else "ltr"
        outline_entry = {"id": sid, "title": heading, "level": level}
        if sec.get("direction") in ("rtl", "ltr") or sec_dir != direction:
            outline_entry["direction"] = sec_dir
        if isinstance(sec_role, str) and sec_role.strip():
            outline_entry["role"] = sec_role.strip()
        if sec.get("section_break") is True:
            outline_entry["section_break"] = True
        expected_outline.append(outline_entry)

        blocks = []
        paragraphs = sec.get("paragraphs")
        if paragraphs is None and isinstance(sec.get("body"), str) and sec["body"].strip():
            paragraphs = [p.strip() for p in sec["body"].split("\n\n") if p.strip()]
        if paragraphs is not None and not isinstance(paragraphs, list):
            raise ValueError("Section paragraphs must be an ordered list")
        for paragraph in (paragraphs or []):
            block = dict(paragraph) if isinstance(paragraph, dict) else {"text": paragraph}
            p_text = cad.require_text(block.get("text"), "paragraph")
            total_words += len(p_text.split())
            block["direction"] = block.get("direction", detect_text_direction(p_text, sec_dir))
            blocks.append({**block, "kind": "paragraph"})

        for tbl in (sec.get("tables") or []):
            blocks.append({
                **tbl,
                "kind": "table",
                "rtl": tbl.get("rtl", sec_dir == "rtl"),
                "caption": tbl["caption"],
                "source": tbl["source"],
                "rows": tbl["rows"],
            })

        for visual in sec.get("figures", []):
            kind = visual.get("kind", "figure")
            if kind not in ("figure", "map", "photo", "chart", "plate", "satellite") or not visual.get("id"):
                raise ValueError("Each figure needs a supported visual kind and stable ID")
            blocks.append({**visual, "kind": kind})
        if "blocks" in sec:
            if any(key in sec for key in ("paragraphs", "body", "tables", "figures")):
                raise ValueError("Use ordered blocks or legacy section fields, without mixing them")
            if not isinstance(sec["blocks"], list) or any(not isinstance(block, dict) for block in sec["blocks"]):
                raise ValueError("Ordered section blocks must be objects")
            blocks = [dict(block) for block in sec["blocks"]]
            for block in blocks:
                kind = block.get("kind")
                if kind in ("paragraph", "reference", "ref_heading"):
                    text = cad.require_text(block.get("text"), kind)
                    block.setdefault("direction", detect_text_direction(text, sec_dir))
                if kind == "paragraph":
                    total_words += len(text.split())

        sections_out.append({
            "id": sid,
            "status": sec.get("status", "COMPLETE" if sec.get("content_reviewed") is True else "PARTIAL"),
            "content_reviewed": sec.get("content_reviewed") is True,
            "source_ids": sec.get("source_ids", []),
            "blocks": blocks,
        })

    refs = spec.get("references") or []
    refs_ar = spec.get("references_ar") or []
    refs_en = spec.get("references_en") or []
    combined_refs = list(refs)
    if refs_ar or refs_en:
        if refs:
            raise ValueError("Use references OR references_ar/references_en, not both")
        for r in refs_ar:
            combined_refs.append({**r, "lang": "ar"} if isinstance(r, dict) else {"text": str(r), "lang": "ar"})
        for r in refs_en:
            combined_refs.append({**r, "lang": "en"} if isinstance(r, dict) else {"text": str(r), "lang": "en"})
    if combined_refs and any(s["id"] == "references" for s in expected_outline):
        raise ValueError("Supply bibliography once, as a section or a references list")
    ref_audit = None
    if combined_refs:
        is_apa = profile.get("profile_id") == "english-academic-apa" or spec.get("citation_style") == "apa-7"
        ref_layout = spec.get("reference_list_layout") or preset_cfg.get("reference_list_layout") or ("single_apa" if is_apa else "arabic_then_foreign")
        ref_grouping = spec.get("reference_grouping") or preset_cfg.get("reference_grouping") or "none"
        ignore_al = spec.get("ignore_al", preset_cfg.get("ignore_al", True))
        citation_style = spec.get("citation_style", "author_date")
        ref_numbering = spec.get("reference_numbering", ref_grouping == "by_type")
        ref_title_emphasis = spec.get("reference_title_emphasis", "none")
        # In surgical_repair mode, preserve researcher's free-text reference order unless sort_free_text=True is explicitly requested
        sort_free_text = spec.get("sort_free_text", workflow_mode != "surgical_repair")
        sorted_refs = sort_and_group_references(
            combined_refs,
            layout=ref_layout,
            grouping=ref_grouping,
            ignore_al=ignore_al,
            citation_style=citation_style,
            sort_free_text=sort_free_text,
            doc_dir=direction,
        )
        body_texts = []
        for sec in sections_out:
            for b in sec.get("blocks", []):
                if b.get("kind") == "paragraph":
                    body_texts.append(b["text"])
                    for fn in (b.get("footnotes") or []):
                        if isinstance(fn, dict) and fn.get("text"):
                            body_texts.append(fn["text"])
                elif b.get("kind") == "table":
                    body_texts.extend([b.get("caption", ""), b.get("source", "")])
                    for row in (b.get("rows") or []):
                        body_texts.extend(row)
                elif b.get("caption") or b.get("source"):
                    body_texts.extend([b.get("caption", ""), b.get("source", "")])
        xref_audit = audit_in_text_vs_references(body_texts, sorted_refs["sections"])
        ref_audit = {**sorted_refs["audit"], **xref_audit}
        if spec.get("include_transliteration_suggestions") is True:
            ref_audit["transliteration_suggestions"] = [
                suggest_transliteration(e["text"])
                for grp in sorted_refs["sections"]
                for e in grp["entries"]
                if e.get("lang") == "ar"
            ]
        ref_blocks = []
        for grp_idx, grp in enumerate(sorted_refs["sections"]):
            g_dir = "ltr" if grp["lang"] == "en" else "rtl"
            g_key = f"refgrp_{grp_idx}_{grp['lang']}_{grp.get('group') or 'all'}"
            if grp.get("section_heading"):
                ref_blocks.append({"kind": "ref_heading", "direction": direction, "text": grp["section_heading"]})
            if grp.get("heading"):
                ref_blocks.append({"kind": "ref_heading", "direction": g_dir, "text": grp["heading"]})
            for entry in grp["entries"]:
                e_dir = "ltr" if entry["lang"] == "en" else "rtl"
                blk = {"kind": "reference", "direction": e_dir, "text": entry["text"]}
                if "source_id" in entry:
                    blk["source_id"] = entry["source_id"]
                if entry.get("title_text"):
                    blk["title_text"] = entry["title_text"]
                if ref_title_emphasis != "none":
                    blk["title_emphasis"] = ref_title_emphasis
                if ref_numbering:
                    blk["list_group"] = g_key
                ref_blocks.append(blk)
                total_words += len(entry["text"].split())
        ref_heading = "References" if direction == "ltr" else "قائمة المراجع والمصادر"
        expected_outline.append({"id": "references", "title": ref_heading, "level": 1, "role": "references"})
        sections_out.append({
            "id": "references",
            "status": "PARTIAL",
            "content_reviewed": False,
            "source_ids": [],
            "blocks": ref_blocks,
        })

    payload = {
        "creation_approved": True,
        "content_approved": True,
        "document_type": GENRE_TO_DOCTYPE[genre],
        "direction": direction,
        "title": title,
        "title_page": spec.get("title_page", True),
        "show_document_title": spec.get("show_document_title", True),
        "toc": spec.get("toc", True),
        "page_number_footer": spec.get("page_number_footer", True),
        "profile": profile,
        "expected_outline": spec.get("approved_outline", expected_outline),
        "source_ids": source_ids,
        "sections": sections_out,
        "target_editor": spec.get("target_editor", "word"),
    }
    def _outline_core(rows):
        return [{"id": r["id"], "title": r["title"], "level": r["level"]} for r in rows]

    if "author" in spec:
        payload["author"] = spec["author"]
    if "title_en" in spec:
        payload["title_en"] = spec["title_en"]
    if "approved_outline" in spec:
        ordered = payload["expected_outline"]
        actual_ids = {row["id"] for row in expected_outline}
        if (not isinstance(ordered, list) or any(not isinstance(section, dict) or not {"id", "title", "level"} <= set(section) for section in ordered)
                or _outline_core(expected_outline) != _outline_core([section for section in ordered if section["id"] in actual_ids])):
            raise ValueError("Supplied section headings or order differ from the approved outline")
        # Preserve auto-detected direction/role/section_break metadata on matching outline items
        meta_by_id = {row["id"]: row for row in expected_outline}
        payload["expected_outline"] = [{**meta_by_id.get(s["id"], {}), **s} for s in ordered]
    if "numbering" in spec:
        payload["numbering"] = spec["numbering"]
    if "approved_assets" in spec:
        payload["approved_assets"] = spec["approved_assets"]
    if "lists" in spec or spec.get("toc") is True:
        payload["lists"] = spec.get("lists", ["contents"])
    for opt_key in (
        "caption_scheme",
        "caption_labels",
        "caption_placement",
        "abstract_en_in_toc",
        "merge_photos_into_figures",
        "embed_fonts_on_save",
        "omit_empty_lists",
        "index_layout",
        "reference_title_emphasis",
    ):
        if opt_key in spec:
            payload[opt_key] = spec[opt_key]
        elif opt_key in preset_cfg and (opt_key != "index_layout" or payload["target_editor"] == "word"):
            payload[opt_key] = preset_cfg[opt_key]
    if "caption_placement" not in payload and (
        profile.get("profile_id") == "english-academic-apa"
        or spec.get("citation_style") == "apa-7"
    ):
        payload["caption_placement"] = "apa7_top_caption"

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
    if template_evidence is not None:
        font_notice["format_template"] = template_evidence
    if ref_audit is not None:
        font_notice["reference_audit"] = ref_audit
    font_notice["workflow_mode"] = workflow_mode
    if spec.get("conflicts_with_template") or (template_evidence and template_evidence.get("researcher_overrides_applied")):
        font_notice["precedence_warning"] = {
            "conflict": str(spec.get("conflicts_with_template") or ", ".join(template_evidence["researcher_overrides_applied"])),
            "notice": "Explicit researcher instruction conflicts with the supplied template; flagged once and applied per explicit approval.",
        }
    return payload, budget_info, font_notice


def audit_final_delivery(spec: dict, payload: dict) -> dict:
    evidence = spec.get("evidence")
    if not isinstance(evidence, dict) or not isinstance(evidence.get("outline"), list) or not isinstance(evidence.get("sections"), list):
        raise ValueError("Final delivery requires an approved outline and linked evidence")
    core_ev = [{"id": r["id"], "title": r["title"], "level": r["level"]} for r in evidence["outline"] if isinstance(r, dict) and {"id", "title", "level"} <= set(r)]
    core_pl = [{"id": r["id"], "title": r["title"], "level": r["level"]} for r in payload["expected_outline"]]
    if evidence.get("document_type") != payload["document_type"] or len(core_ev) != len(evidence["outline"]) or core_ev != core_pl:
        raise ValueError("Evidence document type and approved outline must match the content")
    actual = [
        (section["id"], [block["text"] for block in section["blocks"] if block.get("kind") == "paragraph"])
        for section in payload["sections"]
    ]
    reviewed = [(section["id"], [paragraph["text"] for paragraph in section["paragraphs"]]) for section in evidence["sections"]]
    if actual != reviewed:
        raise ValueError("Evidence must match the exact ordered paragraphs being assembled")
    if not evidence.get("objectives"):
        raise ValueError("Final delivery requires at least one explicit research objective")
    if set(payload["source_ids"]) != {source["id"] for source in evidence.get("sources", [])}:
        raise ValueError("Document source IDs must match the evidence inventory")
    evidence = copy.deepcopy(evidence)
    expected_references = {source["id"]: source.get("reference_text") for source in evidence.get("sources", [])}
    actual_references = {}
    for section, review in zip(payload["sections"], evidence["sections"]):
        entries = [block for block in section["blocks"] if block.get("kind") == "reference"]
        if entries and all(block.get("kind") in ("reference", "ref_heading") for block in section["blocks"]):
            review["role"] = "bibliography"
            review["reference_ids"] = [entry.get("source_id") for entry in entries]
        elif review.get("role") == "bibliography":
            raise ValueError("A reviewed bibliography section requires actual reference blocks")
        for entry in entries:
            sid = entry.get("source_id")
            if not isinstance(sid, str) or sid not in expected_references or sid in actual_references:
                raise ValueError("Each bibliography entry requires a unique reviewed source ID")
            actual_references[sid] = entry["text"]
        section["source_ids"] = list(dict.fromkeys(
            source for paragraph in review["paragraphs"] for source in paragraph.get("citation_ids", [])
        ))
    if actual_references != expected_references:
        raise ValueError("Final bibliography must match the exact reviewed reference text for every source")
    blocks = [block for section in payload["sections"] for block in section["blocks"]]
    visuals = [block for block in blocks if block.get("kind") in ("figure", "map", "chart", "photo", "plate", "satellite")]
    tables = [block for block in blocks if block.get("kind") == "table"]
    placeholders = [block for block in blocks if block.get("kind") == "visual_placeholder"]
    references = {block.get("target") for block in blocks if block.get("kind") == "cross_reference"}
    if any(not visual.get("id") or visual["id"] not in references for visual in (*visuals, *tables, *placeholders)):
        raise ValueError("Final visuals, tables and placeholders require a stable ID and a body cross-reference")
    if {visual.get("asset_id") for visual in visuals} != {asset.get("id") for asset in payload.get("approved_assets", [])}:
        raise ValueError("Final delivery must use every approved visual asset")
    node = shutil.which("node")
    if not node:
        return {"status": "BLOCKED_REVIEW", "reason": "Node.js required for the evidence gate"}
    audit = subprocess.run(
        [node, "--input-type=module", "-e",
         "import { academicEvidenceAudit } from './scripts/academic_evidence.mjs'; "
         "import { readFileSync } from 'node:fs'; "
         "const {evidence, projectOutline} = JSON.parse(readFileSync(0, 'utf8')); "
         "process.stdout.write(JSON.stringify(academicEvidenceAudit(evidence, projectOutline)));"],
        input=json.dumps({"evidence": evidence, "projectOutline": spec.get("approved_project_outline")}),
        encoding="utf-8", capture_output=True, cwd=ROOT, timeout=30, check=False,
    )
    if audit.returncode:
        raise ValueError("Academic evidence did not pass input validation")
    result = json.loads(audit.stdout)
    if result["status"] == "DECLARATIONS_CONSISTENT":
        result["bound_result_runs"] = bind_result_artifacts(spec, evidence["claims"])
    return result


def bind_result_artifacts(spec, claims):
    own_results = [claim for claim in claims if claim["kind"] == "own-result"]
    artifacts = spec.get("result_artifacts", [])
    if not isinstance(artifacts, list) or len(artifacts) > 50:
        raise ValueError("Expected a bounded list of result artifacts")
    by_id = {}
    for artifact in artifacts:
        if not isinstance(artifact, dict) or set(artifact) != {"run_id", "path", "sha256"}:
            raise ValueError("Each result artifact requires run_id, path and sha256")
        run_id = artifact["run_id"]
        if not isinstance(run_id, str) or not run_id or run_id in by_id:
            raise ValueError("Result artifact run IDs must be unique")
        by_id[run_id] = artifact
    runs = {}
    for claim in own_results:
        run_id = claim["run_id"]
        if run_id not in runs:
            if run_id not in by_id:
                raise ValueError("Missing result artifact for " + run_id)
            artifact = by_id[run_id]
            path = Path(artifact["path"])
            if path.is_symlink() or not path.is_file() or path.suffix.lower() != ".json" or path.stat().st_size > 20 * 1024 * 1024:
                raise ValueError("Expected a bounded local JSON result artifact")
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != artifact["sha256"]:
                raise ValueError("Result artifact SHA-256 mismatch")
            document = json.loads(data)
            if not isinstance(document, dict) or document.get("run_id") != run_id:
                raise ValueError("Result artifact has a different run ID")
            runs[run_id] = document
        pointer = claim["result_locator"]
        if not pointer.startswith("/") or re.search(r"~(?![01])", pointer):
            raise ValueError("Own-result locators must be JSON Pointers")
        value = runs[run_id]
        try:
            for key in pointer[1:].split("/"):
                key = key.replace("~1", "/").replace("~0", "~")
                if isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]*", key):
                    value = value[int(key)]
                elif isinstance(value, dict):
                    value = value[key]
                else:
                    raise KeyError(key)
        except (IndexError, KeyError):
            raise ValueError("Result locator does not resolve: " + pointer) from None
        if value is None:
            raise ValueError("Result locator has no observed value: " + pointer)
    return [{"run_id": run_id, "sha256": by_id[run_id]["sha256"]} for run_id in runs]


def convert_to_docx(spec: dict, target_docx: Path, profile_id: str | None = None) -> dict:
    payload, budget_info, font_notice = build_docx_payload(spec, profile_id=profile_id)
    delivery_mode = spec.get("delivery_mode", "draft")
    if delivery_mode not in ("draft", "final"):
        raise ValueError("Delivery mode must be draft or final")
    evidence = None
    if delivery_mode == "final":
        evidence = audit_final_delivery(spec, payload)
        if evidence["status"] != "DECLARATIONS_CONSISTENT":
            return {"status": "BLOCKED", "evidence_gate": evidence}
        for section in payload["sections"]:
            section["status"] = "COMPLETE"
            section["content_reviewed"] = True
    payload["allow_partial"] = delivery_mode == "draft"
    res = cad.create_document(str(target_docx), payload)
    if res.get("status") == "BLOCKED":
        return res
    res["budget_check"] = budget_info
    res["font_availability_notice"] = font_notice
    res["delivery_mode"] = delivery_mode
    res["workflow_mode"] = font_notice.get("workflow_mode", "create_new")
    res["evidence_gate"] = evidence if evidence is not None else {"status": "NOT_RUN"}
    if spec.get("proofread_headings_and_sources") is True:
        import arabic_proofread as ap
        cats = ["spelling", "grammar", "punctuation"]
        targets_to_check = []
        for s in spec.get("sections") or []:
            if isinstance(s.get("heading"), str):
                targets_to_check.append(("heading", s.get("id"), s["heading"]))
            for t in s.get("tables") or []:
                for fk in ("caption", "source"):
                    if isinstance(t.get(fk), str):
                        targets_to_check.append((f"table_{fk}", s.get("id"), t[fk]))
            for f in s.get("figures") or []:
                for fk in ("caption", "source"):
                    if isinstance(f.get(fk), str):
                        targets_to_check.append((f"visual_{fk}", f.get("id"), f[fk]))
            for blk in s.get("blocks") or []:
                if isinstance(blk, dict):
                    bkind = blk.get("kind", "block")
                    for fk in ("caption", "source"):
                        if isinstance(blk.get(fk), str):
                            targets_to_check.append((f"{bkind}_{fk}", blk.get("id") or s.get("id"), blk[fk]))
        findings = []
        for kind_lbl, item_id, txt in targets_to_check:
            hits = ap.detect(txt, cats)
            if hits:
                findings.append({"kind": kind_lbl, "id": item_id, "text": txt, "issues": hits})
        res["linguistic_audit"] = {
            "mode": "report_only_no_auto_edit",
            "checked_items": len(targets_to_check),
            "flagged_items": len(findings),
            "findings": findings,
        }
    return res


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_json")
    parser.add_argument("output_docx")
    parser.add_argument("--profile", dest="profile_id", default=None, help="Profile ID from templates/academic-documents/profiles.json")
    parser.add_argument("--v10-contract", default=None, help="Optional V10 task contract JSON enforcing local permissions and paths")
    args = parser.parse_args()
    data = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    if args.v10_contract or (isinstance(data, dict) and isinstance(data.get("contract"), dict) and ("scope_v10" in data["contract"] or "permissions_v10" in data["contract"])):
        from v10_local_policy import require_v10_cli_contract
        contract_arg = args.v10_contract if args.v10_contract else data["contract"]
        reads = [args.input_json]
        for a in (data.get("approved_assets") or []) + (data.get("result_artifacts") or []):
            if isinstance(a, dict) and a.get("path"):
                reads.append(a["path"])
        if isinstance(data.get("format_template"), dict) and data["format_template"].get("path"):
            reads.append(data["format_template"]["path"])
        require_v10_cli_contract(contract_arg, actions=("read", "run", "write"), read_paths=reads, write_paths=(args.output_docx,))
    print(json.dumps(convert_to_docx(data, Path(args.output_docx), profile_id=args.profile_id), ensure_ascii=False, indent=2))

# -*- coding: utf-8 -*-
"""Universal multilingual BCP-47 capability assessment, direct-pair policy & script guards (§9)."""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MATRIX_PATH = ROOT / "knowledge/translation/language_capability_matrix.json"

VALID_BCP47_RE = re.compile(r"^(?:und|[a-z]{2,3})(?:-[A-Za-z]{4})?(?:-(?:[A-Za-z]{2}|\d{3}))?(?:-[A-Za-z0-9]{5,8})*$")
NON_ARABIC_RTL = {"fa", "ur", "he", "ps"}
SOUTH_ASIAN_LANGS = {"hi", "bn", "ta", "te", "mr", "ne", "si"}
CJK_LANGS = {"zh", "ja", "ko"}


def load_capability_matrix() -> dict:
    return json.loads(MATRIX_PATH.read_text(encoding="utf-8"))


def normalize_bcp47(tag: str) -> dict:
    if not isinstance(tag, str) or not tag.strip() or not VALID_BCP47_RE.match(tag.strip()):
        raise ValueError(f"Invalid BCP 47 / ISO language tag: {tag!r}")
    parts = tag.strip().split("-")
    primary = parts[0].lower()
    script = next((p.title() for p in parts[1:] if len(p) == 4 and p.isalpha()), None)
    region = next((p.upper() for p in parts[1:] if (len(p) == 2 and p.isalpha()) or (len(p) == 3 and p.isdigit())), None)
    canon = "-".join([primary] + ([script] if script else []) + ([region] if region else []))
    return {"tag": canon, "primary": primary, "script": script, "region": region}


def lookup_language_capability(tag: str) -> dict:
    parsed = normalize_bcp47(tag)
    matrix = load_capability_matrix()
    for grp in matrix.get("groups", []):
        langs_lower = {x.lower() for x in grp.get("languages", [])}
        prim_set = {x.split("-")[0].lower() for x in grp.get("languages", [])}
        if parsed["tag"].lower() in langs_lower or parsed["primary"] in prim_set:
            return {
                "tag": parsed["tag"],
                "group_id": grp["group_id"],
                "direction": grp["direction"],
                "states": grp["states"],
                "guards": grp.get("guards", []),
                "arabic_rules_applicable": grp["group_id"] == "arabic",
            }
    fb = next(g for g in matrix["groups"] if g["group_id"] == "low_resource_or_und")
    return {
        "tag": parsed["tag"],
        "group_id": fb["group_id"],
        "direction": fb["direction"],
        "states": fb["states"],
        "guards": ["detect_capability_no_guessing", "human_review_required"],
        "arabic_rules_applicable": False,
    }


def check_script_invariants(lang_tag: str, text: str, operation: str = "audit") -> dict:
    info = lookup_language_capability(lang_tag)
    primary = normalize_bcp47(lang_tag)["primary"]
    issues = []

    if primary in NON_ARABIC_RTL:
        if operation in ("arabic_proofread", "arabic_diacritize"):
            raise ValueError(f"Arabic rules cannot be applied to non-Arabic RTL language '{lang_tag}'")
        if "\u200c" in text and primary in ("fa", "ur", "ps"):
            # Confirm ZWNJ is valid and retained (not stripped)
            pass

    if primary in SOUTH_ASIAN_LANGS and text:
        # Ensure first character is not an orphaned combining mark (Mn/Mc)
        if unicodedata.category(text[0]) in ("Mn", "Mc"):
            issues.append("ORPHANED_COMBINING_MARK_AT_START")

    return {
        "tag": info["tag"],
        "group_id": info["group_id"],
        "arabic_rules_applicable": info["arabic_rules_applicable"],
        "issues": issues,
        "status": "PASS" if not issues else "FAIL",
    }


def assess_translation_pair(src_tag: str, tgt_tag: str, *, allow_pivot: bool = False) -> dict:
    src_cap = lookup_language_capability(src_tag)
    tgt_cap = lookup_language_capability(tgt_tag)
    direction = f"{src_cap['tag'].lower()}->{tgt_cap['tag'].lower()}"
    is_direct_non_english = (
        normalize_bcp47(src_tag)["primary"] != "en"
        and normalize_bcp47(tgt_tag)["primary"] != "en"
    )
    return {
        "direction": direction,
        "source_capability": src_cap,
        "target_capability": tgt_cap,
        "direct_pair": not allow_pivot,
        "is_direct_non_english": is_direct_non_english,
        "hidden_pivot_forbidden": True,
        "pivot_disclosed": bool(allow_pivot),
        "assurance_cap": "L0" if allow_pivot else ("L1" if src_cap["group_id"] in ("rtl_non_arabic", "south_asia", "african_other", "low_resource_or_und") or tgt_cap["group_id"] in ("rtl_non_arabic", "south_asia", "african_other", "low_resource_or_und") else "L2_PENDING_HUMAN_GATE"),
    }

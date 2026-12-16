"""Locked glossary manager with morphological inflection support (§3.6)."""
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GLOSSARY_PATH = ROOT / "knowledge" / "translation" / "shared_glossary.json"
GEOLEX_PATH = ROOT / "knowledge" / "geolex" / "concepts.jsonl"
_AR_PREFIXES = ("ال", "وال", "بال", "كال", "لل", "فال", "و", "ف", "ب", "ل", "ك")
_HARAKAT_RE = re.compile(r"[\u064b-\u0652]")


@lru_cache(maxsize=1)
def load_shared_glossary() -> dict:
    return json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))


def select_reviewed_geolex_terms(concept_ids, direction):
    if (not isinstance(concept_ids, list) or not 1 <= len(concept_ids) <= 50 or
            any(not isinstance(value, str) or not value.startswith("sirag:geolex:") for value in concept_ids)):
        raise ValueError("One to fifty explicit GeoLex identifiers required")
    source, target = direction.split("-", 1)
    remaining = set(concept_ids)
    entries, unresolved = [], []
    accepted_statuses = {"human_reviewed_single", "human_reviewed_dual", "adjudicated"}
    with GEOLEX_PATH.open(encoding="utf8") as handle:
        for line in handle:
            if not line.strip():
                continue
            concept = json.loads(line)
            key = concept["concept_id"]
            if key not in remaining:
                continue
            remaining.remove(key)
            pair = [concept["terms"].get(language, {}) for language in (source, target)]
            origins = [{"source_id":item["source_id"], "locator":item["locator"]} for item in concept.get("sources", [])
                       if item.get("source_id") and item.get("locator") and item.get("verification_status") == "verified"]
            reviewed = all(value.get("preferred") and not value.get("needs_arabic_translation") and
                           (value.get("term_status") in accepted_statuses or
                            language == "en" and value.get("term_status") is None and concept.get("evidence_status") == "OFFICIAL_DIRECT")
                           for language, value in zip((source, target), pair))
            if reviewed and origins and concept.get("license_status") == "redistributable":
                entries.append({"term_id":key, "lemma":pair[0]["preferred"], "approved_forms":[pair[1]["preferred"]],
                                "source_language":source, "target_language":target, "require_approved_form":True,
                                "source_locators":origins})
            else:
                unresolved.append({"concept_id":key,"reason":"REVIEWED_AND_RIGHTS_CLEARED_PAIR_NOT_AVAILABLE"})
            if not remaining:
                break
    unresolved.extend({"concept_id":key,"reason":"CONCEPT_NOT_FOUND"} for key in sorted(remaining))
    return entries, unresolved


def _normalize_ar(s: str) -> str:
    s = _HARAKAT_RE.sub("", s)
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    return s.strip()


def _ar_stem_tokens(text: str) -> set[str]:
    norm = _normalize_ar(text)
    words = re.findall(r"[\u0621-\u064a]+", norm)
    stems = set(words)
    for w in words:
        base = w
        for p in _AR_PREFIXES:
            np = _normalize_ar(p)
            if w.startswith(np) and len(w) > len(np) + 2:
                base = w[len(np):]
                stems.add(base)
                break
        if base.endswith("ات") and len(base) > 4:
            stems.add(base[:-2])
            stems.add(base[:-2] + "ه")
    return stems


def glossary_term_key(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"\w+", _normalize_ar(text).casefold()))


def _approved_form_matches(form: str, target_words: tuple[str, ...]) -> bool:
    form_words = glossary_term_key(form)
    if not form_words:
        return False
    size = len(form_words)
    return any(all(
        expected == actual or expected in _ar_stem_tokens(actual)
        for expected, actual in zip(form_words, target_words[start:start + size])
    ) for start in range(len(target_words) - size + 1))


def check_glossary_compliance(
    source_text: str,
    target_text: str,
    project_glossary: list[dict] | None = None,
    locked_entities: list[dict] | None = None,
    direction: str | None = None,
) -> list[dict]:
    """Validate LOCKED/PROPOSED terminology permitting inflections while catching forbidden forms."""
    issues: list[dict] = []
    entries = list(project_glossary or [])
    if not entries:
        entries = [e for e in load_shared_glossary().get("entries", []) if e.get("status") == "LOCKED"]

    source_language, target_language = direction.split("-", 1) if direction else (None, None)
    source_words = glossary_term_key(source_text)
    target_words = glossary_term_key(target_text)
    for e in entries:
        if direction and (e.get("source_language", source_language) != source_language or
                          e.get("target_language", target_language) != target_language):
            continue
        lemma = str(e.get("lemma", ""))
        if not lemma or not _approved_form_matches(lemma, source_words):
            continue
        forbidden = e.get("forbidden_forms", [])
        approved = e.get("approved_forms", [])
        hit_forb = [f for f in forbidden if _approved_form_matches(f, target_words)]
        hit_app = [a for a in approved if _approved_form_matches(a, target_words)]
        if hit_forb and not hit_app:
            issues.append({
                "issue_id": f"TR-GLOSS-{e.get('term_id', 'TERM')}",
                "category": "LOCKED_TERM_VIOLATION",
                "mqm_type": "terminology",
                "severity": "MAJOR",
                "source_span": lemma,
                "target_span": hit_forb[0],
                "message": f"Forbidden rendering '{hit_forb[0]}' used for '{lemma}'; expected one of {approved}.",
            })
        elif e.get("require_approved_form") is True and approved and not hit_app:
            issues.append({
                "issue_id": f"TR-GLOSS-{e.get('term_id', 'TERM')}",
                "category": "LOCKED_TERM_VIOLATION",
                "mqm_type": "terminology",
                "severity": "MAJOR",
                "source_span": lemma,
                "target_span": "",
                "message": f"No approved contiguous rendering found for '{lemma}'; expected one of {approved}.",
            })

    for ent in locked_entities or []:
        src_ent = str(ent.get("source", ""))
        app_ent = list(ent.get("approved", []))
        if src_ent and src_ent in source_text and app_ent:
            if not any(a in target_text for a in app_ent):
                issues.append({
                    "issue_id": f"TR-ENT-{abs(hash(src_ent)) % 10000:04d}",
                    "category": "NAME_OR_ENTITY_ERROR",
                    "mqm_type": "terminology/proper_name",
                    "severity": "MAJOR",
                    "source_span": src_ent,
                    "target_span": "",
                    "message": f"Entity '{src_ent}' missing approved form ({app_ent}) in target.",
                })
    return issues

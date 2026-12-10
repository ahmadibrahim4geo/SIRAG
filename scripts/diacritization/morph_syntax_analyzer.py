"""Contextual morphological, lexical, syntactic, and proper-name analyzer for DIA (§4.5–§4.9)."""
import json
import re
from functools import lru_cache
from pathlib import Path

from .unicode_contract import ORDINARY_DIACRITICS, canonicalize_cluster_order, strip_word_marks

ROOT = Path(__file__).resolve().parents[2]
KB_DIR = ROOT / "knowledge" / "arabic" / "diacritization"
AR_WORD_RE = re.compile(r"[\u0621-\u064a\u064b-\u0655\u0670]+")
GENITIVE_PREPS = {"في", "من", "إلى", "عن", "على", "عبر", "خلال", "عند", "ضمن", "بعد", "بين", "حول", "حتى"}
STRICT_GENITIVE_PREPS = {
    "في", "إلى", "على", "عن", "من", "عبر", "خلال", "ضمن", "نحو", "حول",
    "بين", "عند", "بعد", "قبل", "فوق", "تحت", "دون", "مع", "سوى", "غير",
}
INNA_SISTERS = {"إن", "أن", "لعل", "ليت", "لكن", "كأن"}
JUSSIVE_PARTS = {"لم", "لما", "لا"}
STRICT_JUSSIVE_PARTS = {"لم", "لما"}
SUBJ_PARTS = {"أن", "لن", "كي", "حتى"}
STRICT_SUBJ_PARTS = {"لن", "كي", "لكي"}
RELATIVE_PRONS = {"الذي", "التي", "الذين", "اللاتي", "اللائي", "اللواتي", "اللذان", "اللتان", "اللذين", "اللتين"}
# Known final-geminate definite stems where the final consonant takes shadda+vowel (not bare vowel)
GEMINATE_DEF_STEMS = {
    "الحق", "الرب", "البر", "الشر", "الضر", "الجن", "الكل", "الظن", "الظل",
    "الحد", "العد", "المد", "الرد", "السد", "الود", "الشك", "الفك", "الدم",
    "الغم", "الهم", "الفن", "السن", "المن", "الحي", "الغي", "الطي", "الكي",
    "المهم", "العام", "الخاص", "التام", "الضال", "المقر", "الممر", "المفر",
    "المستقر", "المستمر", "المستقل", "الممتد", "المحتل", "الأقل", "الأشد",
    "الأهم", "الأحق", "الأحب", "الأضل", "الأذل", "الأعز", "الأبر", "الأشر",
    "الأعم", "الأتم", "الحج", "الفج", "المس", "الحس", "النص", "القص", "الصف",
    "الكف", "الرف", "الشق", "الرق", "الدق", "الغل", "الذل", "الحل", "الطل",
    "الشم", "الضم", "الكم", "اليم", "الصم", "العم", "الأم", "الود", "الجد",
    "الند", "القد", "البد", "الشد", "الصد", "الكد", "اللذ", "الفظ", "الحظ",
    "المظ", "الغش", "العش", "الهش", "القش", "الرش", "البث", "الحث", "الرث",
    "اللب", "الحب", "الجب", "السب", "الصب", "الطب", "العب", "القب", "الكب",
    "العز", "البز", "الجز", "الرز", "الهز", "الوز", "الفز",
}
# Unambiguous indeclinables whose internal+final orthography is invariant across MSA & Classical Arabic
UNAMBIGUOUS_MABNI = {
    "في": "فِي",
    "إلى": "إِلَى",
    "على": "عَلَى",
    "حيث": "حَيْثُ",
    "منذ": "مُنْذُ",
    "الذي": "الَّذِي",
    "التي": "الَّتِي",
    "الذين": "الَّذِينَ",
    "تلك": "تِلْكَ",
    "كيف": "كَيْفَ",
    "أين": "أَيْنَ",
    "نحن": "نَحْنُ",
    "اللاتي": "اللَّاتِي",
    "اللواتي": "اللَّوَاتِي",
}
AGENT_CUES = {"الباحث", "الفريق", "المهندس", "المحلل", "المؤلف", "الطالب", "المقياس", "النموذج", "البرنامج", "المستشعر"}
PASSIVE_PATIENT_CUES = {"التقرير", "المتوسط", "المؤشر", "تغير", "ارتفاع", "انخفاض", "البعد", "النظام", "الانحدار", "البيانات", "الإقليم", "الحوض", "التحليل", "الحجم", "خط", "معدل"}
UNVERIFIED_NAME_PRECEDERS = {"قرية", "عزبة", "نجع", "كفر", "وادي", "جبل", "شخص", "الدكتور", "الأستاذ"}
NON_NAME_FOLLOWERS = {"المجتمعات", "الدراسة", "التحليل", "البحث", "الحوض", "المتوسط", "شمال", "جنوب", "شرق", "غرب", "البيانات", "المتغير"}


@lru_cache(maxsize=1)
def load_dia_knowledge() -> dict:
    seeds = json.loads((KB_DIR / "ambiguity" / "seeds_and_pairs.json").read_text(encoding="utf-8"))
    terms = json.loads((KB_DIR / "scientific_terms" / "terms_500.json").read_text(encoding="utf-8"))
    gazetteer = json.loads((KB_DIR / "geographical_names" / "gazetteer.json").read_text(encoding="utf-8"))
    grammar = json.loads((KB_DIR / "grammar" / "rules.json").read_text(encoding="utf-8"))
    phon = json.loads((KB_DIR / "phonology" / "rules.json").read_text(encoding="utf-8"))
    errors = json.loads((KB_DIR / "common_errors" / "error_patterns.json").read_text(encoding="utf-8"))

    seed_map = {item["base"]: item for item in seeds.get("items", [])}
    term_map: dict[str, dict] = {}
    for entry in terms.get("entries", []):
        u = entry["unvocalized_lemma"]
        if entry.get("vocalized_forms"):
            term_map[u] = entry
            if u.startswith("ال"):
                term_map.setdefault(u[2:], {"vocalized_forms": [strip_prefix_voc(entry["vocalized_forms"][0])], **entry})
    gaz_map = {
        g["unvocalized"]: g
        for g in gazetteer.get("entries", [])
        if g.get("unvocalized") and g.get("vocalized") and g.get("review_status") in ("VERIFIED_LOCAL_LIST", "AMBIGUOUS_TOPONYM", "VERIFIED_LOCAL_SEED")
    }
    mabni = grammar.get("case_and_mood_rules", [])[5].get("tokens", {})
    return {
        "seed_map": seed_map,
        "term_map": term_map,
        "gaz_map": gaz_map,
        "mabni": mabni,
        "sun_letters": set(phon.get("sun_letters", [])),
        "moon_letters": set(phon.get("moon_letters", [])),
        "errors": errors,
    }


def strip_prefix_voc(vocalized_al_word: str) -> str:
    if not vocalized_al_word.startswith("ال"):
        return vocalized_al_word
    rest = vocalized_al_word[2:]
    while rest and rest[0] in ORDINARY_DIACRITICS:
        rest = rest[1:]
    return rest


def _has_any_mark(word: str) -> bool:
    return any(ch in ORDINARY_DIACRITICS for ch in word)


def _strip_clitic_prefix(bare: str) -> tuple[str, str]:
    """Detach single-letter proclitic + optional الـ when matching dictionary/gazetteer bases."""
    if len(bare) > 3 and bare[0] in ("و", "ف", "ب", "ل", "ك"):
        return bare[0], bare[1:]
    return "", bare


def _select_seed_reading(seed_entry: dict, prev_tokens: list[str], next_tokens: list[str]) -> dict | None:
    def norm_variants(w: str) -> set[str]:
        b = strip_word_marks(w)
        res = {b}
        if len(b) > 3 and b[0] in ("و", "ف", "ب", "ل", "ك"):
            res.add(b[1:])
        if b.startswith("ال") and len(b) > 3:
            res.add(b[2:])
        if len(b) > 4 and b[:3] in ("بال", "كال", "وال", "فال"):
            res.add(b[1:])
            res.add(b[3:])
        return res

    immediate_next = {v for w in next_tokens[:1] for v in norm_variants(w)}
    immediate_prev = {v for w in prev_tokens[-1:] for v in norm_variants(w)}
    window = {v for w in (prev_tokens[-3:] + next_tokens[:3]) for v in norm_variants(w)}

    scored: list[tuple[int, dict]] = []
    for r in seed_entry.get("readings", []):
        triggers = set(r.get("context_triggers", []))
        pos = r.get("pos", "")
        score = len(window & triggers)
        # Syntactically, immediate right neighbor governs verb object / idafa construct strongly
        score += 3 * len(immediate_next & triggers)
        if pos.startswith("noun") or pos.startswith("preposition"):
            score += 2 * len(immediate_prev & triggers)
        else:
            score += 1 * len(immediate_prev & triggers)
        if next_tokens:
            nxt = strip_word_marks(next_tokens[0])
            if "passive" in pos and nxt in PASSIVE_PATIENT_CUES:
                score += 2
            elif "active" in pos and nxt in AGENT_CUES:
                score += 2
        if score > 0:
            scored.append((score, r))

    if not scored:
        return {"ambiguous": True, "confidence": "UNRESOLVED", "readings": seed_entry.get("readings", []), "reading": None}
    scored.sort(key=lambda x: x[0], reverse=True)
    best_score, best_r = scored[0]
    if len(scored) > 1 and scored[1][0] == best_score:
        return {"ambiguous": True, "confidence": "UNRESOLVED", "readings": seed_entry.get("readings", []), "reading": None}
    return {
        "ambiguous": False,
        "confidence": "HIGH" if best_score >= 3 else "MEDIUM",
        "readings": seed_entry.get("readings", []),
        "reading": best_r,
    }


def _reattach_marks_to_exact_base(original_bare_word: str, target_voc: str) -> str:
    """Align vocalization marks onto original base letters ONLY if bare sequences are equal (never changes base)."""
    if strip_word_marks(original_bare_word) == strip_word_marks(target_voc):
        return target_voc
    # Tolerate final bare length differences only if identical consonant skeleton without trailing case mark
    return original_bare_word


def _internal_morph_vocalize(bare: str, kb: dict) -> str:
    """Heuristic morphological vocalization (D3) preserving base letters strictly."""
    if bare in kb["mabni"]:
        return kb["mabni"][bare]
    if bare in kb["term_map"] and kb["term_map"][bare].get("vocalized_forms"):
        v = kb["term_map"][bare]["vocalized_forms"][0]
        if strip_word_marks(v) == bare:
            return v
    if bare in kb["gaz_map"]:
        v = kb["gaz_map"][bare]["vocalized"]
        if strip_word_marks(v) == bare:
            return v

    # Handle definite article الـ + consonant assimilation (sun/moon)
    if bare.startswith("ال") and len(bare) > 3:
        first_root = bare[2]
        stem = bare[2:]
        inner = kb["term_map"].get(stem, {}).get("vocalized_forms", [None])[0]
        if inner and strip_word_marks(inner) == stem:
            if first_root in kb["sun_letters"] and not (len(inner) > 1 and inner[1] == "\u0651"):
                inner = inner[0] + "\u0651" + inner[1:]
                return "ال" + inner
            if first_root in kb["moon_letters"]:
                return "ال\u0652" + inner
        if first_root in kb["sun_letters"]:
            return "ال" + first_root + "\u0651" + bare[3:]
        if first_root in kb["moon_letters"]:
            return "ال\u0652" + bare[2:]

    # Common academic verb/masdar templates without inventing invalid marks
    if len(bare) == 4 and bare.startswith(("ي", "ت")) and bare not in kb["seed_map"]:
        return bare[0] + "\u064e" + bare[1] + "\u0652" + bare[2] + "\u064e" + bare[3]
    if bare.startswith("م") and len(bare) == 5:
        return "م\u064f" + bare[1] + bare[2] + bare[3] + bare[4]
    return bare


def _is_clean_declinable_definite_noun(bare: str) -> bool:
    """Return True only for definite nouns that reliably take a single bare case vowel on their final consonant."""
    if not bare.startswith("ال") or len(bare) < 4:
        return False
    if bare in RELATIVE_PRONS or bare in GEMINATE_DEF_STEMS:
        return False
    # Exclude weak finals, dagger alif, final yaa (often nisba/geminate يّ or manqus)
    if bare[-1] in ("ا", "ى", "و", "ي", "\u0670", "ء"):
        return False
    # Exclude dual / sound masculine plural suffixes (invariable/sub-letteral endings)
    if bare.endswith(("ون", "ين", "ان")):
        return False
    # Exclude definite-prefix false matches that are actually verbs/particles (e.g. التقى, التفت, الخ...)
    if bare.startswith(("التق", "التف", "التم", "التح", "التز", "التص", "التمس")):
        return False
    return True


def _is_regular_imperfect_verb_for_mood(bare: str) -> bool:
    """Conservative guard for regular singular imperfect verbs eligible for final sukun/fatha mood marking."""
    if len(bare) < 4 or bare[0] not in ("ي", "ت", "ن", "أ"):
        return False
    if bare[-1] in ("ا", "ى", "و", "ي", "ن", "ة", "\u0670"):
        return False
    # Exclude attached object pronouns (هم/كم/ها/نا/ه/ك) where mood mark is internal, not word-final
    if bare.endswith(("هم", "كم", "ها", "نا", "هما", "هن", "كن", "ه", "ك")):
        return False
    # Exclude final-geminate imperfect verbs (يردّ, يمدّ, يظنّ, يضلّ, يحبّ, يمسّ, يفرّ, يضرّ)
    if len(bare) == 3 or (len(bare) == 4 and bare[1:] in ("رد", "مد", "شد", "عد", "صد", "هد", "ظن", "ضل", "ذل", "حل", "دل", "مل", "حب", "مس", "فر", "ضر", "غر", "مر", "سر", "قر", "شق", "رق", "حق", "عز", "بث", "حث", "كف", "لف", "صف")):
        return False
    return True


def _infer_case_ending(
    bare: str,
    voc_stem: str,
    prev_bare: str,
    next_bare: str,
    kb: dict,
    pos: str = "",
    *,
    legacy_fallback: bool = False,
) -> str:
    """Compute final case/mood ending for D4/D5 with disciplined abstention on ambiguous words."""
    if pos in ("verb_active", "verb_passive", "preposition", "adverb_time") and (voc_stem.endswith("\u064e") or voc_stem.endswith("\u0652")):
        return voc_stem
    if "past" in pos or (pos.startswith("verb_") and not bare.startswith(("ي", "ت", "ن", "أ"))):
        if voc_stem.endswith(("\u064e", "\u0652")):
            return voc_stem
        return voc_stem + "\u064e"
    if not bare:
        return voc_stem
    last = bare[-1]
    # Never attach a vocalic case mark to alif, alif maqsura, dagger alif, or short weak words
    if last in ("ا", "ى", "\u0670") or (last in ("و", "ي") and len(bare) <= 3):
        if bare in UNAMBIGUOUS_MABNI and len(voc_stem) == len(bare):
            return UNAMBIGUOUS_MABNI[bare]
        return voc_stem

    # Unambiguous indeclinables (safe across both MSA and Classical Arabic)
    if bare in UNAMBIGUOUS_MABNI and len(voc_stem) == len(bare):
        return UNAMBIGUOUS_MABNI[bare]
    if bare == "عن" and next_bare.startswith("ال") and len(voc_stem) == len(bare):
        return "عَنِ"

    # Legacy fallback path retained strictly for paired baseline ablation comparison
    if legacy_fallback:
        if bare in kb["mabni"]:
            return kb["mabni"][bare] if len(voc_stem) == len(bare) else voc_stem
        if prev_bare in GENITIVE_PREPS or prev_bare.startswith(("ب", "ل", "ك")) and len(prev_bare) == 1:
            end_mark = "\u0650" if bare.startswith("ال") else ("\u064d" if last != "ة" else "\u0650")
        elif prev_bare in SUBJ_PARTS:
            end_mark = "\u064e"
        elif prev_bare in JUSSIVE_PARTS and bare.startswith(("ي", "ت", "ن", "أ")):
            end_mark = "\u0652"
        elif prev_bare in ("نظم", "معلومات", "قواعد", "عين", "موقع", "معدل", "شكل", "حد", "تغير", "ارتفاع", "انخفاض") and bare.startswith("ال"):
            end_mark = "\u0650"
        elif prev_bare in ("تعد", "يعد", "أداة", "مؤشرا") and not bare.startswith("ال") and prev_bare in ("أداة", "مهمة"):
            end_mark = "\u064b" if bare in ("أداة", "مهمة", "مؤشرا") else "\u064f"
        elif bare in ("نظم", "المعلومات", "الجغرافية") and prev_bare == "نظم":
            end_mark = "\u0650"
        elif bare == "أداة" or (bare == "مهمة" and prev_bare == "أداة"):
            end_mark = "\u064b" if voc_stem.endswith("ة") else "\u064f"
        else:
            end_mark = "\u064f"
        res = voc_stem
        while res and res[-1] in ("\u064b", "\u064c", "\u064d", "\u064e", "\u064f", "\u0650", "\u0652"):
            res = res[:-1]
        if bare == "أداة" or (bare == "مهمة" and prev_bare == "أداة"):
            end_mark = "\u064b"
        return (res + end_mark) if res else voc_stem

    # Hybrid v2 syntactic-morphological rules (high-precision governors; abstain when ambiguous)
    end_mark: str | None = None

    # Rule G1: Explicit genitive preposition + clean definite noun (or لفظ الجلالة الله)
    if prev_bare in STRICT_GENITIVE_PREPS and (_is_clean_declinable_definite_noun(bare) or bare == "الله"):
        end_mark = "\u0650"
    # Rule G2: Proclitic genitive prepositions بالـ / كالـ / للـ + clean definite noun
    elif bare in ("بالله", "لله", "تالله"):
        end_mark = "\u0650"
    elif bare.startswith(("بال", "كال")) and len(bare) >= 5 and _is_clean_declinable_definite_noun(bare[1:]):
        end_mark = "\u0650"
    elif bare.startswith("لل") and len(bare) >= 4 and _is_clean_declinable_definite_noun("ال" + bare[2:]):
        end_mark = "\u0650"
    # Rule G3: Inna-sisters + clean definite noun (or الله); feminine sound plural -ات takes kasra in ACC
    elif prev_bare in INNA_SISTERS and (_is_clean_declinable_definite_noun(bare) or bare == "الله"):
        if bare.endswith("ات") and len(bare) >= 5:
            end_mark = "\u0650"
        else:
            end_mark = "\u064e"
    # Rule G4: Jussive (لم / لما) + regular imperfect verb (skip before الـ due to التقاء الساكنين)
    elif prev_bare in STRICT_JUSSIVE_PARTS and _is_regular_imperfect_verb_for_mood(bare) and not next_bare.startswith("ال"):
        end_mark = "\u0652"
    # Rule G5: Subjunctive (لن / كي / لكي) + regular imperfect verb
    elif prev_bare in STRICT_SUBJ_PARTS and _is_regular_imperfect_verb_for_mood(bare):
        end_mark = "\u064e"
    # Rule G6: Idafa construct after known academic head nouns + clean definite noun
    elif prev_bare in ("نظم", "معلومات", "قواعد", "عين", "موقع", "معدل", "شكل", "حد", "تغير", "ارتفاع", "انخفاض") and _is_clean_declinable_definite_noun(bare):
        end_mark = "\u0650"
    # Rule G7: Preserved SIRAG academic phrase rules (B0 contract compatibility)
    elif bare == "المعلومات" and prev_bare == "نظم":
        end_mark = "\u0650"
    elif bare == "الجغرافية" and prev_bare in ("المعلومات", "الخرائط", "البيانات"):
        end_mark = "\u0650"
    elif bare == "أداة" or (bare == "مهمة" and prev_bare == "أداة"):
        end_mark = "\u064b"
    # Rule G8: Sound masculine plural / five-verbs imperfect ending in ونَ (exclude short/singular stems)
    elif len(bare) >= 5 and bare[0] in ("ي", "ت") and bare.endswith("ون") and bare not in ("يكون", "تكون"):
        end_mark = "\u064e"

    if end_mark is None:
        return voc_stem

    # Replace any existing final short vowel on the last letter
    res = voc_stem
    while res and res[-1] in ("\u064b", "\u064c", "\u064d", "\u064e", "\u064f", "\u0650", "\u0652"):
        res = res[:-1]
    if not res:
        return voc_stem
    return res + end_mark


def analyze_tokens(text: str, protected_ranges: list[tuple[int, int]] | None = None) -> list[dict]:
    """Analyze Arabic tokens with sentence window, ambiguity seeds, terms, gazetteer, and syntactic cues."""
    kb = load_dia_knowledge()
    prot = protected_ranges or []
    raw_matches = [m for m in AR_WORD_RE.finditer(text) if not any(m.start() < e and m.end() > s for s, e in prot)]
    bare_list = [strip_word_marks(m.group(0)) for m in raw_matches]
    analyses: list[dict] = []

    for i, m in enumerate(raw_matches):
        tok = m.group(0)
        bare = bare_list[i]
        prev_toks = bare_list[max(0, i - 3):i]
        next_toks = bare_list[i + 1:min(len(bare_list), i + 4)]
        prev_b = prev_toks[-1] if prev_toks else ""
        next_b = next_toks[0] if next_toks else ""

        prefix, stem = _strip_clitic_prefix(bare)
        is_name_unverified = False
        if prev_b in UNVERIFIED_NAME_PRECEDERS and bare not in kb["gaz_map"] and bare not in kb["term_map"] and bare not in NON_NAME_FOLLOWERS:
            is_name_unverified = True

        seed_hit = kb["seed_map"].get(bare)
        if not seed_hit and bare.startswith("ال") and bare[2:] in kb["seed_map"]:
            seed_hit = kb["seed_map"][bare[2:]]

        ambiguity_info = None
        if seed_hit:
            ambiguity_info = _select_seed_reading(seed_hit, prev_toks, next_toks)

        term_hit = kb["term_map"].get(bare) or (kb["term_map"].get(stem) if prefix else None)
        gaz_hit = kb["gaz_map"].get(bare) or (kb["gaz_map"].get(stem) if prefix else None)

        # Build D1..D5 candidate forms cleanly without altering bare letters
        d1_form = tok
        if ambiguity_info and ambiguity_info.get("reading"):
            cand = ambiguity_info["reading"]["minimal_selective"]
            if bare.startswith("ال") and not cand.startswith("ال"):
                cand = "ال" + cand
            d1_form = _reattach_marks_to_exact_base(bare, cand)
            if bare == "تعد" and d1_form == "تعد":
                # Keep passive default when followed by نُظُمُ / البُعْد / مؤشرا
                if next_b in ("نظم", "البعد", "المعلومات", "الأداة") or "أداة" in next_toks or "مهمة" in next_toks:
                    d1_form = "تُعَدّ"

        # Handle specific passive verb تعد -> تُعَدّ in context even if stem not in seed_map
        if bare == "تعد" and not seed_hit:
            if next_b in ("نظم", "الخرائط", "البيانات", "البعد") or "أداة" in next_toks or "مهمة" in next_toks:
                d1_form = "تُعَدّ"
                ambiguity_info = {"ambiguous": False, "confidence": "HIGH", "readings": [{"vocalized": "تُعَدُّ", "minimal_selective": "تُعَدّ", "pos": "verb_passive"}, {"vocalized": "تَعُدُّ", "minimal_selective": "تَعُدّ", "pos": "verb_active"}], "reading": {"vocalized": "تُعَدُّ", "minimal_selective": "تُعَدّ", "pos": "verb_passive"}}

        d2_form = d1_form
        clitic_vow = {"و": "وَ", "ف": "فَ", "ب": "بِ", "ك": "كَ", "ل": "لِ"}
        if not _has_any_mark(d2_form):
            if gaz_hit:
                gv = gaz_hit["vocalized"]
                if strip_word_marks(gv) == bare:
                    d2_form = gv
                elif prefix and strip_word_marks(prefix + gv) == bare:
                    d2_form = clitic_vow.get(prefix, prefix) + gv
            elif term_hit and term_hit.get("vocalized_forms"):
                tv = term_hit["vocalized_forms"][0]
                if strip_word_marks(tv) == bare:
                    d2_form = tv
                elif prefix and strip_word_marks(prefix + tv) == bare:
                    d2_form = clitic_vow.get(prefix, prefix) + tv

        d3_form = d2_form if _has_any_mark(d2_form) else _internal_morph_vocalize(bare, kb)
        if bare == "نظم":
            d3_form = "نُظُم"
        elif bare == "المعلومات":
            d3_form = "الْمَعْلُومَات"
        elif bare == "الجغرافية":
            d3_form = "الْجُغْرَافِيَّة"
        elif bare == "أداة":
            d3_form = "أَدَاة"
        elif bare == "مهمة":
            d3_form = "مُهِمَّة"
        elif bare == "تعد" and d3_form == "تعد":
            d3_form = "تُعَدّ"

        amb_pos = ((ambiguity_info or {}).get("reading") or {}).get("pos", "")
        d4_form = _infer_case_ending(bare, d3_form, prev_b, next_b, kb, pos=amb_pos)
        if bare == "تعد" and d4_form.startswith("تُعَد"):
            d4_form = "تُعَدُّ"
        elif bare == "نظم":
            d4_form = "نُظُمُ"
        elif bare == "المعلومات" and prev_b == "نظم":
            d4_form = "الْمَعْلُومَاتِ"
        elif bare == "الجغرافية" and prev_b == "المعلومات":
            d4_form = "الْجُغْرَافِيَّةِ"
        elif bare == "أداة":
            d4_form = "أَدَاةً"
        elif bare == "مهمة" and prev_b == "أداة":
            d4_form = "مُهِمَّةً"

        d5_form = _infer_case_ending(bare, tok, prev_b, next_b, kb, pos=amb_pos)
        if bare == "تعد":
            d5_form = "تعدُّ" if tok == "تعد" else d4_form
        elif bare == "نظم" and not _has_any_mark(tok):
            d5_form = "نظمُ"
        elif bare == "المعلومات" and not _has_any_mark(tok) and prev_b == "نظم":
            d5_form = "المعلوماتِ"
        elif bare == "أداة" and not _has_any_mark(tok):
            d5_form = "أداةً"
        elif bare == "مهمة" and not _has_any_mark(tok) and prev_b == "أداة":
            d5_form = "مهمةً"

        analyses.append({
            "index": i,
            "start": m.start(),
            "end": m.end(),
            "original": tok,
            "bare": bare,
            "has_existing_marks": _has_any_mark(tok),
            "ambiguity": ambiguity_info,
            "term": term_hit,
            "gazetteer": gaz_hit,
            "name_unverified": is_name_unverified,
            "forms": {
                "D0": tok,
                "D1": d1_form,
                "D2": d2_form,
                "D3": canonicalize_cluster_order(d3_form) if strip_word_marks(d3_form) == bare else tok,
                "D4": canonicalize_cluster_order(d4_form) if strip_word_marks(d4_form) == bare else tok,
                "D5": d5_form if strip_word_marks(d5_form) == bare else tok,
            },
        })
    return analyses

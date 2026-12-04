"""MQM profile scoring (SIRAG-MQM-derived-1-5-10 vs MQM-0-1-5-25), CJK tokenization, chrF++, and case evaluation (§11.2)."""
import re

MQM_PROFILES = {
    "SIRAG-MQM-derived-1-5-10": {"INFO": 0, "MINOR": 1, "MAJOR": 5, "CRITICAL": 10},
    "MQM-0-1-5-25": {"INFO": 0, "MINOR": 1, "MAJOR": 5, "CRITICAL": 25},
}
_CJK_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff]")


def count_target_units(text: str, language: str = "ar") -> tuple[int, str]:
    """Explicit unit counter distinguishing CJK characters from space-delimited words (§11.2)."""
    lang = language.split("-")[0].lower()
    if lang in ("zh", "ja") or (_CJK_RE.search(text) and " " not in text.strip()):
        cjk_chars = len(re.findall(r"[^\s]", text))
        return max(1, cjk_chars), "cjk_characters"
    return max(1, len(text.split())), "words"


def compute_mqm_score(issues: list[dict], target_text: str, target_lang: str = "ar", profile: str = "SIRAG-MQM-derived-1-5-10") -> dict:
    if profile not in MQM_PROFILES:
        raise ValueError(f"Unknown MQM profile: {profile}")
    weights = MQM_PROFILES[profile]
    denom, unit_name = count_target_units(target_text, target_lang)
    weighted_sum = 0
    by_sev = {"CRITICAL": 0, "MAJOR": 0, "MINOR": 0, "INFO": 0}
    for iss in issues:
        sev = str(iss.get("severity", "MINOR")).upper()
        by_sev[sev] = by_sev.get(sev, 0) + 1
        weighted_sum += weights.get(sev, 1)
    rate_per_1000 = round((weighted_sum / denom) * 1000.0, 2)
    return {
        "profile": profile,
        "weights": weights,
        "denominator": denom,
        "denominator_unit": unit_name,
        "weighted_error_points": weighted_sum,
        "error_rate_per_1000_units": rate_per_1000,
        "counts_by_severity": by_sev,
    }


def compute_chrf_plus_plus(reference: str, hypothesis: str, beta: float = 2.0) -> float:
    """Deterministic auxiliary chrF++ score (character 1..6-grams + word 1..2-grams)."""
    def char_ngrams(s: str, n: int) -> dict[str, int]:
        out: dict[str, int] = {}
        for i in range(max(0, len(s) - n + 1)):
            g = s[i:i + n]
            out[g] = out.get(g, 0) + 1
        return out

    def word_ngrams(s: str, n: int) -> dict[tuple[str, ...], int]:
        toks = s.split()
        out: dict[tuple[str, ...], int] = {}
        for i in range(max(0, len(toks) - n + 1)):
            g = tuple(toks[i:i + n])
            out[g] = out.get(g, 0) + 1
        return out

    scores = []
    for n in range(1, 7):
        r, h = char_ngrams(reference, n), char_ngrams(hypothesis, n)
        overlap = sum(min(cnt, r.get(g, 0)) for g, cnt in h.items())
        rt, ht = sum(r.values()), sum(h.values())
        if rt and ht and overlap:
            p, rc = overlap / ht, overlap / rt
            scores.append((1 + beta**2) * p * rc / (beta**2 * p + rc))
        else:
            scores.append(0.0)
    for n in (1, 2):
        r, h = word_ngrams(reference, n), word_ngrams(hypothesis, n)
        overlap = sum(min(cnt, r.get(g, 0)) for g, cnt in h.items())
        rt, ht = sum(r.values()), sum(h.values())
        if rt and ht and overlap:
            p, rc = overlap / ht, overlap / rt
            scores.append((1 + beta**2) * p * rc / (beta**2 * p + rc))
        else:
            scores.append(0.0)
    return round(100.0 * sum(scores) / len(scores), 2)


def evaluate_tr_benchmark_case(case: dict, pipeline_mod=None) -> dict:
    """Evaluate a planted-error or clean-control TR benchmark case."""
    from .pipeline import audit_translation_pair

    inp = case.get("input") or {}
    src = str(inp.get("source", ""))
    tgt = str(inp.get("target", ""))
    exp = case.get("expected") or {}
    direction = str(case.get("direction") or "en-ar")

    audit = audit_translation_pair(
        source_text=src,
        target_text=tgt,
        direction=direction,
        protected_spans=case.get("protected_spans", []),
        project_glossary=inp.get("glossary"),
        locked_entities=inp.get("locked_entities"),
        requested_level=str(case.get("mode") or "L2"),
    )
    cats_found = {i["category"] for i in audit["issues"]}
    err_detected = len(audit["issues"]) > 0
    want_err = bool(exp.get("error_detected", False))
    expected_cats = set(exp.get("expected_categories", []))

    issues = []
    if want_err and not err_detected:
        issues.append(f"Missed planted error; expected one of {sorted(expected_cats)}")
    elif not want_err and err_detected:
        issues.append(f"False positive on clean control: {sorted(cats_found)}")
    elif expected_cats and not (expected_cats & cats_found):
        issues.append(f"Wrong error category: expected any of {sorted(expected_cats)}, got {sorted(cats_found)}")

    # Verify T3 experimental cap invariant
    if exp.get("language_tier") == "T3_EXPERIMENTAL" and audit["effective_assurance_level"] not in ("L0", "L1"):
        issues.append(f"T3 exceeded L1 assurance cap: {audit['effective_assurance_level']}")

    return {
        "passed": len(issues) == 0,
        "engine_mode": "sirag_tr_engine_v1",
        "categories_found": sorted(cats_found),
        "mqm": audit["mqm"],
        "issues": issues,
    }

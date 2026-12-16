"""SIRAG P13 reference implementation — Quranic reference adapter and gates Q1/Q2.

Addendum: docs/SIRAG_P13_DELEGATED_REVIEW_AND_EVIDENCE_TIERS_ADDENDUM.ar.md §4.

Reverence and integrity rules enforced here (addendum §4.2):
  * Source files are cached outside the repository and are NEVER modified or redistributed
    (Tanzil: CC BY 3.0, verbatim only; Quranic Arabic Corpus 0.4: GPL, verbatim only).
  * Every load verifies the sha256 recorded at registration time.
  * Gates only READ Quranic text. No synthetic errors are ever injected into it.
  * Pause/section marks are dropped only in an in-memory comparison view.
  * Results belong to stratum "classical_quranic" and must not be mixed with msa_academic metrics.

CLI examples:
  python quran_reference.py register --kind tanzil_simple --file C:/path/quran-simple.txt --source-url https://tanzil.net/download/
  python quran_reference.py fetch --kind tanzil_simple --allow-network     # downloads, then registers
  python quran_reference.py q1 --repo "D:/My Software/Skills/SIRAG"        # proofread false-positive gate
  python quran_reference.py q2 --repo "D:/My Software/Skills/SIRAG" --mode D5
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import sys
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Callable, Iterable

# Verify on first use: Tanzil download form parameters (simple text, no pause marks, txt "sura|aya|text").
DEFAULT_URLS = {
    "tanzil_simple": "https://tanzil.net/pub/download/index.php?marks=false&sajdah=false&rub=false&tatweel=false&quranType=simple&outType=txt-2&agree=true",
}
LICENSES = {
    "tanzil_simple": "Tanzil Quran Text, CC BY 3.0, verbatim copies only; attribution + link to https://tanzil.net required",
    "qac_morphology": "Quranic Arabic Corpus 0.4 (C) Kais Dukes, GNU GPL, verbatim copies only; attribution + link to https://corpus.quran.com required",
}
USER_AGENT = "SIRAG-P13-reference/0.1 (local evaluation; contact: repository owner)"

HARAKAT = {chr(c) for c in range(0x064B, 0x0653)}  # fathatan..sukun
DAGGER_ALEF = "\u0670"
VIEW_DROP = {chr(c) for c in range(0x06D6, 0x06EE)} | {"\u06DE", "\u06E9", "\u0640"}  # pause/section marks, tatweel
AR_WORD_RE = re.compile(r"[\u0621-\u064A\u064B-\u0652\u0670\u0671]+")


# ----------------------------------------------------------------------------- cache
def cache_dir(*, create: bool = True) -> Path:
    base = os.environ.get("SIRAG_CACHE_DIR")
    if base:
        root = Path(base)
    elif os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SIRAG" / "cache"
    else:
        root = Path.home() / ".cache" / "sirag"
    d = root / "quran"
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def _manifest_path() -> Path:
    return cache_dir(create=False) / "cache_manifest.json"


def _load_manifest() -> dict:
    p = _manifest_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _assert_outside_repo(path: Path) -> None:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "SKILL.md").exists() and (parent / "AGENTS.md").exists():
            if parent in path.resolve().parents:
                raise RuntimeError(f"Refusing to cache Quranic sources inside the repository: {path}")
            return


def register(
    kind: str,
    file: Path,
    source_url: str,
    *,
    distribution_url: str | None = None,
    commit_or_release: str | None = None,
    integrity_level: str = "LOCAL_HASH_ONLY",
) -> dict:
    if kind not in LICENSES:
        raise ValueError(f"Unknown kind {kind}")
    target = cache_dir() / f"{kind}{file.suffix or '.txt'}"
    _assert_outside_repo(target)
    if file.resolve() != target.resolve():
        shutil.copyfile(file, target)  # byte-for-byte copy: verbatim
    entry = {
        "file": target.name,
        "sha256": _sha256(target),
        "source_url": source_url,
        "distribution_url": distribution_url or source_url,
        "commit_or_release": commit_or_release,
        "integrity_level": integrity_level,
        "license": LICENSES[kind],
        "registered_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
    }
    m = _load_manifest()
    m[kind] = entry
    _manifest_path().write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    return entry


def fetch(kind: str, allow_network: bool) -> dict:
    if not allow_network:
        raise PermissionError("Network access requires --allow-network (AGENTS.md: no silent downloads)")
    url = DEFAULT_URLS.get(kind)
    if not url:
        raise ValueError(f"No default URL for {kind}; download manually and use 'register'")
    tmp = cache_dir() / f".{kind}.download"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r, tmp.open("wb") as f:
        shutil.copyfileobj(r, f)
    entry = register(kind, tmp, url)
    tmp.unlink(missing_ok=True)
    return entry


def _verified_path(kind: str) -> Path:
    entry = _load_manifest().get(kind)
    if not entry:
        raise FileNotFoundError(f"{kind} not registered; run 'fetch' or 'register' first")
    p = cache_dir() / entry["file"]
    if _sha256(p) != entry["sha256"]:
        raise RuntimeError(f"{kind}: sha256 mismatch — cached source changed; re-register from the official source")
    return p


# ----------------------------------------------------------------------------- loaders
def load_tanzil(path: Path | None = None) -> list[tuple[int, int, str]]:
    """Return [(sura, aya, text)] exactly as distributed (license/comment lines skipped)."""
    if path is None:
        verses, _ = read_registered_tanzil()
        return verses
    return _parse_tanzil(path.read_bytes().decode("utf-8-sig"))


def read_registered_tanzil() -> tuple[list[tuple[int, int, str]], dict]:
    """Read and hash the same bytes used in the comparison, without creating cache files."""
    entry = _load_manifest().get("tanzil_simple")
    if not entry:
        raise FileNotFoundError("tanzil_simple not registered")
    filename = entry["file"]
    if not isinstance(filename, str) or Path(filename).name != filename or filename in ("", ".", ".."):
        raise ValueError("Invalid Tanzil cache filename")
    root = cache_dir(create=False).resolve(strict=True)
    path = (root / filename).resolve(strict=True)
    if path.parent != root:
        raise ValueError("Registered Tanzil source leaves the cache")
    _assert_outside_repo(path)
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise RuntimeError("Tanzil cache SHA-256 mismatch")
    return _parse_tanzil(raw.decode("utf-8-sig")), {
        "dataset": "tanzil_simple",
        "source_url": "https://tanzil.net/",
        "license": LICENSES["tanzil_simple"],
        "sha256": entry["sha256"],
        "integrity_level": entry.get("integrity_level"),
    }


def _parse_tanzil(text: str) -> list[tuple[int, int, str]]:
    verses = []
    seen = set()
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("|", 2)
        if len(parts) != 3 or not parts[0].isdigit() or not parts[1].isdigit():
            raise ValueError("Unexpected Tanzil line format")
        address = int(parts[0]), int(parts[1])
        if not (1 <= address[0] <= 114 and address[1] >= 1 and parts[2].strip()) or address in seen:
            raise ValueError("Invalid or duplicate Tanzil verse address")
        seen.add(address)
        verses.append((*address, parts[2]))
    if not verses:
        raise ValueError("Empty Tanzil text")
    return verses


def load_qac_morphology(path: Path | None = None) -> dict[tuple[int, int, int], list[dict]]:
    """Parse QAC 0.4 morphology: LOCATION<TAB>FORM<TAB>TAG<TAB>FEATURES, grouped by (sura, aya, word)."""
    p = path or _verified_path("qac_morphology")
    words: dict[tuple[int, int, int], list[dict]] = {}
    loc_re = re.compile(r"\((\d+):(\d+):(\d+):(\d+)\)")
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#") or line.startswith("LOCATION"):
            continue
        loc, form, tag, feats = line.split("\t")
        m = loc_re.fullmatch(loc)
        if not m:
            continue
        s, a, w, seg = map(int, m.groups())
        fdict = {}
        for f in feats.split("|"):
            k, _, v = f.partition(":")
            fdict[k] = v if _ else True
        words.setdefault((s, a, w), []).append({"segment": seg, "form_bw": form, "tag": tag, "features": fdict})
    return words


def comparison_view(text: str) -> str:
    """In-memory view for comparison only (never written back)."""
    return "".join(ch for ch in unicodedata.normalize("NFC", text) if ch not in VIEW_DROP)


def strip_harakat(text: str) -> str:
    return "".join(ch for ch in text if ch not in HARAKAT)


# ----------------------------------------------------------------------------- Q2 metric
def _clusters(word: str) -> list[tuple[str, frozenset]]:
    out: list[list] = []
    for ch in word:
        if ch in HARAKAT and out:
            out[-1][1].add(ch)
        elif ch in HARAKAT:
            continue
        else:
            out.append([ch, set()])
    return [(b, frozenset(m)) for b, m in out]


def placed_mark_precision(reference: str, hypothesis: str) -> dict:
    """Precision, recall, coverage (bounded in [0,1]), and abstain rate of placed marks,
    split internal vs final cluster. Words whose base letters differ are counted as alignment violations."""
    stats = Counter()
    ref_w, hyp_w = AR_WORD_RE.findall(reference), AR_WORD_RE.findall(hypothesis)
    if len(ref_w) != len(hyp_w):
        return {"alignment_violation": True, "ref_words": len(ref_w), "hyp_words": len(hyp_w)}
    for rw, hw in zip(ref_w, hyp_w):
        rc, hc = _clusters(rw), _clusters(hw)
        if [b for b, _ in rc] != [b for b, _ in hc]:
            stats["word_alignment_violations"] += 1
            continue
        for i, ((_, rm), (_, hm)) in enumerate(zip(rc, hc)):
            pos = "final" if i == len(rc) - 1 else "internal"
            stats[f"{pos}_total_positions"] += 1
            ref_has = bool(rm)
            hyp_has = bool(hm)
            if ref_has:
                stats[f"{pos}_ref_marked"] += 1
            if hyp_has:
                stats[f"{pos}_placed"] += 1
                if ref_has:
                    stats[f"{pos}_placed_on_ref_marked"] += 1
                else:
                    stats[f"{pos}_spurious_on_ref_unmarked"] += 1
                if hm == rm:
                    stats[f"{pos}_correct"] += 1
    res = {"alignment_violation": False, **stats}
    for pos in ("internal", "final"):
        placed = stats[f"{pos}_placed"]
        ref_marked = stats[f"{pos}_ref_marked"]
        placed_on_marked = stats[f"{pos}_placed_on_ref_marked"]
        correct = stats[f"{pos}_correct"]
        res[f"{pos}_precision"] = round(correct / placed, 6) if placed else None
        res[f"{pos}_recall"] = round(correct / ref_marked, 6) if ref_marked else None
        res[f"{pos}_coverage"] = round(placed_on_marked / ref_marked, 6) if ref_marked else None
        res[f"{pos}_abstain_rate"] = round(1.0 - (placed_on_marked / ref_marked), 6) if ref_marked else None
    return res


# ----------------------------------------------------------------------------- gates
ERROR_CATEGORIES = ["spelling", "grammar"]
ADVISORY_CATEGORIES = ["punctuation", "style", "terminology"]


def q1_false_positive_gate(verses: Iterable[tuple[int, int, str]], detect: Callable[[str, list], dict]) -> dict:
    """Run the proofreader READ-ONLY on each verse. Every error-class issue is a checker defect
    or a classical construction to annotate (CLASSICAL_VALID_CONSTRUCTION)."""
    flags, advisory, tokens = [], Counter(), 0
    for s, a, text in verses:
        view = comparison_view(text)
        tokens += len(AR_WORD_RE.findall(view))
        out = detect(view, ERROR_CATEGORIES + ADVISORY_CATEGORIES)
        for issue in out.get("issues", []):
            if issue["category"] in ERROR_CATEGORIES:
                flags.append({"ref": f"{s}:{a}", "rule_id": issue["rule_id"], "original": issue["original"], "category": issue["category"], "triage": "PENDING"})
            else:
                advisory[issue["rule_id"]] += 1
    return {
        "gate": "Q1", "stratum": "classical_quranic", "tokens": tokens,
        "error_class_flags": len(flags), "error_flag_rate": round(len(flags) / tokens, 8) if tokens else None,
        "flags_by_rule": dict(Counter(f["rule_id"] for f in flags)), "advisory_by_rule": dict(advisory),
        "flags": flags, "acceptance": "0 unexplained ERROR flags after triage",
        "tier_if_pass": "EXTERNAL_GOLD_EVALUATED",
    }


from difflib import SequenceMatcher

# Minimal Buckwalter-to-Arabic consonant skeleton table for derived non-mutating alignment only
_BW_TO_BARE = {
    "'": "ء", ">": "أ", "&": "ؤ", "<": "إ", "}": "ئ", "A": "ا", "b": "ب", "p": "ة",
    "t": "ت", "v": "ث", "j": "ج", "H": "ح", "x": "خ", "d": "د", "*": "ذ", "r": "ر",
    "z": "ز", "s": "س", "$": "ش", "S": "ص", "D": "ض", "T": "ط", "Z": "ظ", "E": "ع",
    "g": "غ", "f": "ف", "q": "ق", "k": "ك", "l": "ل", "m": "م", "n": "ن", "h": "ه",
    "w": "و", "Y": "ى", "y": "ي", "{": "ا", "|": "ا",
}
_SKELETON_NORM = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
_MABNI_INVARIANT_BARE = {
    "حيث", "منذ", "الذي", "التي", "الذين", "اللاتي", "اللائي", "اللواتي",
    "تلك", "ذلك", "هذا", "هذه", "هؤلاء", "كيف", "أين", "نحن", "أنت", "أنتم",
    "هو", "هي", "هم", "هن", "أنا", "متى", "أيان", "الآن", "أمس", "قط",
}


def _bw_word_skeleton(segs: list[dict]) -> str:
    raw = "".join(_BW_TO_BARE.get(ch, "") for sg in segs for ch in sg.get("form_bw", ""))
    return raw.translate(_SKELETON_NORM)


def _ar_word_skeleton(bare: str) -> str:
    return bare.translate(_SKELETON_NORM)


def align_tanzil_qac_verse(
    analyses: list[dict],
    verse_qac: list[list[dict]],
) -> tuple[list[tuple[int, int, dict, list[dict]]], int]:
    """Derived in-memory alignment between Tanzil tokens and QAC words without modifying raw Quranic text.
    Returns (aligned_pairs_of_(tanzil_1idx, qac_1idx, tok, segs), unaligned_qac_words)."""
    if len(analyses) == len(verse_qac):
        return [(i + 1, i + 1, tok, segs) for i, (tok, segs) in enumerate(zip(analyses, verse_qac))], 0

    t_skels = [_ar_word_skeleton(t["bare"]) for t in analyses]
    q_skels = [_bw_word_skeleton(segs) for segs in verse_qac]
    sm = SequenceMatcher(None, t_skels, q_skels, autojunk=False)
    aligned: list[tuple[int, int, dict, list[dict]]] = []
    matched_q: set[int] = set()
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                ti, qi = i1 + k, j1 + k
                aligned.append((ti + 1, qi + 1, analyses[ti], verse_qac[qi]))
                matched_q.add(qi)
        elif tag == "replace" and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1):
                ti, qi = i1 + k, j1 + k
                # Conservative similarity gate: only align 1:1 replacements with high skeleton overlap
                if SequenceMatcher(None, t_skels[ti], q_skels[qi]).ratio() >= 0.72:
                    aligned.append((ti + 1, qi + 1, analyses[ti], verse_qac[qi]))
                    matched_q.add(qi)
    unaligned_q = len(verse_qac) - len(matched_q)
    return aligned, unaligned_q


def q2_diacritization_gate(verses: Iterable[tuple[int, int, str]], diacritize: Callable[[str], str]) -> dict:
    agg, violations = Counter(), 0
    for s, a, text in verses:
        ref = comparison_view(text)
        hyp = diacritize(strip_harakat(ref))
        r = placed_mark_precision(ref, hyp)
        if r.get("alignment_violation"):
            violations += 1
            continue
        for k, v in r.items():
            if isinstance(v, int) and not isinstance(v, bool):
                agg[k] += v
    res = {"gate": "Q2", "stratum": "classical_quranic", "verse_alignment_violations": violations, **agg}
    for pos in ("internal", "final"):
        p = agg[f"{pos}_placed"]
        ref_m = agg[f"{pos}_ref_marked"]
        placed_on_m = agg[f"{pos}_placed_on_ref_marked"]
        corr = agg[f"{pos}_correct"]
        res[f"{pos}_precision"] = round(corr / p, 6) if p else None
        res[f"{pos}_recall"] = round(corr / ref_m, 6) if ref_m else None
        res[f"{pos}_coverage"] = round(placed_on_m / ref_m, 6) if ref_m else None
        res[f"{pos}_abstain_rate"] = round(1.0 - (placed_on_m / ref_m), 6) if ref_m else None
    res["targets"] = {"internal_precision": 0.97, "final_precision": 0.90, "rule": "first run = baseline; then no regression"}
    return res


def q3_morphology_gate(
    verses: Iterable[tuple[int, int, str]],
    qac_words: dict[tuple[int, int, int], list[dict]],
    analyze_fn: Callable[[str], list[dict]],
) -> dict:
    """Gate Q3: Parse QAC 0.4 morphology and evaluate SIRAG morph_syntax_analyzer against QAC POS & case/mood."""
    total_qac_words = len(qac_words)
    total_qac_segments = sum(len(segs) for segs in qac_words.values())
    multi_segment_words = sum(1 for segs in qac_words.values() if len(segs) > 1)
    pos_counts: Counter = Counter()
    case_counts: Counter = Counter()
    mood_counts: Counter = Counter()
    roots: set[str] = set()
    lemmas: set[str] = set()

    for segs in qac_words.values():
        for seg in segs:
            pos_counts[seg["tag"]] += 1
            feats = seg["features"]
            for c in ("NOM", "ACC", "GEN"):
                if c in feats:
                    case_counts[c] += 1
            if "MOOD" in feats:
                mood_counts[str(feats["MOOD"])] += 1
            elif seg["tag"] == "V" and "IMPF" in feats:
                mood_counts["IND"] += 1
            if "ROOT" in feats and isinstance(feats["ROOT"], str):
                roots.add(feats["ROOT"])
            if "LEM" in feats and isinstance(feats["LEM"], str):
                lemmas.add(feats["LEM"])

    # Expected Arabic case/mood marks from QAC 0.4
    case_to_marks = {
        "NOM": {"\u064f", "\u064c"},
        "ACC": {"\u064e", "\u064b"},
        "GEN": {"\u0650", "\u064d"},
    }
    mood_to_marks = {
        "IND": {"\u064f"},
        "SUBJ": {"\u064e"},
        "JUS": {"\u0652"},
    }

    exact_aligned_verses = 0
    orthography_diff_verses = 0
    derived_aligned_verses = 0
    derived_aligned_words = 0
    explicitly_unaligned_qac_words = 0
    eval_stats: Counter = Counter()
    per_category: dict[str, Counter] = {
        "NOM": Counter(),
        "ACC": Counter(),
        "GEN": Counter(),
        "MOOD_IND": Counter(),
        "MOOD_SUBJ": Counter(),
        "MOOD_JUS": Counter(),
    }
    sample_discrepancies: list[dict] = []

    for s, a, text in verses:
        view = comparison_view(text)
        bare_view = strip_harakat(view)
        analyses = analyze_fn(bare_view)
        q_idx = 1
        verse_qac = []
        while (s, a, q_idx) in qac_words:
            verse_qac.append(qac_words[(s, a, q_idx)])
            q_idx += 1
        if len(analyses) == len(verse_qac):
            exact_aligned_verses += 1
            pairs = [(i + 1, i + 1, tok, segs) for i, (tok, segs) in enumerate(zip(analyses, verse_qac))]
            unaligned_q = 0
        else:
            orthography_diff_verses += 1
            pairs, unaligned_q = align_tanzil_qac_verse(analyses, verse_qac)
            if pairs:
                derived_aligned_verses += 1
                derived_aligned_words += len(pairs)
            explicitly_unaligned_qac_words += unaligned_q

        for _, q_w_i, tok, segs in pairs:
            eval_stats["aligned_words"] += 1
            stem_seg = next((sg for sg in segs if "STEM" in sg["features"]), segs[0])
            feats = stem_seg["features"]
            q_case = next((c for c in ("NOM", "ACC", "GEN") if c in feats), None)
            if "MOOD" in feats and isinstance(feats["MOOD"], str):
                q_mood = str(feats["MOOD"])
            elif stem_seg["tag"] == "V" and "IMPF" in feats:
                q_mood = "IND"
            else:
                q_mood = None

            d5 = tok["forms"]["D5"]
            d5_clusters = _clusters(d5)
            final_marks = set(d5_clusters[-1][1]) if d5_clusters else set()
            has_final_mark = bool(final_marks)
            has_suffix_pron = any(sg["tag"] == "PRON" and "SUFFIX" in sg["features"] for sg in segs)

            if q_case:
                cat = per_category[q_case]
                cat["total"] += 1
                eval_stats["case_words_total"] += 1
                if has_suffix_pron:
                    cat["orthography_or_suffix"] += 1
                    eval_stats["orthography_or_suffix"] += 1
                    continue
                if tok["bare"] in _MABNI_INVARIANT_BARE:
                    cat["mabni_invariant"] += 1
                    eval_stats["mabni_invariant"] += 1
                    continue
                if not has_final_mark:
                    cat["abstained"] += 1
                    eval_stats["abstained"] += 1
                elif final_marks & case_to_marks[q_case]:
                    cat["correct"] += 1
                    eval_stats["case_correct"] += 1
                else:
                    cat["mismatch"] += 1
                    eval_stats["analyzer_error"] += 1
                    if len(sample_discrepancies) < 25:
                        sample_discrepancies.append({
                            "ref": f"{s}:{a}:{q_w_i}",
                            "bare": tok["bare"],
                            "qac_tag": stem_seg["tag"],
                            "qac_case": q_case,
                            "sirag_d5": d5,
                            "classification": "ANALYZER_ERROR",
                        })
            elif q_mood and q_mood in mood_to_marks:
                key = f"MOOD_{q_mood}"
                cat = per_category[key]
                cat["total"] += 1
                eval_stats["mood_words_total"] += 1
                if has_suffix_pron:
                    cat["orthography_or_suffix"] += 1
                    eval_stats["orthography_or_suffix"] += 1
                    continue
                if not has_final_mark:
                    cat["abstained"] += 1
                    eval_stats["abstained"] += 1
                elif final_marks & mood_to_marks[q_mood]:
                    cat["correct"] += 1
                    eval_stats["mood_correct"] += 1
                else:
                    cat["mismatch"] += 1
                    eval_stats["analyzer_error"] += 1
                    if len(sample_discrepancies) < 25:
                        sample_discrepancies.append({
                            "ref": f"{s}:{a}:{q_w_i}",
                            "bare": tok["bare"],
                            "qac_tag": stem_seg["tag"],
                            "qac_mood": q_mood,
                            "sirag_d5": d5,
                            "classification": "ANALYZER_ERROR",
                        })

    category_summary = {}
    for k, c in per_category.items():
        decided = c["correct"] + c["mismatch"]
        eligible = c["total"] - c["orthography_or_suffix"] - c["mabni_invariant"]
        category_summary[k] = {
            "total": c["total"],
            "eligible_word_final": eligible,
            "suffix_clitic_separated": c["orthography_or_suffix"],
            "mabni_invariant_separated": c["mabni_invariant"],
            "decided": decided,
            "correct": c["correct"],
            "mismatch": c["mismatch"],
            "abstained": c["abstained"],
            "placed_precision": round(c["correct"] / decided, 6) if decided else None,
            "recall_on_eligible": round(c["correct"] / eligible, 6) if eligible else None,
            "coverage_on_eligible": round(decided / eligible, 6) if eligible else None,
            "abstain_rate_on_eligible": round(c["abstained"] / eligible, 6) if eligible else None,
        }

    total_decided = sum(c["correct"] + c["mismatch"] for c in per_category.values())
    total_correct = sum(c["correct"] for c in per_category.values())
    return {
        "gate": "Q3",
        "stratum": "classical_quranic",
        "parsing_valid": total_qac_words > 70000 and total_qac_segments > 120000,
        "qac_inventory": {
            "total_words": total_qac_words,
            "total_segments": total_qac_segments,
            "multi_segment_words": multi_segment_words,
            "unique_roots": len(roots),
            "unique_lemmas": len(lemmas),
            "top_pos_tags": dict(pos_counts.most_common(15)),
            "case_counts": dict(case_counts),
            "mood_counts": dict(mood_counts),
        },
        "verse_alignment": {
            "exact_aligned_verses": exact_aligned_verses,
            "orthography_diff_verses": orthography_diff_verses,
            "derived_aligned_verses": derived_aligned_verses,
            "derived_aligned_words": derived_aligned_words,
            "explicitly_unaligned_qac_words": explicitly_unaligned_qac_words,
            "total_aligned_words": eval_stats["aligned_words"],
            "raw_quran_text_mutated": False,
        },
        "case_mood_evaluation": {
            "overall_decided": total_decided,
            "overall_correct": total_correct,
            "overall_placed_precision": round(total_correct / total_decided, 6) if total_decided else None,
            "abstained_total": eval_stats["abstained"],
            "suffix_clitic_separated": eval_stats["orthography_or_suffix"],
            "mabni_invariant_separated": eval_stats["mabni_invariant"],
            "by_category": category_summary,
        },
        "sample_discrepancies": sample_discrepancies,
        "note": (
            "QAC 0.4 morphology covers 100% of Quranic words/segments; derived alignment layer maps orthography-diff verses "
            "in memory without altering raw Tanzil text, explicitly excluding unmatched tokens. Syntactic treebank (~40%) is separate."
        ),
    }


# ----------------------------------------------------------------------------- SIRAG wiring
def sirag_detect(repo: Path) -> Callable[[str, list], dict]:
    sys.path.insert(0, str(repo / "scripts"))
    import arabic_proofread  # noqa: E402  (needs lxml, as in the repo)
    return lambda text, cats: arabic_proofread.detect(text, cats)


def sirag_diacritize(repo: Path, mode: str) -> Callable[[str], str]:
    sys.path.insert(0, str(repo / "scripts"))
    from diacritization.operations import run_dia_operation  # noqa: E402
    return lambda text: run_dia_operation(text, {"operation": "ADD", "mode": mode, "protect_quotes": False})["output_text"]


def sirag_analyze(repo: Path) -> Callable[[str], list[dict]]:
    sys.path.insert(0, str(repo / "scripts"))
    from diacritization.morph_syntax_analyzer import analyze_tokens  # noqa: E402
    return lambda text: analyze_tokens(text, protected_ranges=[])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("register")
    r.add_argument("--kind", required=True)
    r.add_argument("--file", required=True, type=Path)
    r.add_argument("--source-url", required=True)
    r.add_argument("--distribution-url", default=None)
    r.add_argument("--commit-or-release", default=None)
    r.add_argument("--integrity-level", default="LOCAL_HASH_ONLY")
    f = sub.add_parser("fetch"); f.add_argument("--kind", required=True); f.add_argument("--allow-network", action="store_true")
    for name in ("q1", "q2", "q3"):
        g = sub.add_parser(name); g.add_argument("--repo", required=True, type=Path); g.add_argument("--out", type=Path); g.add_argument("--limit", type=int)
        if name == "q2":
            g.add_argument("--mode", default="D5")
    a = ap.parse_args(argv)
    if a.cmd == "register":
        print(json.dumps(
            register(
                a.kind,
                a.file,
                a.source_url,
                distribution_url=a.distribution_url,
                commit_or_release=a.commit_or_release,
                integrity_level=a.integrity_level,
            ),
            ensure_ascii=False,
            indent=2,
        ))
        return 0
    if a.cmd == "fetch":
        print(json.dumps(fetch(a.kind, a.allow_network), ensure_ascii=False, indent=2)); return 0
    verses = load_tanzil()
    if a.limit:
        verses = verses[: a.limit]
    manifest = _load_manifest()
    entry = manifest["tanzil_simple"]
    if a.cmd == "q1":
        res = q1_false_positive_gate(verses, sirag_detect(a.repo))
        res["source"] = {"kind": "tanzil_simple", "sha256": entry["sha256"], "license": entry["license"]}
    elif a.cmd == "q2":
        res = q2_diacritization_gate(verses, sirag_diacritize(a.repo, a.mode))
        res["source"] = {"kind": "tanzil_simple", "sha256": entry["sha256"], "license": entry["license"]}
    else:
        qac_entry = manifest.get("qac_morphology")
        if not qac_entry:
            raise FileNotFoundError("qac_morphology not registered")
        qac_words = load_qac_morphology()
        res = q3_morphology_gate(verses, qac_words, sirag_analyze(a.repo))
        res["source"] = {
            "tanzil_simple": {"sha256": entry["sha256"], "license": entry["license"]},
            "qac_morphology": {
                "sha256": qac_entry["sha256"],
                "source_url": qac_entry["source_url"],
                "distribution_url": qac_entry.get("distribution_url"),
                "commit_or_release": qac_entry.get("commit_or_release"),
                "integrity_level": qac_entry.get("integrity_level"),
                "license": qac_entry["license"],
            },
        }
    text = json.dumps(res, ensure_ascii=False, indent=2)
    if a.out:
        a.out.write_text(text, encoding="utf-8")
    print(text if not a.out else f"written {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

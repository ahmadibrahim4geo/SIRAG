"""Measure Phase 15 rule-based Arabic POS and diacritics against a frozen PADT split."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .diacritization.morph_syntax_analyzer import AR_WORD_RE, analyze_tokens
from .diacritization.unicode_contract import ORDINARY_DIACRITICS, split_grapheme_clusters, strip_word_marks


UD_COMPATIBLE = {
    "VERB": {"VERB", "AUX"},
    "VERB_CANDIDATE": {"VERB", "AUX"},
    "PART": {"PART", "ADP", "CCONJ", "SCONJ"},
    "PRON": {"PRON"},
    "PROPN": {"PROPN"},
    "NOUN": {"NOUN"},
    "ADJ": {"ADJ"},
    "NOMINAL": {"NOUN", "ADJ"},
    "NOMINAL_CANDIDATE": {"NOUN", "ADJ"},
}


def misc_fields(text):
    return dict(field.split("=", 1) for field in text.split("|") if "=" in field)


def surface_sentence(rows):
    fused_words = set()
    for row in rows:
        if "-" in row[0]:
            start, end = map(int, row[0].split("-"))
            fused_words.update(range(start, end + 1))
    segments, positions = [], {}
    offset = 0
    for row in rows:
        word_id, form = row[:2]
        if "." in word_id or (word_id.isdecimal() and int(word_id) in fused_words):
            continue
        bare = strip_word_marks(form)
        start = offset
        offset += len(bare)
        if word_id.isdecimal() and AR_WORD_RE.fullmatch(bare):
            positions[int(word_id)] = (start, offset)
        separator = "" if misc_fields(row[9]).get("SpaceAfter") == "No" else " "
        segments.append(bare + separator)
        offset += len(separator)
    return "".join(segments), positions, fused_words


def marksets(word):
    return [frozenset(cluster) & ORDINARY_DIACRITICS for cluster in split_grapheme_clusters(word)]


def add_diacritics(counts, gold, prediction):
    gold_clusters, hyp_clusters = marksets(gold), marksets(prediction)
    for index, (reference, placed) in enumerate(zip(gold_clusters, hyp_clusters)):
        bucket = "final" if index == len(gold_clusters) - 1 else "internal"
        counts[bucket + "_positions"] += 1
        counts[bucket + "_reference_marked"] += bool(reference)
        counts[bucket + "_predicted_marked"] += bool(placed)
        counts[bucket + "_covered"] += bool(reference and placed)
        counts[bucket + "_correct"] += bool(placed and placed == reference)
        counts[bucket + "_errors"] += placed != reference
    return gold_clusters[-1], hyp_clusters[-1]


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def evaluate(lines):
    totals, pos_tags, mapping = Counter(), Counter(), Counter()
    totals["base_character_errors"] = 0
    diacritics, relations = Counter(), defaultdict(Counter)
    for block in lines.strip().split("\n\n"):
        rows = [line.split("\t") for line in block.splitlines() if line and not line.startswith("#")]
        if not rows:
            continue
        if any(len(row) != 10 for row in rows):
            raise ValueError("Invalid CoNLL-U record")
        totals["sentences"] += 1
        text, positions, fused = surface_sentence(rows)
        totals["fused_surface_ranges"] += sum("-" in row[0] for row in rows)
        totals["fused_syntactic_words"] += len(fused)
        predicted = {(row["start"], row["end"]): row for row in analyze_tokens(text)}
        ends = {}
        words = {int(row[0]): row for row in rows if row[0].isdecimal()}
        totals["syntactic_words"] += len(words)
        for word_id, record in words.items():
            if word_id in fused or word_id not in positions:
                continue
            totals["eligible_arabic_surface_words"] += 1
            analysis = predicted.get(positions[word_id])
            if analysis is None or analysis["bare"] != strip_word_marks(record[1]):
                totals["unmatched_eligible_words"] += 1
                continue
            totals["aligned_words"] += 1
            gold_tag = record[3]
            tag = analysis["contextual_pos"]["tag"]
            pos_tags[tag] += 1
            mapping[gold_tag, tag] += 1
            if tag in UD_COMPATIBLE:
                totals["pos_decisions"] += 1
                totals["pos_compatible"] += gold_tag in UD_COMPATIBLE[tag]
                if not tag.endswith("_CANDIDATE"):
                    totals["pos_non_candidate_decisions"] += 1
                    totals["pos_non_candidate_compatible"] += gold_tag in UD_COMPATIBLE[tag]
            gold = misc_fields(record[9]).get("Vform")
            proposed = analysis["forms"]["D5_FULL"]
            if strip_word_marks(proposed) != analysis["bare"]:
                totals["base_character_errors"] += 1
                continue
            if (not gold or gold[0] in ORDINARY_DIACRITICS or strip_word_marks(gold) != analysis["bare"] or
                    len(marksets(gold)) != len(marksets(proposed))):
                totals["vform_unaligned_or_missing"] += 1
                continue
            ends[word_id] = add_diacritics(diacritics, gold, proposed)
        for word_id, row in words.items():
            head = int(row[6]) if row[6].isdecimal() else None
            rel = row[7].split(":", 1)[0]
            if rel not in {"amod", "conj", "nmod"} or head not in words:
                continue
            if rel == "nmod" and ("Definite=Cons" not in words[head][5] or "Case=Gen" not in row[5]):
                continue
            counts = relations[rel]
            counts["total_reference_pairs"] += 1
            if word_id not in ends or head not in ends:
                continue
            ref_a, hyp_a = ends[word_id]
            ref_b, hyp_b = ends[head]
            if not (ref_a and ref_b):
                continue
            counts["aligned_pairs_with_both_ends_marked_in_gold"] += 1
            if hyp_a and hyp_b:
                counts["both_ends_covered"] += 1
                counts["both_ends_correct"] += ref_a == hyp_a and ref_b == hyp_b
    rates = {
        "pos_coverage_over_eligible": ratio(totals["pos_decisions"], totals["eligible_arabic_surface_words"]),
        "pos_compatibility_on_decisions": ratio(totals["pos_compatible"], totals["pos_decisions"]),
        "pos_compatibility_without_candidates": ratio(
            totals["pos_non_candidate_compatible"], totals["pos_non_candidate_decisions"]
        ),
    }
    for bucket in ("internal", "final"):
        rates[f"{bucket}_precision"] = ratio(diacritics[f"{bucket}_correct"], diacritics[f"{bucket}_predicted_marked"])
        rates[f"{bucket}_coverage"] = ratio(diacritics[f"{bucket}_covered"], diacritics[f"{bucket}_reference_marked"])
        rates[f"{bucket}_der"] = ratio(diacritics[f"{bucket}_errors"], diacritics[f"{bucket}_positions"])
    return {
        "counts": dict(totals),
        "pos_predicted": dict(pos_tags),
        "pos_confusion": [
            {"ud": ud, "sirag": sirag, "count": count}
            for (ud, sirag), count in sorted(mapping.items())
        ],
        "diacritics": dict(diacritics),
        "rates": rates,
        "dependency_endings": {relation: dict(counts) for relation, counts in relations.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--conllu", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    with args.conllu.open("rb") as handle:
        data = handle.read(16 * 1024 * 1024 + 1)
    digest = hashlib.sha256(data).hexdigest()
    if len(data) > 16 * 1024 * 1024 or digest != args.sha256:
        raise ValueError("Pinned PADT file differs from the registered bytes")
    text = data.decode("utf-8-sig").replace("\r\n", "\n")
    result = evaluate(text)
    counts = result["counts"]
    if (counts.get("sentences"), counts.get("syntactic_words")) != (680, 28264):
        raise ValueError("Expected the registered PADT test split with 680 sentences and 28,264 syntactic words")
    report = {
        "schema_version": 1,
        "status_v14": "PARTIAL",
        "benchmark": "B3 / UD Arabic-PADT test",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "diacritization_mode": "D5_FULL (rules only)",
        "source": {
            "url": "https://universaldependencies.org/treebanks/ar_padt/index.html",
            "license": "CC BY-NC-SA 3.0; local evaluation, no source data distributed",
            "sha256": digest,
        },
        "scope": (
            "Rule-based POS family compatibility and ordinary harakat on single aligned Arabic surface words. "
            "Dependency pairs reuse the independent UD relation labels and score the two endings, "
            "without predicting the dependency itself."
        ),
        "acceptance_use": "PADT_DIAGNOSTIC_NOT_ACADEMIC_MSA_OR_CLASSICAL_ACCEPTANCE",
        **result,
    }
    with args.out.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"counts":report["counts"],"rates":report["rates"]}))


if __name__ == "__main__":
    main()

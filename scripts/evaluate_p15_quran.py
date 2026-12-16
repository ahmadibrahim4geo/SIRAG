"""Measure quotation verification and freeze the Tanzil side of the P15 split."""
import argparse
import hashlib
import json
import platform
import sys
from collections import defaultdict
from pathlib import Path

from .diacritization.quran_verifier import QuranVerifier, Quotation, find_quotations
from .diacritization.selective_engine import apply_mode_diacritization
from .diacritization.unicode_contract import strip_word_marks
from .quran_reference.quran_reference import read_registered_tanzil, strip_harakat


def split_references(verses):
    # Avoid placing identical bare verses in different partitions. This says
    # nothing about related passages or any model's prior training corpus.
    groups = defaultdict(list)
    for sura, aya, text in verses:
        skeleton = " ".join(strip_harakat(text).split())
        key = hashlib.sha256(("P15-TANZIL-V1\0" + skeleton).encode()).hexdigest()
        groups[key].append((sura, aya))
    held_out = set()
    target = round(len(verses) * 0.2)
    for key in sorted(groups):
        group = groups[key]
        if len(held_out) + len(group) <= target:
            held_out.update(group)
        if len(held_out) == target:
            break
    all_refs = {(sura, aya) for sura, aya, _ in verses}
    return sorted(all_refs - held_out), sorted(held_out)


def evaluate(verses, source):
    dev, held_out = split_references(verses)
    reference = QuranVerifier(verses, source)
    reference_text = reference.verses
    exact_failures = []
    protection_failures = []
    for address, original in reference_text.items():
        quote = Quotation(0, len(original), original, address)
        observed = reference.verify(quote)
        if observed["finding"] != "MATCH" or not observed["verbatim_match"]:
            exact_failures.append(address)
        wrapped = f"رصد الباحث ﴿{original}﴾ ضمن نص EPSG:4326."
        applied = apply_mode_diacritization(wrapped, {"mode": "D4"})["output_text"]
        if f"﴿{original}﴾" not in applied or "EPSG:4326" not in applied or strip_harakat(wrapped) != strip_harakat(applied):
            protection_failures.append(address)

    mutation_counts = {name: {"tested": 0, "detected": 0, "failures": []}
                       for name in ("letters", "diacritics", "reference")}
    for address in held_out:
        original = reference_text[address]
        if "\u064e" in original:
            altered = original.replace("\u064e", "\u064f", 1)
            result = reference.verify(Quotation(0, len(altered), altered, address))
            record_mutation(mutation_counts["diacritics"], address, "DIACRITICS_DIFFER" in result.get("differences", []))
        # Pseudo-letter stands for a transcription corruption in a manuscript fixture.
        # The registered Quran text remains byte-identical and no altered text is exported.
        altered = "ڤ" + original[1:]
        result = reference.verify(Quotation(0, len(altered), altered, address))
        record_mutation(mutation_counts["letters"], address, result["finding"] == "LETTER_OR_SCOPE_DIFFERENCE")
        if len(reference.bare_index[strip_harakat(original)]) == 1:
            result = reference.verify(Quotation(0, len(original), original, (115, 1)))
            record_mutation(mutation_counts["reference"], address, "REFERENCE_MISMATCH" in result.get("differences", []))

    return {
        "source": source, "native_reference_read": True, "evidence_tier": "E-T1",
        "environment": {"python": platform.python_version(), "system": platform.system()},
        "exact_match": {"tested": len(verses), "false_positives": exact_failures},
        "protection": {"tested": len(verses), "failures": protection_failures},
        "in_memory_mutations": mutation_counts,
        "status_v14": "FAIL" if exact_failures or protection_failures or any(row["failures"] for row in mutation_counts.values()) else "PASS",
    }, {
        "schema_version": 1, "status_v14": "PARTIAL", "source": source,
        "split_algorithm": "Sort salted SHA-256 of bare verse groups; hold out complete groups until 20% of references",
        "strata": {
            "TANZIL_DEV": {"count": len(dev), "references": dev},
            "TANZIL_HELD_OUT_CLASSICAL": {"count": len(held_out), "references": held_out},
            "QAC_ALIGNMENT": {"status_v14": "NOT_RUN", "verified_count": 0},
            "HELD_OUT_MSA_ACADEMIC": {"status_v14": "NOT_RUN", "verified_count": 0, "target_count": 1000},
            "UD_ARABIC_PADT": {"status_v14": "NOT_RUN", "verified_count": 0},
        },
        "model_training_contamination_check": "NOT_RUN",
    }


def record_mutation(row, address, detected):
    row["tested"] += 1
    row["detected"] += detected
    if not detected:
        row["failures"].append(address)


def evaluate_named_references(verses, source, metadata):
    from defusedxml.ElementTree import fromstring

    if len(metadata) > 128_000:
        raise ValueError("Tanzil metadata exceeds the expected size")
    root = fromstring(metadata, forbid_dtd=True)
    names = {int(item.attrib["index"]): item.attrib["name"] for item in root.findall("./suras/sura")}
    if sorted(names) != list(range(1, 115)):
        raise ValueError("Expected 114 chapter names from Tanzil metadata")
    verifier = QuranVerifier(verses, source)
    counts = {kind: {"tested": 0, "detected": 0, "failures": []} for kind in (
        "full_named_verse", "unknown_name", "named_range", "range_scope_mismatch", "excerpt_full_verse_collision",
    )}

    def check(kind, address, text, finding):
        quotes = find_quotations(text)
        if len(quotes) != 1:
            record_mutation(counts[kind], address, False)
            return
        result = verifier.verify(quotes[0])
        unresolved = finding != "MATCH"
        expected_reference = address if kind != "unknown_name" else None
        record_mutation(counts[kind], address, result["finding"] == finding and (
            quotes[0].reference == expected_reference and ("reference_text" not in result if unresolved else result["verbatim_match"])
        ))

    for address, text in verifier.verses.items():
        surah, aya = address
        check("full_named_verse", address, f"﴿{text}﴾ [{names[surah]}، {aya}]", "MATCH")
        words = strip_word_marks(" ".join(text.split())).split()
        # Search short whole-verse matches inside longer cited verses without retaining text.
        collision = next((" ".join(words[start:start + width])
                          for width in range(1, min(len(words), 6))
                          for start in range(len(words) - width + 1)
                          if " ".join(words[start:start + width]) in verifier.bare_index), None)
        if collision is not None:
            check("excerpt_full_verse_collision", address, f"﴿{collision}﴾ [{names[surah]}، {aya}]", "EXCERPT_REQUIRES_REVIEW")
    for surah, name in names.items():
        address = (surah, 1)
        first, second = (verifier.verses[(surah, aya)] for aya in (1, 2))
        check("unknown_name", address, f"﴿{first}﴾ [اسم تجريبي، ١]", "UNRECOGNIZED_SURAH_NAME")
        check("named_range", address, f"﴿{first} {second}﴾ [سورة {name}، الآيات ١–٢]", "MATCH")
        check("range_scope_mismatch", address, f"﴿{first}﴾ [{name}، ١–٢]", "RANGE_TEXT_REQUIRES_REVIEW")
    return {
        "schema_version": 1, "status_v14": "FAIL" if any(row["failures"] for row in counts.values()) else "PASS",
        "source": source, "metadata_sha256": hashlib.sha256(metadata).hexdigest(), "counts": counts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--surah-metadata", type=Path)
    args = parser.parse_args()
    verses, source = read_registered_tanzil()
    receipt, split = evaluate(verses, source)
    for name, value in (("receipt_quran_verification.json", receipt), ("eval_splits_manifest.json", split)):
        (args.out / name).write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{receipt['status_v14']} reference cases={len(verses)} held_out={split['strata']['TANZIL_HELD_OUT_CLASSICAL']['count']}")
    named_status = "PASS"
    if args.surah_metadata is not None:
        with args.surah_metadata.open("rb") as handle:
            named = evaluate_named_references(verses, source, handle.read(128_001))
        (args.out / "receipt_quran_named_ranges.json").write_text(json.dumps(named, ensure_ascii=False) + "\n", encoding="utf-8")
        named_status = named["status_v14"]
        print(f"{named_status} named-reference and excerpt cases")
    return int(receipt["status_v14"] != "PASS" or named_status != "PASS")


if __name__ == "__main__":
    sys.exit(main())

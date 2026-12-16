"""Build permission-scoped abstract morphology counts from frozen QAC development data."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from ..quran_reference.quran_reference import _BW_TO_BARE, load_qac_morphology, read_registered_tanzil
from .unicode_contract import strip_word_marks


ROOT = Path(__file__).resolve().parents[2]
VOWELS = {"a":"FATHA", "i":"KASRA", "u":"DAMMA", "o":"SUKUN", "~":"SHADDA",
          "F":"FATHATAN", "N":"DAMMATAN", "K":"KASRATAN"}
POS = {"N", "PN", "ADJ", "V", "PRON", "DEM", "REL", "NUM", "P", "CONJ", "DET", "NEG"}


def external(path):
    resolved = path.resolve()
    if resolved.is_relative_to(ROOT):
        raise ValueError("QAC raw and derived material must use the external local cache")
    return resolved


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def abstract_template(form, root):
    radicals = [_BW_TO_BARE[char] for char in root if char in _BW_TO_BARE]
    if not 3 <= len(radicals) <= 4:
        return None
    shape, index = [], 0
    for char in form:
        if char in VOWELS:
            shape.append(VOWELS[char])
        elif char in _BW_TO_BARE:
            letter = _BW_TO_BARE[char]
            if index < len(radicals) and letter == radicals[index]:
                index += 1
                shape.append(f"R{index}")
            else:
                shape.append("LONG_OR_AFFIX" if letter in "اويى" else "OTHER_AFFIX")
    return ".".join(shape) if index == len(radicals) else None


def build(qac, rights, frozen, minimum):
    source_hash = file_hash(qac)
    if (rights.get("dataset") != "QAC_0.4" or rights.get("source_sha256") != source_hash or
            rights.get("allow_local_abstract_counts") is not True or not rights.get("authorization_id") or
            not str(rights.get("terms_url", "")).startswith("https://")):
        raise ValueError("A local, derivative-specific approval tied to the QAC file is required")
    verses, source = read_registered_tanzil()
    if frozen["source"]["sha256"] != source["sha256"]:
        raise ValueError("Tanzil fingerprint differs from the split")
    development = set(map(tuple, frozen["strata"]["TANZIL_DEV"]["references"]))
    held_out = set(map(tuple, frozen["strata"]["TANZIL_HELD_OUT_CLASSICAL"]["references"]))
    signatures = {(sura, aya): " ".join(strip_word_marks(text).split()) for sura, aya, text in verses}
    if not development or not held_out or development & held_out or not (development | held_out) <= signatures.keys():
        raise ValueError("Development and held-out references must be distinct and known")
    held_out_forms = {signatures[ref] for ref in held_out}
    if any(signatures[ref] in held_out_forms for ref in development):
        raise ValueError("Bare verse overlap with the held-out split")
    counts = Counter()
    considered = 0
    for (sura, aya, _), segments in load_qac_morphology(qac).items():
        if (sura, aya) not in development:
            continue
        for segment in segments:
            features = segment["features"]
            root = features.get("ROOT")
            if "STEM" not in features or not isinstance(root, str):
                continue
            considered += 1
            if shape := abstract_template(segment["form_bw"], root):
                tag = segment["tag"] if segment["tag"] in POS else "OTHER"
                counts[tag, shape] += 1
    if file_hash(qac) != source_hash:
        raise ValueError("QAC changed during extraction")
    return {"schema_version":1, "evidence_scope":"DEVELOPMENT_ABSTRACT_COUNTS_ONLY", "development_verses":len(development),
            "considered_stems":considered,"source_sha256":source_hash,"tanzil_sha256":source["sha256"],
            "rights_authorization_id":rights["authorization_id"], "patterns":[
                {"pos":tag,"shape":shape,"count":count} for (tag, shape), count in sorted(counts.items()) if count >= minimum]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("qac", "rights", "split", "out"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    parser.add_argument("--minimum-support", type=int, default=5)
    args = parser.parse_args()
    if not 5 <= args.minimum_support <= 100:
        parser.error("Minimum support must be 5–100 stems")
    outcome = build(external(args.qac), json.loads(external(args.rights).read_text(encoding="utf8")),
                    json.loads(args.split.read_text(encoding="utf8")), args.minimum_support)
    with external(args.out).open("x", encoding="utf8", newline="\n") as stream:
        json.dump(outcome, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()

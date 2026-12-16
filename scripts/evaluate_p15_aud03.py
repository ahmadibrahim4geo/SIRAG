"""Score local P15 Arabic diacritization runs without writing benchmark text or predictions."""

import argparse
import hashlib
import json
import os
import platform
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .diacritization.morph_syntax_analyzer import AR_WORD_RE
from .diacritization.neural_backend import OnnxDiacritizer
from .diacritization.selective_engine import apply_mode_diacritization
from .diacritization.unicode_contract import AR_BASE_RE, ORDINARY_DIACRITICS, split_grapheme_clusters, strip_word_marks
from .quran_reference.quran_reference import read_registered_tanzil


BASELINE = {"mode": "D4", "backend": "morph_rule_enhanced"}
HYBRID = {"mode": "D4", "backend": "hybrid_neural_guarded"}
SHA256 = re.compile(r"[a-f0-9]{64}")
ACADEMIC_DISCIPLINES = frozenset({
    "geography", "hydrology", "remote-sensing", "science", "medicine", "engineering", "humanities",
})
OVERLAP_GROUPS = ("work_id", "author_id", "source_family_id", "edition_id")
TRAINING_STAGES = frozenset({"pretraining", "supervised", "pseudo_labeling"})


def _words(text):
    return AR_WORD_RE.findall(text)


def _marks(word):
    return tuple(frozenset(cluster) & ORDINARY_DIACRITICS for cluster in split_grapheme_clusters(word))


def score_case(bare, hypothesis, references):
    """Fixed primary-reference coverage plus whole-word multi-reference DER and precision."""
    if strip_word_marks(hypothesis) != bare:
        raise ValueError("Inference changed source characters")
    words = _words(hypothesis)
    if len(words) != len(references):
        raise ValueError("Incompatible reference word count")
    score = Counter()
    for predicted_word, options in zip(words, references):
        predicted = _marks(predicted_word)
        base = strip_word_marks(predicted_word)
        alternatives = [_marks(ref) for ref in options if strip_word_marks(ref) == base]
        if not alternatives or any(len(ref) != len(predicted) for ref in alternatives):
            raise ValueError("Incompatible reference letters")
        errors = [tuple(p != r for p, r in zip(predicted, ref)) for ref in alternatives]
        best_index = min(range(len(errors)), key=lambda index: sum(errors[index]))
        for index, (primary, accepted, placed) in enumerate(zip(alternatives[0], alternatives[best_index], predicted)):
            bucket = "final" if index == len(predicted) - 1 else "internal"
            score[f"{bucket}_reference_marked"] += bool(primary)
            score[f"{bucket}_predicted_marked"] += bool(placed)
            score[f"{bucket}_covered"] += bool(primary and placed)
            score[f"{bucket}_correct"] += bool(placed and placed == accepted)
        score["letters"] += len(predicted)
        score["letter_errors"] += sum(errors[best_index])
        score["letters_no_case"] += len(predicted) - 1
        score["letter_errors_no_case"] += min(sum(error[:-1]) for error in errors)
        score["words"] += 1
        score["word_errors"] += any(errors[best_index])
    return score


def _plain_references(text):
    return [(word,) for word in _words(text)]


def _wiki_case(line):
    source_tokens, references = [], []
    for token in line.split():
        if "/" not in token or not _words(token):
            source_tokens.append(strip_word_marks(token))
            references.extend(_plain_references(token))
            continue
        primary, *alternatives = token.split("/")
        primary_words = _words(primary)
        valid = [primary_words]
        for alternative in alternatives:
            words = _words(alternative)
            if list(map(strip_word_marks, words)) == list(map(strip_word_marks, primary_words)):
                valid.append(words)
        if not primary_words or len(valid) != len(alternatives) + 1:
            # An unrelated slash token is kept as source punctuation rather than
            # dropping a second spelling or comparing against different letters.
            source_tokens.append(strip_word_marks(token))
            references.extend(_plain_references(token))
            continue
        source_tokens.append(strip_word_marks(primary))
        references.extend(tuple(option) for option in zip(*valid))
    return " ".join(source_tokens), references


def _summarize(totals):
    fields = dict(totals)
    for bucket in ("internal", "final"):
        for name, numerator, denominator in (("precision", "correct", "predicted_marked"),
                                              ("coverage", "covered", "reference_marked")):
            count = totals[f"{bucket}_{denominator}"]
            fields[f"{bucket}_{name}"] = totals[f"{bucket}_{numerator}"] / count if count else None
    for name, numerator, denominator in (("der", "letter_errors", "letters"),
                                          ("der_no_case", "letter_errors_no_case", "letters_no_case"),
                                          ("wer", "word_errors", "words")):
        fields[name] = totals[numerator] / totals[denominator] if totals[denominator] else None
    return fields


def evaluate(cases, backend):
    modes = {"rule_only": Counter(), "neural_only": Counter(), "guarded_neural": Counter()}
    skipped, guard_receipts = Counter(), Counter()
    seen = set()
    for bare, references in cases:
        identity = " ".join(map(strip_word_marks, _words(bare)))
        if not identity or identity in seen:
            skipped["empty_or_duplicate"] += 1
            continue
        seen.add(identity)
        try:
            score_case(bare, bare, references)
        except ValueError:
            skipped["reference_alignment"] += 1
            continue

        prediction = backend.predict(bare)
        neural = "".join(char + prediction.get(index, "") for index, char in enumerate(bare))
        rules = apply_mode_diacritization(bare, BASELINE)["output_text"]
        hybrid = apply_mode_diacritization(bare, HYBRID, neural_backend=backend)
        receipt = hybrid["backend_receipt"]
        if receipt["effective_backend"] != HYBRID["backend"]:
            raise RuntimeError(f"Neural benchmark unexpectedly fell back: {receipt.get('fallback_reason')}")
        for key in ("guard_overrides", "neural_marked_clusters", "predicted_clusters"):
            guard_receipts[key] += receipt[key]
        for label, output in (("rule_only", rules), ("neural_only", neural), ("guarded_neural", hybrid["output_text"])):
            modes[label].update(score_case(bare, output, references))
            modes[label]["evaluated_cases"] += 1
    return {"scores": {label: _summarize(counts) for label, counts in modes.items()},
            "skipped_cases": dict(skipped), "guard_metrics": dict(guard_receipts)}


def run(cache, split_manifest):
    import numpy
    import onnxruntime
    import pyarrow.parquet

    config = json.loads((cache / "audit_inputs.json").read_text(encoding="utf-8-sig"))
    if config["acceptance_use"] != "DIAGNOSTIC_ONLY":
        raise ValueError("These datasets do not satisfy the P15 academic and training-independence gates")
    wiki = cache / "wikinews-2024.txt.diac"
    sadeed = cache / "sadeed-train-00000-of-00001.parquet"
    for key, path in (("wikinews2024", wiki), ("sadeeddiac25_original", sadeed)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != config[key]["sha256"]:
            raise ValueError(f"Frozen reference file changed: {key}")
    sadeed_rows = pyarrow.parquet.read_table(sadeed, columns=["filename", "input", "output"]).to_pylist()
    verses, tanzil_source = read_registered_tanzil()
    frozen = json.loads(split_manifest.read_text(encoding="utf-8"))
    if tanzil_source["sha256"] != frozen["source"]["sha256"]:
        raise ValueError("Frozen Tanzil reference changed")
    held_out = set(map(tuple, frozen["strata"]["TANZIL_HELD_OUT_CLASSICAL"]["references"]))
    strata = {
        "sadeeddiac25_original": [(strip_word_marks(row["input"]), _plain_references(row["output"]))
                                   for row in sadeed_rows if row["filename"] == "Our-Benchmark.csv"],
        "wikinews2024": [_wiki_case(line) for line in wiki.read_text(encoding="utf-8-sig").splitlines() if line.strip()],
        "tanzil_heldout_diagnostic": [(strip_word_marks(text), _plain_references(text))
                                       for sura, aya, text in verses if (sura, aya) in held_out],
    }
    backend = OnnxDiacritizer.from_environment()
    observed = {}
    for name, cases in strata.items():
        print(f"Evaluating {name}: {len(cases)} supplied cases", flush=True)
        observed[name] = evaluate(cases, backend)
        observed[name]["supplied_cases"] = len(cases)
    return {"schema_version": 1, "status_v14": "PARTIAL", "date": config["date"],
            "acceptance_use": config["acceptance_use"], "source_inputs": config,
            "environment": {"python": platform.python_version(), "onnxruntime": onnxruntime.__version__,
                            "numpy": numpy.__version__, "provider": backend.session.get_providers()},
            "model": {"format": backend.model_format, "sha256": backend.model_sha256,
                      "vocab_sha256": getattr(backend, "vocab_sha256", None),
                      "min_probability": backend.min_probability, "min_margin": backend.min_margin},
            "tanzil_source": tanzil_source, "strata": observed}


def _pinned_local(directory, item, max_bytes=32 * 1024 * 1024):
    name, expected = item["file"], item["sha256"]
    path = directory / name
    if (Path(name).name != name or not SHA256.fullmatch(expected) or path.is_symlink() or
            not path.is_file() or path.stat().st_size > max_bytes):
        raise ValueError("Expected a bounded pinned local evidence file")
    raw = path.read_bytes()
    if len(raw) > max_bytes or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pinned evidence changed: {name}")
    return raw


def _load_frozen_cases(directory, spec, *, academic=False):
    if spec.get("local_evaluation_rights") is not True or not spec.get("rights_receipt_id"):
        raise ValueError("Documented local evaluation rights required")
    raw = _pinned_local(directory, spec)
    groups = {key: set() for key in ("work_id", "author_id", "source_family_id", "edition_id", "bare_sha256")}
    cases, subject_count = [], Counter()
    for line in raw.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row.get("discipline"), str) or not row["discipline"].strip():
            raise ValueError("Every benchmark case needs a discipline")
        text = row["input"]
        variants = row["references"]
        if (not isinstance(text, str) or not text.strip() or strip_word_marks(text) != text or
                not isinstance(variants, list) or not 1 <= len(variants) <= 12 or
                any(not isinstance(ref, str) or strip_word_marks(ref) != text for ref in variants)):
            raise ValueError("Benchmark references must preserve the bare input")
        words = [_words(value) for value in variants]
        identity_words = _words(text)
        if not identity_words or any([strip_word_marks(word) for word in option] != identity_words for option in words):
            raise ValueError("Every benchmark reference must align to every Arabic word in the input")
        refs = list(zip(*words))
        counts = score_case(text, text, refs)
        if academic and not (counts["internal_reference_marked"] and counts["final_reference_marked"]):
            raise ValueError("Academic reference requires both internal and final gold marks")
        for key in groups.keys() - {"bare_sha256"}:
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"Benchmark case needs {key}")
            groups[key].add(row[key])
        identity = " ".join(identity_words)
        groups["bare_sha256"].add(hashlib.sha256(identity.encode()).hexdigest())
        subject_count[row["discipline"]] += 1
        cases.append((text, refs))
    if not cases or len(groups["bare_sha256"]) != len(cases):
        raise ValueError("Frozen split must contain nonempty unique cases")
    return cases, groups, dict(subject_count)


def _validate_academic_coverage(cases, subjects):
    missing = sorted(ACADEMIC_DISCIPLINES - subjects.keys())
    if len(cases) < 1000 or missing:
        raise ValueError(f"Academic MSA requires 1,000 unique paragraphs across the planned disciplines. Missing: {missing}")


def _validated_overlap_evidence(directory, spec, model_sha256, case_count):
    raw = _pinned_local(directory, spec["training_overlap_audit"])
    audit = json.loads(raw)
    if not isinstance(audit, dict) or (
        audit.get("schema_version") != 1 or audit.get("model_sha256") != model_sha256 or
        audit.get("heldout_sha256") != spec["sha256"] or audit.get("training_inventory_complete") is not True or
        any(type(audit.get(field)) is not int or audit[field] != expected for field, expected in
            (("checked_cases", case_count), ("overlap_cases", 0), ("unresolved_cases", 0)))
    ):
        raise ValueError("Training overlap audit must cover this model and every case in the frozen split")
    sources = audit.get("training_sources")
    if not isinstance(sources, list) or not sources or len(sources) > 1000 or any(
        not isinstance(source, dict) or not isinstance(source.get("id"), str) or not source["id"].strip() or
        not isinstance(source.get("sha256"), str) or not SHA256.fullmatch(source["sha256"])
        for source in sources
    ) or len({source["id"] for source in sources}) != len(sources):
        raise ValueError("Training overlap audit requires unique source IDs and corpus fingerprints")
    return raw


def _overlap_signatures(text):
    words = _words(strip_word_marks(text))
    # Reuse the benchmark's bare identity. Use 5-word windows to catch excerpts
    # whose punctuation or surrounding material differs.
    return (hashlib.sha256(" ".join(words).encode()).hexdigest(),
            {tuple(words[index:index + 5]) for index in range(len(words) - 4)})


def audit_training_overlap(manifest):
    """Compare supplied rights-cleared training shards against a pinned held-out split."""
    directory = manifest.parent
    with manifest.open("rb") as stream:
        raw = stream.read(128 * 1024 + 1)
    if len(raw) > 128 * 1024:
        raise ValueError("Training overlap manifest exceeds 128 KiB")
    config = json.loads(raw)
    model = config["model_sha256"]
    if config.get("schema_version") != 1 or not isinstance(model, str) or not SHA256.fullmatch(model):
        raise ValueError("Use a versioned manifest with the exact model fingerprint")
    heldout = config["heldout"]
    if config.get("scope") not in ("ACADEMIC_HELDOUT", "DIAGNOSTIC_ONLY"):
        raise ValueError("Select an academic held-out split or a diagnostic comparison")
    academic = config["scope"] == "ACADEMIC_HELDOUT"
    cases, _, disciplines = _load_frozen_cases(directory, heldout, academic=academic)
    if academic:
        _validate_academic_coverage(cases, disciplines)
    rows = [json.loads(line) for line in _pinned_local(directory, heldout).splitlines() if line.strip()]
    identities, groups, windows = {}, defaultdict(set), defaultdict(set)
    sizes = []
    for index, ((text, _), row) in enumerate(zip(cases, rows, strict=True)):
        identity, shingles = _overlap_signatures(text)
        identities[identity] = index
        sizes.append(len(shingles))
        for group in OVERLAP_GROUPS:
            groups[group, row[group]].add(index)
        for shingle in shingles:
            windows[shingle].add(index)

    sources = config["training_sources"]
    if not isinstance(sources, list) or not 1 <= len(sources) <= 1000:
        raise ValueError("Supply a bounded inventory of accessible training shards")
    matched, reports, identifiers, file_hashes = defaultdict(set), [], set(), set()
    for source in sources:
        source_id, stage = source["id"], source["stage"]
        if (not isinstance(source_id, str) or not source_id.strip() or source_id in identifiers or
                source["sha256"] in file_hashes or stage not in TRAINING_STAGES or
                source.get("local_comparison_rights") is not True or not source.get("rights_receipt_id")):
            raise ValueError("Each training shard needs a unique ID, fingerprint, stage and local-use evidence")
        identifiers.add(source_id)
        file_hashes.add(source["sha256"])
        counts = Counter()
        for line in _pinned_local(directory, source, 64 * 1024 * 1024).splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            text = row.get("text")
            if not isinstance(text, str) or not _words(text):
                raise ValueError(f"{source_id} has an empty or non-Arabic training record")
            counts["rows"] += 1
            identity, shingles = _overlap_signatures(text)
            if identity in identities:
                matched[identities[identity]].add("BARE_EXACT")
            hits = Counter(index for shingle in shingles for index in windows.get(shingle, ()))
            for index, shared in hits.items():
                if shared >= 3 and shared / sizes[index] >= .8:
                    matched[index].add("EXCERPT_CANDIDATE")
            group_values = [(group, row.get(group)) for group in OVERLAP_GROUPS]
            if any(not isinstance(value, str) or not value.strip() for _, value in group_values):
                counts["rows_with_unverified_groups"] += 1
            for group, value in group_values:
                if isinstance(value, str):
                    for index in groups.get((group, value), ()):
                        matched[index].add(group.upper())
        if not counts["rows"]:
            raise ValueError(f"{source_id} has no training records")
        reports.append({"id":source_id, "stage":stage, "sha256":source["sha256"], **counts})
    observed_stages = {row["stage"] for row in reports}
    omissions = sorted(TRAINING_STAGES - observed_stages)
    # File-level comparison cannot attest that every source used by the producer was supplied.
    return {"schema_version":1, "status_v14":"PARTIAL", "scope":config["scope"],
            "model_sha256":model, "heldout_sha256":heldout["sha256"], "training_inventory_complete":False,
            "checked_cases":len(cases), "overlap_cases":len(matched), "unresolved_cases":len(cases),
            "missing_stages":omissions, "short_cases_without_excerpt_comparison":sum(size < 3 for size in sizes),
            "training_sources":reports, "matches":[{"case_index":index, "signals":sorted(signals)}
                                                   for index, signals in sorted(matched.items())],
            "method":"Exact bare Arabic tokens; >=80% of held-out 5-word windows with >=3 hits; exact canonical work/author/family/edition IDs.",
            "remaining":"Provide a model-bound completeness audit and adjudicate overlap candidates before gate acceptance."}


def _model_measurement(backend):
    import onnxruntime

    return {"model_sha256":backend.model_sha256, "model_format":backend.model_format,
            "vocab_sha256":getattr(backend, "vocab_sha256", None), "onnxruntime":onnxruntime.__version__,
            "python":platform.python_version(), "providers":backend.session.get_providers(),
            "min_probability":backend.min_probability, "min_margin":backend.min_margin}


def _diagnostic_words(text):
    """Align actual base letters even when a PDF emits orphan combining marks."""
    for token in _words(text):
        letters = tuple(cluster for cluster in split_grapheme_clusters(token) if AR_BASE_RE.match(cluster[0]))
        if letters:
            yield letters


def diagnose_published_text(manifest, backend):
    """Measure mark placement on authorized Arabic prose with no full reference."""
    config = json.loads(manifest.read_text(encoding="utf8"))
    if config.get("schema_version") != 1 or config.get("scope") != "PUBLISHED_TEXT_DIAGNOSTIC_ONLY":
        raise ValueError("The published-text manifest must explicitly select diagnostic use")
    dataset = config["dataset"]
    if dataset.get("local_evaluation_rights") is not True or not dataset.get("rights_receipt_id"):
        raise ValueError("Documented rights for local evaluation are required")
    rights = json.loads(_pinned_local(manifest.parent, config["rights_receipt"]))
    if rights["id"] != dataset["rights_receipt_id"]:
        raise ValueError("The rights receipt does not cover this dataset")
    authorized_works = {item["work_id"] for item in rights["editions"] if item.get("allow_local_diagnostic") is True}
    payload = _pinned_local(manifest.parent, dataset)
    totals, case_kinds, works, fallback_reasons = Counter(), Counter(), Counter(), Counter()
    seen = set()
    for line in payload.splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        original = entry["text"]
        kind = entry["unit_kind"]
        if (not isinstance(original, str) or len(original) > 6000 or
                kind not in {"PUBLISHER_MARKUP_PARAGRAPH", "PDF_GEOMETRY_CANDIDATE"} or
                not entry.get("locator") or entry.get("work_id") not in authorized_works):
            raise ValueError("Every case needs an edition-bound text locator and supported unit kind")
        bare = strip_word_marks(original)
        bare_tokens = _words(bare)
        key = tuple(bare_tokens)
        if not key or key in seen:
            totals["empty_or_duplicate"] += 1
            continue
        seen.add(key)
        totals["attempted_cases"] += 1
        result = apply_mode_diacritization(bare, HYBRID, neural_backend=backend)
        receipt = result["backend_receipt"]
        if receipt["effective_backend"] != HYBRID["backend"]:
            fallback_reasons[receipt.get("fallback_reason", "UNCLASSIFIED_FALLBACK")] += 1
            continue
        output = result["output_text"]
        if strip_word_marks(output) != bare:
            raise ValueError("Inference changed characters in the bare source")
        source_tokens, predicted_tokens = _diagnostic_words(original), _diagnostic_words(output)
        for source, predicted in zip(source_tokens, predicted_tokens, strict=True):
            for index, (base, inferred) in enumerate(zip(source, predicted, strict=True)):
                known, guess = set(base) & ORDINARY_DIACRITICS, set(inferred) & ORDINARY_DIACRITICS
                bucket = "final" if index == len(source) - 1 else "internal"
                totals[f"{bucket}_positions"] += 1
                totals[f"{bucket}_predicted_marked"] += bool(guess)
                totals[f"{bucket}_authored_marked"] += bool(known)
                totals[f"{bucket}_authored_exact_agreement"] += bool(known) and known == guess
        totals["processed_cases"] += 1
        works[entry["work_id"]] += 1
        case_kinds[kind] += 1
    proportions = {}
    for bucket in ("internal", "final"):
        positions = totals[f"{bucket}_positions"]
        proportions[f"{bucket}_prediction_rate"] = totals[f"{bucket}_predicted_marked"] / positions if positions else None
    if not totals["processed_cases"]:
        raise ValueError("No published-text cases were processed")
    return {"schema_version":1, "status_v14":"PARTIAL","scope":config["scope"],
            "dataset_sha256":dataset["sha256"],"rights_receipt_sha256":config["rights_receipt"]["sha256"],
            "model":_model_measurement(backend),"bare_characters_changed":0,
            "counts":dict(totals),"units_by_kind":dict(case_kinds),"works":dict(works),
            "excluded_backend_fallbacks":dict(fallback_reasons),
            "prediction_rates":proportions,"accuracy":"NOT_RUN_NO_FULL_GOLD",
            "training_overlap":"NOT_RUN_NO_COMPLETE_BOUND_INVENTORY"}


def run_frozen(manifest, *, calibrate=False):
    directory = manifest.parent
    config = json.loads(manifest.read_text(encoding="utf-8-sig"))
    if config.get("schema_version") != 1:
        raise ValueError("Unknown academic evaluation manifest version")
    backend = OnnxDiacritizer.from_environment()
    splits = config["splits"]
    dev, dev_ids, dev_subjects = _load_frozen_cases(directory, splits["development"])
    stamp = datetime.now(timezone.utc).isoformat()
    if calibrate:
        responses = []
        candidates = config["threshold_candidates"]
        if not isinstance(candidates, list) or not 1 <= len(candidates) <= 12:
            raise ValueError("Supply a bounded, predefined confidence grid")
        for option in candidates:
            probability, margin = option["min_probability"], option["min_margin"]
            if (type(probability) not in (int, float) or type(margin) not in (int, float) or
                    not 0.5 <= probability <= 1 or not 0 < margin <= 1):
                raise ValueError("Invalid confidence candidate")
            backend.min_probability, backend.min_margin = probability, margin
            score = evaluate(dev, backend)["scores"]["guarded_neural"]
            objective = min((score["internal_precision"] or 0) / .97, (score["internal_coverage"] or 0) / .95,
                            (score["final_precision"] or 0) / .92, (score["final_coverage"] or 0) / .95,
                            .035 / max(score["der_no_case"] if score["der_no_case"] is not None else 1, .035))
            responses.append({"min_probability":probability,"min_margin":margin,"objective":objective,"scores":score})
        selected = max(responses, key=lambda row:(row["objective"], -(row["scores"]["der_no_case"] if row["scores"]["der_no_case"] is not None else 1)))
        backend.min_probability, backend.min_margin = selected["min_probability"], selected["min_margin"]
        return {"schema_version":1,"status_v14":"PARTIAL","scope":"DEVELOPMENT_CALIBRATION_ONLY","observed_at":stamp,
                "development_sha256":splits["development"]["sha256"],"development_disciplines":dev_subjects,
                "model":_model_measurement(backend),"candidates":responses,
                "selection":{key:selected[key] for key in ("min_probability","min_margin")}}

    calibration = json.loads(_pinned_local(directory, config["calibration_receipt"]))
    actual = _model_measurement(backend)
    pins = ("model_sha256", "model_format", "vocab_sha256")
    if (calibration["scope"] != "DEVELOPMENT_CALIBRATION_ONLY" or
            calibration["development_sha256"] != splits["development"]["sha256"] or
            any(calibration["model"][key] != actual[key] for key in pins) or
            any(actual[key] != calibration["selection"][key] for key in ("min_probability", "min_margin"))):
        raise ValueError("Evaluation must use the on-disk model manifest frozen from development calibration")
    prepared, already_seen = {}, dev_ids
    for name in ("msa_academic_heldout", "classical_heldout"):
        spec = splits[name]
        academic = name == "msa_academic_heldout"
        cases, groups, subjects = _load_frozen_cases(directory, spec, academic=academic)
        for key, values in groups.items():
            if values & already_seen[key]:
                raise ValueError(f"Frozen data splits overlap: {key}")
        if academic:
            _validate_academic_coverage(cases, subjects)
        evidence = {"training_overlap_audit": _validated_overlap_evidence(directory, spec, actual["model_sha256"], len(cases))}
        if name == "classical_heldout":
            evidence["qac_alignment"] = _pinned_local(directory, spec["qac_alignment"])
        already_seen = {key:already_seen[key] | values for key, values in groups.items()}
        prepared[name] = (cases, subjects, spec["sha256"], evidence)
    strata = {}
    for name, (cases, subjects, source_sha256, evidence) in prepared.items():
        result = evaluate(cases, backend)
        strata[name] = {**result,"cases":len(cases),"disciplines":subjects,"source_sha256":source_sha256,
                        "evidence_sha256":{key:hashlib.sha256(value).hexdigest() for key, value in evidence.items()}}
    return {"schema_version":1,"status_v14":"PARTIAL","scope":"FROZEN_BENCHMARK_MEASUREMENT","observed_at":stamp,
            "model":actual,"calibration_sha256":config["calibration_receipt"]["sha256"],"strata":strata,
            "gate_decision":"REQUIRES_INDEPENDENT_EVIDENCE_REVIEW"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--model-manifest", type=Path)
    parser.add_argument("--audit-training-overlap", type=Path, metavar="MANIFEST")
    parser.add_argument("--diagnose-published-text", type=Path, metavar="MANIFEST")
    parser.add_argument("--tanzil-split", type=Path)
    parser.add_argument("--frozen-manifest", type=Path)
    parser.add_argument("--calibrate", action="store_true")
    args = parser.parse_args()
    if args.audit_training_overlap:
        if args.model_manifest or args.frozen_manifest or args.cache or args.tanzil_split or args.calibrate or args.diagnose_published_text:
            parser.error("Training overlap audit is separate from inference and calibration")
        result = audit_training_overlap(args.audit_training_overlap.resolve(strict=True))
    elif not args.model_manifest:
        parser.error("Inference and calibration require --model-manifest")
    elif args.diagnose_published_text:
        if args.frozen_manifest or args.cache or args.tanzil_split or args.calibrate:
            parser.error("Published-text diagnosis requires its own manifest")
        os.environ["SIRAG_DIA_ONNX_MANIFEST"] = str(args.model_manifest.resolve(strict=True))
        result = diagnose_published_text(args.diagnose_published_text.resolve(strict=True), OnnxDiacritizer.from_environment())
    elif args.frozen_manifest and not (args.cache or args.tanzil_split):
        os.environ["SIRAG_DIA_ONNX_MANIFEST"] = str(args.model_manifest.resolve(strict=True))
        result = run_frozen(args.frozen_manifest.resolve(strict=True), calibrate=args.calibrate)
    elif args.cache and args.tanzil_split and not (args.frozen_manifest or args.calibrate):
        os.environ["SIRAG_DIA_ONNX_MANIFEST"] = str(args.model_manifest.resolve(strict=True))
        result = run(args.cache, args.tanzil_split)
    else:
        parser.error("Provide a frozen manifest (optionally --calibrate) or a diagnostic cache and Tanzil split")
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()

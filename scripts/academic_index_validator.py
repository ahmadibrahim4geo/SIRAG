"""Read-only consistency audit of independently observed final indexes/references.

Ledger: {docx_sha256, pdf_sha256, page_count, independent_observation: true,
 targets: [{id, number, physical_page, printed_page}],
 expected: [{index, id}],
 observed: [{index, id, number, physical_page, printed_page}]}
Use distinct group IDs for individual in-text references; physical_page is
the actual target destination, not the page containing the index. Observations
must come from final rendered output. This tool does not establish provenance.
"""
import argparse
import hashlib
import json
import unicodedata
from pathlib import Path


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def normalize(value):
    if not isinstance(value, str):
        raise ValueError("Labels must be strings")
    cleaned = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c
                      for c in unicodedata.normalize("NFC", value)
                      if c not in "\u200c\u200d\u200e\u200f\u061c\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
    return " ".join(cleaned.split()).strip()


def labels_match(actual, expected, *, abjad_policy="strict_hamza"):
    if actual == expected:
        return True, None
    if abjad_policy in ("strict_hamza", "alif_variant_accepted"):
        norm_a = actual.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
        norm_e = expected.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
        if norm_a == norm_e and actual != expected:
            if abjad_policy == "alif_variant_accepted":
                return True, "ABJAD_ALIF_VARIANT_ACCEPTED"
            return False, "ABJAD_ALIF_VARIANT_MISMATCH"
    return False, None


def audit(ledger, docx_sha, pdf_sha, actual_page_count, *, abjad_policy="strict_hamza"):
    issues = []
    def issue(code, **details):
        issues.append({"code": code, **details})
    if ledger.get("docx_sha256") != docx_sha or ledger.get("pdf_sha256") != pdf_sha:
        issue("STALE_HASH")
    if type(actual_page_count) is not int or actual_page_count < 1:
        raise ValueError("Positive actual page count required")
    if ledger.get("page_count") != actual_page_count:
        issue("PAGE_COUNT_MISMATCH")
    if ledger.get("independent_observation") is not True:
        issue("OBSERVATION_UNVERIFIED")
    targets, expected, observed = (ledger.get(k) for k in ("targets", "expected", "observed"))
    if not all(isinstance(x, list) for x in (targets, expected, observed)) or not targets or not expected:
        raise ValueError("Nonempty target and expected inventories and observed list required")
    def key(row, field):
        value = row.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Nonempty stable " + field + " required")
        return value
    def values(row):
        page = row.get("physical_page")
        if type(page) is not int or not 1 <= page <= actual_page_count:
            raise ValueError("Physical page outside rendered document")
        label = normalize(row.get("printed_page"))
        if not label:
            raise ValueError("Printed page label unavailable; cannot verify")
        return normalize(row.get("number")), label, page
    target_map = {}
    for row in targets:
        ident = key(row, "id")
        if ident in target_map:
            issue("DUPLICATE_TARGET", id=ident)
        target_map[ident] = values(row)
    exp, obs = {}, {}
    for row in expected:
        group, ident = key(row, "index"), key(row, "id")
        ids = exp.setdefault(group, [])
        if ident in ids:
            issue("DUPLICATE_EXPECTED", index=group, id=ident)
        ids.append(ident)
        if ident not in target_map:
            issue("UNKNOWN_TARGET", index=group, id=ident)
    for row in observed:
        group, ident = key(row, "index"), key(row, "id")
        ids = obs.setdefault(group, [])
        if ident in ids:
            issue("DUPLICATE_ENTRY", index=group, id=ident)
        ids.append(ident)
        result = values(row)
        if ident not in exp.get(group, []):
            issue("UNEXPECTED_ENTRY", index=group, id=ident)
        if ident not in target_map:
            issue("DANGLING_TARGET", index=group, id=ident)
        else:
            abjad_notes = []
            for label, actual, wanted in zip(("NUMBER", "PRINTED_PAGE", "PHYSICAL_PAGE"), result, target_map[ident]):
                if label == "PRINTED_PAGE":
                    ok, variant_note = labels_match(actual, wanted, abjad_policy=abjad_policy)
                    if not ok:
                        code = variant_note or (label + "_MISMATCH")
                        issue(code, index=group, id=ident, actual=actual, expected=wanted)
                    elif variant_note:
                        abjad_notes.append({"index": group, "id": ident, "note": variant_note})
                elif actual != wanted:
                    issue(label + "_MISMATCH", index=group, id=ident, actual=actual, expected=wanted)
    for group, ids in exp.items():
        actual = obs.get(group, [])
        for ident in ids:
            if ident not in actual:
                issue("MISSING_ENTRY", index=group, id=ident)
        if actual != ids:
            issue("INDEX_ORDER_OR_COVERAGE", index=group)
    for group in obs.keys() - exp.keys():
        issue("UNEXPECTED_INDEX", index=group)
    return {"status": "FAIL" if issues else "PASS_SUPPLIED_EVIDENCE_ONLY",
            "docx_sha256": docx_sha, "pdf_sha256": pdf_sha,
            "expected_entries": len(expected), "observed_entries": len(observed),
            "issues": issues, "native_visual_acceptance": "NOT_ESTABLISHED_BY_THIS_TOOL"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger"); p.add_argument("docx"); p.add_argument("pdf")
    args = p.parse_args()
    import pymupdf
    with pymupdf.open(args.pdf) as pdf:
        if not pdf.is_pdf:
            raise ValueError("PDF required")
        page_count = len(pdf)
    result = audit(json.loads(Path(args.ledger).read_text(encoding="utf-8")),
                   digest(args.docx), digest(args.pdf), page_count)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["issues"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

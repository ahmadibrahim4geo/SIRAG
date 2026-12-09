"""Read the exact owner-supplied V10 archive without extracting or executing it."""
import argparse
import hashlib
import json
import re
from zipfile import ZipFile

ROOT = "SIRAG_MASTER_EXPANSION_PLAN_V10.0/"
EXPECTED = {
    "REQUIREMENTS_MATRIX.md": "99281ae8d4a6bd1eca3a8de79e5afe40cc77723c77ca86eb29676071eab2ccd1",
    "REFERENCES/V3_BASELINE_FULL.md": "6faf0a8bc6a2fc49c4125db4b8d1738b2908abf0a36e9aee18ee07018b9e3fd0",
    "PHASE_01_REPOSITORY_AUDIT/V9_REQUIREMENTS.json": "1cb7c0f99e55277daaba22de2302b89aad08acf96f6a3bcd36c8f3a8b0f691ce",
}
ROW = re.compile(r"^\|\s*((?:P\d{2}|V5|ML|AW|AD|V9|V10)-R\d{2})\s*\|")
SECTION = re.compile(r"^## (\d+)\.")

def digest(value):
    return hashlib.sha256(value).hexdigest()

def matrix_rows(text):
    rows = []
    seen = set()
    for line_no, line in enumerate(text.splitlines(), 1):
        match = ROW.match(line)
        if not match:
            continue
        ident = match.group(1)
        if ident in seen:
            raise ValueError("duplicate requirement: " + ident)
        seen.add(ident)
        columns = [value.strip() for value in line.split("|")[1:-1]]
        phase = "P10" if ident.startswith("AD-") else columns[1]
        rows.append({"id": ident, "line": line_no, "phase": phase,
                     "source_line_sha256": digest(line.encode("utf-8")),
                     "source_text": line, "atomic_review": "NOT_REVIEWED"})
    if not rows:
        raise ValueError("empty matrix")
    return rows

def v3_sections(text):
    lines = text.splitlines()
    starts = [(int(match.group(1)), i) for i, line in enumerate(lines, 1)
              if (match := SECTION.match(line))]
    if [number for number, _ in starts] != list(range(26)):
        raise ValueError("unexpected V3 section sequence")
    return [{"section": number, "start_line": start,
             "end_line": starts[i + 1][1] - 1 if i + 1 < len(starts) else len(lines),
             "review": "NOT_ATOMICALLY_RECONCILED"}
            for i, (number, start) in enumerate(starts)]

def read_plan(path):
    content = {}
    with ZipFile(path) as archive:
        names = archive.namelist()
        for rel, expected in EXPECTED.items():
            name = ROOT + rel
            if names.count(name) != 1:
                raise ValueError("missing or duplicate source: " + rel)
            if archive.getinfo(name).file_size > 2 * 1024 * 1024:
                raise ValueError("oversized source")
            raw = archive.read(name)
            if digest(raw) != expected:
                raise ValueError("source hash differs: " + rel)
            content[rel] = raw.decode("utf-8")
    rows = matrix_rows(content["REQUIREMENTS_MATRIX.md"])
    if len(rows) != 233:
        raise ValueError("unexpected matrix count")
    sections = v3_sections(content["REFERENCES/V3_BASELINE_FULL.md"])
    v9 = json.loads(content["PHASE_01_REPOSITORY_AUDIT/V9_REQUIREMENTS.json"])["requirements"]
    if {r["id"] for r in v9} != {r["id"] for r in rows if r["id"].startswith("V9-")}:
        raise ValueError("V9 requirement IDs differ")
    p01 = [r["id"] for r in rows if re.search(r"\bP01\b", r["phase"])]
    if len(p01) != 27:
        raise ValueError("unexpected P01 source count")
    return {"source_sha256": EXPECTED, "rows": rows, "v3_sections": sections,
            "p01_ids": p01, "v9_count": len(v9),
            "status": "SOURCE_INDEX_ONLY_NOT_ATOMIC_ACCEPTANCE"}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    args = parser.parse_args()
    print(json.dumps(read_plan(args.archive), ensure_ascii=False, indent=2))

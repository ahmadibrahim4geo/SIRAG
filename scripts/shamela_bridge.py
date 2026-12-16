"""Read-only search of an explicitly authorized local Shamela export."""
import argparse
import hashlib
import io
import json
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

if __package__ == "scripts":
    from .diacritization.unicode_contract import strip_word_marks
    from .v10_local_policy import require_local_actions, require_private_file
else:
    from diacritization.unicode_contract import strip_word_marks
    from v10_local_policy import require_local_actions, require_private_file

TRACKS = frozenset(("grammar_morphology", "rhetoric_style", "lexicon_vocalization",
                    "historical_geography_toponyms", "research"))
PURPOSES = frozenset(("metadata", "citation", "vocalization"))
MAX_SOURCE_BYTES = 32 * 1024 * 1024
MAX_RECORD_CHARS = 128 * 1024


def _words(text):
    return " ".join(re.findall(r"[^\W_]+", strip_word_marks(text).replace("ـ", "").casefold()))


def _records(payload, extension):
    if extension == ".jsonl":
        with io.TextIOWrapper(io.BytesIO(payload), encoding="utf-8-sig") as file:
            while line := file.readline(MAX_RECORD_CHARS + 1):
                if len(line) > MAX_RECORD_CHARS:
                    raise ValueError("Oversized Shamela export record")
                if line.strip():
                    yield json.loads(line)
        return
    with closing(sqlite3.connect(":memory:")) as db:
        if not hasattr(db, "deserialize"):
            raise RuntimeError("SQLite snapshot loading is unavailable in this Python runtime")
        db.deserialize(payload)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        table = db.execute("SELECT type FROM pragma_table_list WHERE schema='main' AND name='shamela_passages'").fetchone()
        if table != ("table",):
            raise ValueError("Expected a plain shamela_passages table in an immutable export")
        for (limit, encoded) in db.execute("SELECT length(record_json), CASE WHEN length(record_json) <= ? THEN record_json END FROM main.shamela_passages", (MAX_RECORD_CHARS,)):
            if limit is None or limit > MAX_RECORD_CHARS or not isinstance(encoded, str):
                raise ValueError("Invalid Shamela export record")
            yield json.loads(encoded)


def _rights(row):
    rights = row.get("rights")
    if not isinstance(rights, dict) or rights.get("local_text_search") is not True:
        return None
    terms = rights.get("terms_url")
    license_label = rights.get("license")
    if not isinstance(terms, str) or not isinstance(license_label, str) or not license_label.strip():
        return None
    link = urlsplit(terms)
    if link.scheme != "https" or not link.hostname or link.username is not None:
        return None
    return rights


def _quality_tier(row, has_text_rights):
    review = row.get("quality_review")
    if not isinstance(review, dict):
        return "S3"
    if review.get("digitization") == "poor":
        return "S0"
    if (not has_text_rights or review.get("verified_sample") is not True
            or not isinstance(review.get("locator"), str) or not review["locator"].strip()):
        return "S3"
    if row["track"] == "historical_geography_toponyms":
        return "S2" if review.get("explicit_vocalization") is True else "S0"
    coverage = review.get("vocalized_token_fraction")
    if review.get("explicit_vocalization") is True or (type(coverage) in (int, float) and 0.7 <= coverage <= 1):
        return "S1"
    return "S0"


def search_shamela(query, source_path, *, read_approved=False, track=None, purpose="metadata", limit=10):
    if read_approved is not True:
        raise PermissionError("Shamela corpus access requires explicit local read authorization")
    if not isinstance(query, str) or len(query) > 500 or not (needle := _words(query)):
        raise ValueError("A searchable Shamela query of at most 500 characters is required")
    if track is not None and track not in TRACKS or purpose not in PURPOSES or type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("Invalid Shamela query scope or limit")
    raw_path = Path(source_path)
    if str(raw_path).startswith(("\\\\", "//")) or raw_path.is_symlink():
        raise ValueError("Expected a local corpus export without symlinks")
    path = raw_path.resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in (".jsonl", ".sqlite", ".sqlite3"):
        raise ValueError("Expected a JSONL or SQLite Shamela export")
    with path.open("rb") as file:
        payload = file.read(MAX_SOURCE_BYTES + 1)
    if len(payload) > MAX_SOURCE_BYTES:
        raise ValueError("Shamela export exceeds the local query size limit")
    source_sha256 = hashlib.sha256(payload).hexdigest()
    with closing(_records(payload, path.suffix.lower())) as records:
        matches, examined = _search_records(records, needle, track, purpose, limit)
    return {"status": "PASS", "source": "shamela_local_export", "source_sha256": source_sha256,
            "examined_records": examined, "result_limit_reached": len(matches) == limit,
            "purpose": purpose, "matches": matches}


def _search_records(records, needle, track, purpose, limit):
    matches = []
    examined = 0
    for row in records:
        examined += 1
        required = ("book_id", "title", "author", "edition", "part", "page", "track")
        if not isinstance(row, dict) or any(not isinstance(row.get(key), str) or not row[key].strip() for key in required):
            raise ValueError("Each Shamela record requires edition-specific bibliographic and page fields")
        if row["track"] not in TRACKS:
            raise ValueError("Invalid Shamela record track")
        if track and row["track"] != track:
            continue
        rights = _rights(row)
        tier = _quality_tier(row, bool(rights))
        if purpose == "vocalization" and tier not in ("S1", "S2"):
            continue
        text = row.get("text", "") if rights and purpose != "metadata" else ""
        if not isinstance(text, str):
            raise ValueError("Invalid Shamela text field")
        if not any(f" {needle} " in f" {_words(field)} " for field in (row["title"], row["author"], row["book_id"], text)):
            continue
        match = {key: row[key] for key in required}
        match["quality_tier"] = tier
        match["source_locator"] = {key: row[key] for key in ("book_id", "edition", "part", "page")}
        match["access_level"] = "METADATA"
        if rights:
            match["rights"] = {"license": rights["license"], "terms_url": rights["terms_url"]}
            max_chars = rights.get("excerpt_max_chars")
            if purpose != "metadata" and type(max_chars) is int and 0 < len(text) <= min(max_chars, 500):
                match["excerpt"] = text
                match["access_level"] = "AUTHORIZED_PASSAGE"
                if tier == "S2" and isinstance(row.get("historical_name_vocalized"), str):
                    match["historical_toponym"] = {"historical_name_vocalized": row["historical_name_vocalized"],
                                                  "shamela_source_locator": match["source_locator"]}
        matches.append(match)
        if len(matches) == limit:
            break
    return matches, examined


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", required=True, help="Read a consent-bound query on stdin")
    parser.parse_args()
    args = json.load(sys.stdin)
    for contract in args.pop("contracts", []):
        require_local_actions(contract, ("run",))
        require_private_file(contract, args["source_path"], "read")
    print(json.dumps(search_shamela(**args), ensure_ascii=False))


if __name__ == "__main__":
    main()

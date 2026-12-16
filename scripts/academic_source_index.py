"""Incremental local scholarly index with distinct work, edition and passage identities."""

import argparse
import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
SHA256 = re.compile(r"[a-f0-9]{64}")
DOI = re.compile(r"10\.\d{4,9}/[^\s?#]+", re.I)
LOCALE = re.compile(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*")
MAX_INDEXED_TITLES = 12
REVIEW_DEADLINE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})", re.ASCII)
CURRENT_INDEX_RIGHTS = """
    json_type(e.rights_json,'$.local_index') = 'true'
    AND json_extract(e.rights_json,'$.license_evidence_id') <> ''
    AND (json_extract(e.rights_json,'$.review_due') IS NULL OR (
        instr(json_extract(e.rights_json,'$.review_due'),'T') = 11
        AND (substr(json_extract(e.rights_json,'$.review_due'),-1) = 'Z' OR
         substr(json_extract(e.rights_json,'$.review_due'),-6,1) IN ('+','-'))
        AND julianday(json_extract(e.rights_json,'$.review_due')) > julianday('now')))
"""
SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS works (
    work_id TEXT PRIMARY KEY, source_id TEXT NOT NULL, title TEXT NOT NULL,
    lang TEXT, discipline TEXT, kind TEXT NOT NULL, identifier TEXT UNIQUE,
    bibliographic_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS editions (
    edition_id TEXT PRIMARY KEY, work_id TEXT NOT NULL REFERENCES works(work_id),
    version TEXT NOT NULL, digital_copy_id TEXT NOT NULL,
    document_sha256 TEXT NOT NULL, rights_sha256 TEXT NOT NULL, rights_json TEXT NOT NULL,
    UNIQUE(work_id, digital_copy_id)
);
CREATE TABLE IF NOT EXISTS passages (
    passage_id TEXT PRIMARY KEY, edition_id TEXT NOT NULL REFERENCES editions(edition_id),
    locator_json TEXT NOT NULL, text_sha256 TEXT NOT NULL, source_text TEXT,
    UNIQUE(edition_id, locator_json)
);
CREATE VIRTUAL TABLE IF NOT EXISTS searchable USING fts5(object_id UNINDEXED, work_id UNINDEXED,
    object_kind UNINDEXED, normalized, tokenize='trigram');
CREATE TABLE IF NOT EXISTS checkpoints (input_sha256 TEXT PRIMARY KEY, next_line INTEGER NOT NULL);
"""


def serialized(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def text_sha(text):
    return hashlib.sha256(text.encode("utf8")).hexdigest()


def folded(text):
    text = unicodedata.normalize("NFC", text).casefold()
    return " ".join(re.sub(r"[\u0640\u064b-\u0652\u0670]", "", text).split())


def checked(value, pattern, label):
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ValueError(f"Invalid {label}")
    return value


def review_deadline(rights):
    due = rights.get("review_due")
    if due is None:
        return None
    checked(due, REVIEW_DEADLINE, "rights review deadline with UTC offset")
    return datetime.fromisoformat(due)


def allows_index_text(rights, deadline):
    return (rights.get("local_index") is True and bool(rights.get("license_evidence_id"))
            and (deadline is None or deadline > datetime.now(timezone.utc)))


def refresh_search(db, object_id, work_id, kind, text):
    db.execute("DELETE FROM searchable WHERE object_id = ? AND object_kind = ?", (object_id, kind))
    if text:
        db.execute("INSERT INTO searchable VALUES (?,?,?,?)", (object_id, work_id, kind, folded(text)))


def normalized_issn(value):
    compact = re.sub(r"[\s-]", "", value.upper())
    if not re.fullmatch(r"\d{7}[0-9X]", compact, re.ASCII):
        raise ValueError("Invalid ISSN")
    coefficients = zip(compact, range(8, 0, -1))
    if sum((10 if digit == "X" else int(digit)) * coefficient for digit, coefficient in coefficients) % 11:
        raise ValueError("Invalid ISSN check digit")
    return f"{compact[:4]}-{compact[4:]}"


def save_work(db, record):
    work_id = checked(record["work_id"], ID, "work ID")
    source_id = checked(record["source_id"], ID, "source ID")
    title = record["title"]
    if not isinstance(title, str) or not title.strip() or len(title) > 1500:
        raise ValueError("A bounded original title is required")
    identifier = record.get("identifier") or record.get("doi")
    if identifier is not None:
        if not isinstance(identifier, str) or not 1 <= len(identifier) <= 300:
            raise ValueError("Invalid persistent work identifier")
        doi = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", identifier, flags=re.I)
        if DOI.fullmatch(doi):
            identifier = "doi:" + doi.lower()
    kind = record["work_kind"]
    if not isinstance(kind, str) or not kind.strip() or len(kind) > 50:
        raise ValueError("Original work kind required")
    serials = {key:normalized_issn(record[key]) for key in ("issn", "eissn", "issn_l") if record.get(key)}
    if kind == "journal" and serials and identifier is None:
        identifier = "issn:" + (serials.get("issn_l") or serials.get("issn") or serials["eissn"])
    old = db.execute("SELECT source_id, identifier FROM works WHERE work_id=?", (work_id,)).fetchone()
    if old and old != (source_id, identifier):
        raise ValueError("Work identity changed. Reconcile source and identifiers before importing")
    metadata = {k: record.get(k) for k in ("authors", "publisher", "institution", "repository_url", "degree", "department",
                "degree_awarded", "published", "deposited", "doi", "handle", "urn", "archive_url", "alternate_titles",
                "platform_source_ids", "peer_review_policy_url", "field_provenance", "related_work_ids")
                if record.get(k) is not None}
    metadata.update(serials)
    db.execute("""INSERT INTO works VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(work_id) DO UPDATE SET
               title=excluded.title, lang=excluded.lang, discipline=excluded.discipline,
               kind=excluded.kind, bibliographic_json=excluded.bibliographic_json""",
               (work_id, source_id, title, record.get("language"), record.get("discipline"), kind,
                identifier, serialized(metadata)))
    refresh_search(db, work_id, work_id, "work", title)
    refresh_title_aliases(db, work_id, metadata.get("alternate_titles"))


def refresh_title_aliases(db, work_id, aliases):
    db.execute("DELETE FROM searchable WHERE work_id=? AND object_kind='title-alias'", (work_id,))
    if isinstance(aliases, list):
        for index, alias in enumerate(aliases[:MAX_INDEXED_TITLES]):
            if (isinstance(alias, dict) and alias.get("origin") in ("SOURCE_RECORD", "USER_TRANSLATION", "REVIEWED_GLOSSARY") and
                    isinstance(alias.get("language"), str) and LOCALE.fullmatch(alias["language"]) and
                    isinstance(alias.get("title"), str) and 2 <= len(folded(alias["title"])) <= 1500 and
                    isinstance(alias.get("source_locator"), str) and alias["source_locator"].strip()):
                refresh_search(db, f"{work_id}:{index}", work_id, "title-alias", alias["title"])


def save_edition(db, record):
    edition_id = checked(record["edition_id"], ID, "edition ID")
    work_id = checked(record["work_id"], ID, "work ID")
    copy_id = checked(record["digital_copy_id"], ID, "digital copy ID")
    document_sha = checked(record["document_sha256"], SHA256, "document SHA-256")
    rights = record["rights"]
    if not isinstance(rights, dict) or not str(rights.get("terms_url", "")).startswith("https://"):
        raise ValueError("An item-level rights record is required")
    if rights.get("local_index") is True and not rights.get("license_evidence_id"):
        raise ValueError("Local text indexing requires an item-level license receipt")
    deadline = review_deadline(rights)
    digest = text_sha(serialized(rights))
    old = db.execute("SELECT work_id, digital_copy_id, document_sha256, version, rights_sha256 FROM editions WHERE edition_id=?",
                     (edition_id,)).fetchone()
    if old and old[:4] != (work_id, copy_id, document_sha, record["version"]):
        raise ValueError("New document or version requires a distinct edition ID")
    if old and digest != old[4] and record.get("previous_rights_sha256") != old[4]:
        raise ValueError("A rights update requires the current rights fingerprint")
    db.execute("""INSERT INTO editions VALUES (?,?,?,?,?,?,?) ON CONFLICT(edition_id) DO UPDATE SET
               rights_sha256=excluded.rights_sha256, rights_json=excluded.rights_json""",
               (edition_id, work_id, record["version"], copy_id, document_sha, digest, serialized(rights)))
    if not allows_index_text(rights, deadline):
        db.execute("""DELETE FROM searchable WHERE object_kind='passage' AND object_id IN
                   (SELECT passage_id FROM passages WHERE edition_id=?)""", (edition_id,))
        db.execute("UPDATE passages SET source_text=NULL WHERE edition_id=?", (edition_id,))


def save_passage(db, record):
    passage_id = checked(record["passage_id"], ID, "passage ID")
    edition_id = checked(record["edition_id"], ID, "edition ID")
    doc_sha = checked(record["document_sha256"], SHA256, "document SHA-256")
    passage_sha = checked(record["text_sha256"], SHA256, "text SHA-256")
    edition = db.execute("SELECT work_id, document_sha256, rights_json FROM editions WHERE edition_id=?", (edition_id,)).fetchone()
    if not edition or doc_sha != edition[1] or not isinstance(record["locator"], dict) or not record["locator"]:
        raise ValueError("Passage locator must be bound to the registered edition bytes")
    text = record.get("text")
    if text is not None:
        rights = json.loads(edition[2])
        if (not allows_index_text(rights, review_deadline(rights)) or not isinstance(text, str) or
                not 1 <= len(text) <= 12000 or text_sha(text) != passage_sha):
            raise ValueError("Passage text has no current indexing permission or differs from its fingerprint")
    locator = serialized(record["locator"])
    old = db.execute("SELECT edition_id, locator_json, text_sha256 FROM passages WHERE passage_id=?", (passage_id,)).fetchone()
    if old and old != (edition_id, locator, passage_sha):
        raise ValueError("Existing passage cannot be moved to another locator or source")
    db.execute("INSERT INTO passages VALUES (?,?,?,?,?) ON CONFLICT(passage_id) DO UPDATE SET source_text=excluded.source_text",
               (passage_id, edition_id, locator, passage_sha, text))
    refresh_search(db, passage_id, edition[0], "passage", text)


def ingest(db_path, source_path, limit):
    # Fingerprint the same open file used for ingestion and commit checkpoints with the rows.
    with source_path.open("rb") as source, closing(sqlite3.connect(db_path)) as db:
        input_sha = hashlib.file_digest(source, "sha256").hexdigest()
        source.seek(0)
        db.executescript(SCHEMA)
        db.execute("PRAGMA secure_delete = ON")
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO searchable(searchable, rank) VALUES('secure-delete', 1)")
            if db.execute("PRAGMA user_version").fetchone()[0] == 0:
                for work_id, saved_metadata in db.execute("SELECT work_id,bibliographic_json FROM works"):
                    refresh_title_aliases(db, work_id, json.loads(saved_metadata).get("alternate_titles"))
                db.execute("PRAGMA user_version=1")
            prior = db.execute("SELECT next_line FROM checkpoints WHERE input_sha256=?", (input_sha,)).fetchone()
            start = prior[0] if prior else 0
            new_position = start
            for index, raw in enumerate(source):
                if index < start:
                    continue
                if len(raw) > 65536:
                    raise ValueError(f"Record exceeds 64 KiB at line {index + 1}")
                if raw.strip():
                    record = json.loads(raw)
                    writer = {"work": save_work, "edition": save_edition, "passage": save_passage}[record["record_type"]]
                    writer(db, record)
                new_position = index + 1
                if new_position - start >= limit:
                    break
            complete = not source.readline(65537)
            source.seek(0)
            if hashlib.file_digest(source, "sha256").hexdigest() != input_sha:
                raise ValueError("Input changed during ingestion")
            db.execute("INSERT INTO checkpoints VALUES (?,?) ON CONFLICT(input_sha256) DO UPDATE SET next_line=excluded.next_line",
                       (input_sha, new_position))
        return {"input_sha256": input_sha, "lines_processed": new_position - start, "next_line": new_position,
                "input_consumed": complete}


def search(request):
    queries = request.get("queries", [])
    edition_state = request.get("edition_state")
    coverage = request.get("coverage") is True
    if coverage and edition_state is not None:
        raise ValueError("Select coverage or edition status")
    if edition_state is None and not coverage and (not isinstance(queries, list) or not 1 <= len(queries) <= 12):
        raise ValueError("Supply one to twelve original or explicitly associated query variants")
    limit = request.get("limit", 12)
    allowed = request.get("permitted_source_ids")
    if allowed is not None and (not isinstance(allowed, list) or len(allowed) > 1000 or not all(isinstance(s, str) and ID.fullmatch(s) for s in allowed)):
        raise ValueError("Invalid permitted source IDs")
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("Invalid search limit")
    path = Path(request["source_path"]).resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.row_factory = sqlite3.Row
        if edition_state is not None:
            return compare_edition(db, edition_state, allowed)
        if coverage:
            return coverage_by_source(db, allowed)
        matches = {}
        for query in queries:
            text = query["text"]
            if not isinstance(text, str) or not 2 <= len(folded(text)) <= 300:
                raise ValueError("Query must contain 2–300 characters")
            origin = query.get("origin", "ORIGINAL")
            if origin not in {"ORIGINAL", "USER_TRANSLATION", "REVIEWED_GLOSSARY"}:
                raise ValueError("A cross-language variant requires user or reviewed glossary provenance")
            needle = folded(text)
            # The trigram index requires three characters. Two-character CJK queries
            # use a literal substring on a bounded, read-only result set.
            predicate = "searchable MATCH ?" if len(needle) >= 3 else "instr(s.normalized, ?) > 0"
            expression = '"' + needle.replace('"', '""') + '"' if len(needle) >= 3 else needle
            sql = f"""SELECT s.object_id, s.object_kind, w.work_id, w.source_id, w.title, w.lang, w.discipline,
                      w.kind AS work_kind, w.bibliographic_json, p.locator_json, p.text_sha256,
                      e.edition_id, e.digital_copy_id, e.document_sha256, e.rights_sha256, e.version,
                      alias.value AS matched_title_alias
                      FROM searchable s JOIN works w ON w.work_id=s.work_id
                      LEFT JOIN json_each(w.bibliographic_json,'$.alternate_titles') alias ON s.object_kind='title-alias'
                        AND s.object_id=w.work_id || ':' || alias.key
                      LEFT JOIN passages p ON s.object_kind='passage' AND p.passage_id=s.object_id
                      LEFT JOIN editions e ON p.edition_id=e.edition_id
                      WHERE {predicate} AND (? IS NULL OR lower(CASE WHEN s.object_kind='title-alias'
                        THEN json_extract(alias.value,'$.language') ELSE w.lang END)=lower(?)) AND (? IS NULL OR w.discipline=?)
                      AND (? IS NULL OR w.kind=?)
                      AND (s.object_kind='work' OR (s.object_kind='title-alias' AND alias.type='object') OR ({CURRENT_INDEX_RIGHTS}))
                      AND (? IS NULL OR w.source_id IN (SELECT value FROM json_each(?)))
                      ORDER BY s.object_kind DESC, s.object_id LIMIT ?"""
            scope = json.dumps(allowed) if allowed is not None else None
            args = (expression, query.get("language"), query.get("language"), request.get("discipline"),
                    request.get("discipline"), request.get("work_kind"), request.get("work_kind"), scope, scope,
                    limit * (MAX_INDEXED_TITLES + 1))
            for record in db.execute(sql, args):
                row = dict(record)
                row["bibliographic_metadata"] = json.loads(row.pop("bibliographic_json"))
                alias_json = row.pop("matched_title_alias")
                locator = row.pop("locator_json")
                if locator:
                    row["locator"] = json.loads(locator)
                match = {"origin": origin, "language": query.get("language")}
                if row["object_kind"] == "title-alias":
                    row["object_kind"], row["object_id"] = "work", row["work_id"]
                    match["matched_title_alias"] = json.loads(alias_json)
                key = (row["object_kind"], row["object_id"])
                if key not in matches:
                    matches[key] = {**row, "matching_queries": []}
                matches[key]["matching_queries"].append(match)
        return {"status": "PARTIAL", "search_scope": "AUTHORIZED_LOCAL_INDEX", "claims_assessed": False,
                "matches": list(matches.values())[:limit]}


def compare_edition(db, prior, allowed):
    edition = checked(prior["edition_id"], ID, "edition ID")
    record = db.execute("""SELECT e.document_sha256,e.rights_sha256,e.rights_json,w.source_id
                           FROM editions e JOIN works w ON e.work_id=w.work_id WHERE edition_id=?""", (edition,)).fetchone()
    if not record or (allowed is not None and record["source_id"] not in allowed):
        return {"status":"NOT_RUN", "reason":"EDITION_UNAVAILABLE_IN_SCOPE", "edition_id":edition}
    changes = [field for field in ("document_sha256", "rights_sha256")
               if checked(prior[field], SHA256, field) != record[field]]
    rights = json.loads(record["rights_json"])
    try:
        deadline = review_deadline(rights)
    except ValueError:
        changes.append("rights_review_date_invalid")
    else:
        if deadline is not None and deadline <= datetime.now(timezone.utc):
            changes.append("rights_review_due")
    if rights.get("local_index") is not True or not rights.get("license_evidence_id"):
        changes.append("local_text_indexing_not_allowed")
    return {"status":"PARTIAL", "edition_id":edition, "changes":changes,
            "current_fingerprints": {field:record[field] for field in ("document_sha256", "rights_sha256")},
            "requires_evidence_rereview":bool(changes), "network_checked":False}


def coverage_by_source(db, allowed):
    scope = json.dumps(allowed) if allowed is not None else None
    rows = db.execute(f"""SELECT source_id, lang, discipline, kind AS work_kind, COUNT(DISTINCT w.work_id) AS works,
                         COUNT(DISTINCT e.edition_id) AS editions, COUNT(p.passage_id) AS located_passages,
                         SUM(CASE WHEN source_text IS NOT NULL AND ({CURRENT_INDEX_RIGHTS})
                           THEN 1 ELSE 0 END) AS licensed_indexed_passages
                         FROM works w LEFT JOIN editions e ON w.work_id=e.work_id
                         LEFT JOIN passages p ON e.edition_id=p.edition_id
                         WHERE ? IS NULL OR source_id IN (SELECT value FROM json_each(?))
                         GROUP BY source_id, lang, discipline, kind ORDER BY source_id, lang, discipline, kind""", (scope, scope))
    return {"status":"PARTIAL", "denominator":"AUTHORIZED_LOCAL_INDEX_ONLY",
            "subject_coverage":[dict(row) for row in rows], "live_probe_coverage":"NOT_RUN"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--search-json", action="store_true")
    parser.add_argument("--index", type=Path)
    parser.add_argument("--authorized-jsonl", type=Path)
    parser.add_argument("--limit", type=int, default=1000)
    args = parser.parse_args()
    if args.search_json:
        result = search(json.load(sys.stdin))
    elif args.index and args.authorized_jsonl and 1 <= args.limit <= 10000:
        result = ingest(args.index, args.authorized_jsonl, args.limit)
    else:
        parser.error("Provide --search-json or --index and --authorized-jsonl")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

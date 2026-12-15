# -*- coding: utf-8 -*-
"""
SIRAG Phase 16 (P16.10) — Read-Only Parameterized Spatial SQL & Sandboxed DB Adapter.

Supports local GeoPackage / SQLite / SpatiaLite live queries (and PostGIS read-only query plans)
with strict parameterized bindings, DDL/filesystem rejection, statement timeout,
and copy-on-write sandboxed transaction writes only when explicitly authorized.
"""
from __future__ import annotations

import re
import shutil
import sqlite3
from pathlib import Path
from typing import Any

FORBIDDEN_SQL_RE = re.compile(
    r"\b(?:DROP|ALTER|TRUNCATE|ATTACH|DETACH|VACUUM|PRAGMA|LOAD_EXTENSION|CREATE\s+TRIGGER|COPY|INTO\s+OUTFILE|PG_READ_FILE|LO_IMPORT)\b|;",
    re.IGNORECASE,
)


def validate_sql_query(sql: str, *, allow_write: bool = False) -> dict[str, Any]:
    if not isinstance(sql, str) or not sql.strip():
        return {"safe": False, "reason": "Empty SQL query"}
    cleaned = sql.strip()
    if FORBIDDEN_SQL_RE.search(cleaned):
        return {"safe": False, "reason": "SQL_SECURITY_BLOCKED: Forbidden DDL, multi-statement, or extension/filesystem directive"}
    if not allow_write:
        if not re.match(r"^(?:SELECT|WITH|EXPLAIN)\b", cleaned, re.IGNORECASE):
            return {"safe": False, "reason": "READ_ONLY_DEFAULT: Only SELECT/WITH/EXPLAIN statements allowed"}
        if re.search(r"\b(?:INSERT|UPDATE|DELETE|REPLACE|CREATE)\b", cleaned, re.IGNORECASE):
            return {"safe": False, "reason": "READ_ONLY_DEFAULT: Mutating SQL forbidden without sandbox write authorization"}
    return {"safe": True, "mode": "WRITE_SANDBOX" if allow_write else "READ_ONLY"}


def query_sqlite_readonly(db_path: str | Path, sql: str, params: tuple | list = (), *, max_rows: int = 500) -> dict[str, Any]:
    """Execute a read-only parameterized SQL query against a local SQLite/GeoPackage file."""
    p = Path(db_path).resolve(strict=True)
    check = validate_sql_query(sql, allow_write=False)
    if not check["safe"]:
        return {"status": "BLOCKED_SQL", "reason": check["reason"], "rows": []}

    uri = p.as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True, timeout=10.0)
    try:
        con.row_factory = sqlite3.Row
        cur = con.execute(sql.strip(), tuple(params))
        rows = [dict(r) for r in cur.fetchmany(max_rows + 1)]
        truncated = len(rows) > max_rows
        if truncated:
            rows = rows[:max_rows]
        return {
            "status": "QUERY_READONLY_OK",
            "mode": "READ_ONLY",
            "row_count": len(rows),
            "truncated": truncated,
            "rows": rows,
        }
    finally:
        con.close()


def execute_sandboxed_db_copy_write(
    source_db: str | Path,
    target_db: str | Path,
    statements: list[tuple[str, tuple | list]],
    *,
    write_approved: bool = False,
) -> dict[str, Any]:
    """Copy-on-write SQLite/GeoPackage transaction: never mutates source_db."""
    if write_approved is not True:
        return {"status": "BLOCKED_WRITE_NOT_APPROVED"}
    src = Path(source_db).resolve(strict=True)
    dst = Path(target_db)
    if dst.exists() or dst.is_symlink() or dst.resolve() == src:
        raise FileExistsError("New copy target path required; source DB must never be overwritten")

    for sql, _ in statements:
        if FORBIDDEN_SQL_RE.search(sql.strip()):
            return {"status": "BLOCKED_SQL", "reason": "Forbidden DDL/extension directive in sandbox transaction"}

    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    con = sqlite3.connect(str(dst), timeout=15.0, isolation_level=None)
    try:
        con.execute("BEGIN IMMEDIATE;")
        for sql, params in statements:
            con.execute(sql.strip(), tuple(params))
        con.execute("COMMIT;")
        return {"status": "SANDBOX_COMMITTED", "target_db": str(dst), "statements_applied": len(statements)}
    except Exception as exc:
        con.execute("ROLLBACK;")
        dst.unlink(missing_ok=True)
        return {"status": "ROLLED_BACK", "reason": str(exc)}
    finally:
        con.close()

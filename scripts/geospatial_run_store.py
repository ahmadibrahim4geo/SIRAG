# -*- coding: utf-8 -*-
"""
SIRAG Phase 16 (P16.31) — Durable SQLite Run Store, Atomic Staging,
Idempotency Keys, Workspace Locks & Crash-Safe Resume Recovery.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import time
import uuid
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


INTERNAL_STATES = frozenset({
    "PLANNED",
    "PREFLIGHT_OK",
    "QUEUED",
    "RUNNING",
    "VALIDATING",
    "COMMITTED",
    "CANCEL_REQUESTED",
    "CANCELLED",
    "FAILED",
    "QUARANTINED",
    "RETRYABLE",
})

# Explicit mapping from internal durable store states to canonical 8-value status_v14
INTERNAL_TO_STATUS_V14 = {
    "PLANNED": "NOT_RUN",
    "PREFLIGHT_OK": "NOT_RUN",
    "QUEUED": "NOT_RUN",
    "RUNNING": "PARTIAL",
    "VALIDATING": "PARTIAL",
    "COMMITTED": "PASS",
    "CANCEL_REQUESTED": "PARTIAL",
    "CANCELLED": "NOT_RUN",
    "FAILED": "FAIL",
    "QUARANTINED": "FAIL",
    "RETRYABLE": "PARTIAL",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_idempotency_key(
    *,
    plan_hash: str,
    input_hashes: dict[str, str],
    parameters: dict[str, Any],
    provider_version: str,
    schema_digest: str,
    crs: str,
    write_root: str,
) -> str:
    payload = {
        "plan_hash": plan_hash,
        "input_hashes": dict(sorted(input_hashes.items())),
        "parameters": parameters,
        "provider_version": provider_version,
        "schema_digest": schema_digest,
        "crs": crs,
        "write_root": str(Path(write_root).resolve()),
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return sha256_bytes(raw)


def collect_shapefile_group(primary_path: Path) -> list[Path]:
    """Return primary artifact plus mandatory/present shapefile sidecars as an atomic group."""
    if primary_path.suffix.lower() != ".shp":
        return [primary_path]
    group = []
    for ext in (".shp", ".shx", ".dbf", ".prj", ".cpg", ".sbn", ".sbx"):
        cand = primary_path.with_suffix(ext)
        if cand.exists():
            group.append(cand)
    return group


class DurableGeoRunStore:
    """Transaction-safe SQLite run/step/attempt store with atomic staged commits."""

    def __init__(self, workspace_root: str | Path, db_relpath: str = ".sirag_runs/run_store.sqlite"):
        self.workspace_root = Path(workspace_root).resolve()
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self.db_path = (self.workspace_root / db_relpath).resolve()
        if not self.db_path.is_relative_to(self.workspace_root):
            raise ValueError("Run store DB must remain inside workspace_root")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.staging_root = self.workspace_root / ".sirag_runs" / "staging"
        self.staging_root.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(str(self.db_path), timeout=30.0, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA journal_mode=WAL;")
        con.execute("PRAGMA synchronous=FULL;")
        con.execute("PRAGMA foreign_keys=ON;")
        return con

    @contextmanager
    def _db(self):
        with closing(self._connect()) as con:
            yield con

    def _init_schema(self) -> None:
        with self._db() as con:
            con.executescript(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    plan_hash TEXT NOT NULL,
                    status TEXT NOT NULL,
                    correlation_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    cancel_requested INTEGER NOT NULL DEFAULT 0,
                    metadata_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS steps (
                    run_id TEXT NOT NULL,
                    step_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    status TEXT NOT NULL,
                    attempt_count INTEGER NOT NULL DEFAULT 0,
                    is_mutating INTEGER NOT NULL DEFAULT 1,
                    output_manifest_json TEXT NOT NULL DEFAULT '[]',
                    failure_json TEXT,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (run_id, step_id),
                    FOREIGN KEY (run_id) REFERENCES runs(run_id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS attempts (
                    attempt_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    step_id TEXT NOT NULL,
                    attempt_no INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    error_category TEXT,
                    error_message TEXT,
                    receipt_json TEXT
                );
                CREATE TABLE IF NOT EXISTS workspace_locks (
                    lock_key TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    acquired_at TEXT NOT NULL
                );
                """
            )

    @contextmanager
    def acquire_artifact_lock(self, lock_key: str, run_id: str):
        with self._db() as con:
            con.execute("BEGIN IMMEDIATE;")
            existing = con.execute("SELECT run_id FROM workspace_locks WHERE lock_key=?", (lock_key,)).fetchone()
            if existing is not None:
                con.execute("ROLLBACK;")
                raise RuntimeError(f"CONCURRENT_LOCK_CONFLICT: '{lock_key}' locked by run '{existing['run_id']}'")
            con.execute(
                "INSERT INTO workspace_locks(lock_key, run_id, acquired_at) VALUES (?, ?, ?)",
                (lock_key, run_id, utc_now()),
            )
            con.execute("COMMIT;")
        try:
            yield
        finally:
            with self._db() as con:
                con.execute("BEGIN IMMEDIATE;")
                con.execute("DELETE FROM workspace_locks WHERE lock_key=? AND run_id=?", (lock_key, run_id))
                con.execute("COMMIT;")

    def create_run(self, run_id: str, plan_hash: str, metadata: dict | None = None) -> dict:
        now = utc_now()
        corr = f"CORR-{uuid.uuid4().hex[:12].upper()}"
        with self._db() as con:
            con.execute("BEGIN IMMEDIATE;")
            con.execute(
                "INSERT INTO runs(run_id, plan_hash, status, correlation_id, created_at, updated_at, metadata_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (run_id, plan_hash, "PLANNED", corr, now, now, json.dumps(metadata or {}, ensure_ascii=False)),
            )
            con.execute("COMMIT;")
        return {"run_id": run_id, "status": "PLANNED", "status_v14": "NOT_RUN", "correlation_id": corr}

    def request_cancel(self, run_id: str) -> dict:
        with self._db() as con:
            con.execute("BEGIN IMMEDIATE;")
            row = con.execute("SELECT status FROM runs WHERE run_id=?", (run_id,)).fetchone()
            if not row:
                con.execute("ROLLBACK;")
                raise KeyError(f"Unknown run_id: {run_id}")
            if row["status"] == "COMMITTED":
                con.execute("ROLLBACK;")
                return {"run_id": run_id, "cancelled": False, "status": "COMMITTED", "reason": "Already committed"}
            con.execute("UPDATE runs SET cancel_requested=1, status='CANCEL_REQUESTED', updated_at=? WHERE run_id=?", (utc_now(), run_id))
            con.execute("COMMIT;")
        return {"run_id": run_id, "cancelled": True, "status": "CANCEL_REQUESTED"}

    def _is_cancel_requested(self, run_id: str) -> bool:
        with self._db() as con:
            row = con.execute("SELECT cancel_requested FROM runs WHERE run_id=?", (run_id,)).fetchone()
            return bool(row and row["cancel_requested"])

    def get_step(self, run_id: str, step_id: str) -> dict | None:
        with self._db() as con:
            row = con.execute("SELECT * FROM steps WHERE run_id=? AND step_id=?", (run_id, step_id)).fetchone()
            if not row:
                return None
            return dict(row)

    def execute_step(
        self,
        *,
        run_id: str,
        step_id: str,
        idempotency_key: str,
        final_relpath: str,
        producer_fn: Callable[[Path], list[Path]],
        validator_fn: Callable[[list[Path]], bool] | None = None,
        is_mutating: bool = True,
        max_retries: int = 0,
        overwrite_authorized: bool = False,
    ) -> dict:
        """Execute a step inside isolated staging, validate complete artifact group, and commit atomically."""
        final_target = (self.workspace_root / final_relpath).resolve()
        if not final_target.is_relative_to(self.workspace_root):
            raise ValueError("Target output escapes authorized workspace root")

        # Check resume eligibility if already committed with identical idempotency key and hashes
        existing = self.get_step(run_id, step_id)
        if existing and existing["status"] == "COMMITTED":
            if existing["idempotency_key"] == idempotency_key:
                manifest = json.loads(existing["output_manifest_json"])
                all_valid = bool(manifest) and all(
                    (self.workspace_root / m["path"]).is_file() and sha256_file(self.workspace_root / m["path"]) == m["sha256"]
                    for m in manifest
                )
                if all_valid:
                    return {
                        "run_id": run_id,
                        "step_id": step_id,
                        "status": "COMMITTED",
                        "status_v14": "PASS",
                        "resumed_from_checkpoint": True,
                        "outputs": manifest,
                    }
            # Changed inputs/parameters/rights -> invalidate checkpoint, never reuse stale output!

        if self._is_cancel_requested(run_id):
            return {"run_id": run_id, "step_id": step_id, "status": "CANCELLED", "status_v14": "NOT_RUN", "resumed_from_checkpoint": False}

        # Refuse unsafe retry on non-idempotent mutating operations
        allowed_retries = 0 if (is_mutating and not overwrite_authorized) else max(0, min(3, max_retries))
        lock_key = final_target.relative_to(self.workspace_root).as_posix()

        with self.acquire_artifact_lock(lock_key, run_id):
            if final_target.exists() and not overwrite_authorized:
                raise FileExistsError(f"NO_OVERWRITE_POLICY: Target already exists: {lock_key}")

            last_err = None
            for attempt_no in range(1, allowed_retries + 2):
                attempt_id = f"ATT-{uuid.uuid4().hex[:10].upper()}"
                started = utc_now()
                stage_dir = self.staging_root / run_id / f"{step_id}_try{attempt_no}"
                if stage_dir.exists():
                    shutil.rmtree(stage_dir, ignore_errors=True)
                stage_dir.mkdir(parents=True, exist_ok=True)

                with self._db() as con:
                    con.execute("BEGIN IMMEDIATE;")
                    con.execute(
                        """
                        INSERT INTO steps(run_id, step_id, idempotency_key, status, attempt_count, is_mutating, updated_at)
                        VALUES (?, ?, ?, 'RUNNING', ?, ?, ?)
                        ON CONFLICT(run_id, step_id) DO UPDATE SET
                            idempotency_key=excluded.idempotency_key,
                            status='RUNNING',
                            attempt_count=steps.attempt_count + 1,
                            updated_at=excluded.updated_at
                        """,
                        (run_id, step_id, idempotency_key, attempt_no, int(is_mutating), started),
                    )
                    con.execute(
                        "INSERT INTO attempts(attempt_id, run_id, step_id, attempt_no, status, started_at) VALUES (?, ?, ?, ?, 'RUNNING', ?)",
                        (attempt_id, run_id, step_id, attempt_no, started),
                    )
                    con.execute("COMMIT;")

                try:
                    if self._is_cancel_requested(run_id):
                        raise InterruptedError("CANCEL_REQUESTED_BEFORE_COMMIT")

                    staged_primary = stage_dir / final_target.name
                    produced_paths = producer_fn(staged_primary)
                    if not produced_paths:
                        raise RuntimeError("Producer returned no artifacts")

                    # Expand shapefile sidecars if applicable
                    all_staged: list[Path] = []
                    for p in produced_paths:
                        for gp in collect_shapefile_group(Path(p)):
                            if gp not in all_staged:
                                all_staged.append(gp)

                    for sp in all_staged:
                        if not sp.is_file() or sp.stat().st_size == 0:
                            raise RuntimeError(f"Incomplete staged artifact: {sp.name}")

                    if validator_fn is not None and not validator_fn(all_staged):
                        raise ValueError("VALIDATION_FAILED_IN_STAGING")

                    if self._is_cancel_requested(run_id):
                        raise InterruptedError("CANCEL_REQUESTED_BEFORE_ATOMIC_COMMIT")

                    # Atomic commit of complete artifact group
                    final_target.parent.mkdir(parents=True, exist_ok=True)
                    committed_manifest = []
                    moved_pairs: list[tuple[Path, Path]] = []
                    try:
                        for sp in all_staged:
                            dest = final_target.parent / sp.name
                            if dest.exists() and not overwrite_authorized:
                                raise FileExistsError(f"Target collision on commit: {dest.name}")
                            digest = sha256_file(sp)
                            os.replace(str(sp), str(dest))
                            moved_pairs.append((sp, dest))
                            committed_manifest.append({
                                "path": dest.relative_to(self.workspace_root).as_posix(),
                                "sha256": digest,
                                "bytes": dest.stat().st_size,
                            })
                    except Exception:
                        # Rollback partial group commit cleanly
                        for _, dest in moved_pairs:
                            if dest.exists():
                                dest.unlink(missing_ok=True)
                        raise

                    ended = utc_now()
                    with self._db() as con:
                        con.execute("BEGIN IMMEDIATE;")
                        con.execute(
                            "UPDATE steps SET status='COMMITTED', output_manifest_json=?, failure_json=NULL, updated_at=? WHERE run_id=? AND step_id=?",
                            (json.dumps(committed_manifest, ensure_ascii=False), ended, run_id, step_id),
                        )
                        con.execute(
                            "UPDATE attempts SET status='COMMITTED', ended_at=?, receipt_json=? WHERE attempt_id=?",
                            (ended, json.dumps(committed_manifest, ensure_ascii=False), attempt_id),
                        )
                        con.execute("UPDATE runs SET status='COMMITTED', updated_at=? WHERE run_id=?", (ended, run_id))
                        con.execute("COMMIT;")

                    shutil.rmtree(stage_dir, ignore_errors=True)
                    return {
                        "run_id": run_id,
                        "step_id": step_id,
                        "status": "COMMITTED",
                        "status_v14": "PASS",
                        "resumed_from_checkpoint": False,
                        "attempts": attempt_no,
                        "outputs": committed_manifest,
                    }
                except InterruptedError as exc:
                    shutil.rmtree(stage_dir, ignore_errors=True)
                    ended = utc_now()
                    with self._db() as con:
                        con.execute("BEGIN IMMEDIATE;")
                        con.execute("UPDATE steps SET status='CANCELLED', updated_at=? WHERE run_id=? AND step_id=?", (ended, run_id, step_id))
                        con.execute("UPDATE attempts SET status='CANCELLED', ended_at=?, error_category='CANCELLED', error_message=? WHERE attempt_id=?", (ended, str(exc), attempt_id))
                        con.execute("UPDATE runs SET status='CANCELLED', updated_at=? WHERE run_id=?", (ended, run_id))
                        con.execute("COMMIT;")
                    return {"run_id": run_id, "step_id": step_id, "status": "CANCELLED", "status_v14": "NOT_RUN", "reason": str(exc)}
                except Exception as exc:
                    last_err = exc
                    shutil.rmtree(stage_dir, ignore_errors=True)
                    ended = utc_now()
                    fail_info = {
                        "error_category": type(exc).__name__,
                        "reason": str(exc),
                        "cleanup": "staging_purged_zero_partial_published",
                        "retry_policy": "NO_RETRY_MUTATING" if is_mutating else "BOUNDED_BACKOFF",
                        "no_overwrite_verified": True,
                    }
                    with self._db() as con:
                        con.execute("BEGIN IMMEDIATE;")
                        con.execute(
                            "UPDATE steps SET status='FAILED', failure_json=?, updated_at=? WHERE run_id=? AND step_id=?",
                            (json.dumps(fail_info, ensure_ascii=False), ended, run_id, step_id),
                        )
                        con.execute(
                            "UPDATE attempts SET status='FAILED', ended_at=?, error_category=?, error_message=? WHERE attempt_id=?",
                            (ended, type(exc).__name__, str(exc), attempt_id),
                        )
                        con.execute("UPDATE runs SET status='FAILED', updated_at=? WHERE run_id=?", (ended, run_id))
                        con.execute("COMMIT;")
                    if attempt_no <= allowed_retries:
                        time.sleep(0.05 * attempt_no)
                        continue
                    return {
                        "run_id": run_id,
                        "step_id": step_id,
                        "status": "FAILED",
                        "status_v14": "FAIL",
                        "failure": fail_info,
                    }
        raise RuntimeError(f"Unexpected execution fallthrough: {last_err}")

    def get_run_summary(self, run_id: str) -> dict:
        with self._db() as con:
            r = con.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
            if not r:
                raise KeyError(f"Unknown run_id: {run_id}")
            steps = [dict(row) for row in con.execute("SELECT * FROM steps WHERE run_id=? ORDER BY step_id", (run_id,)).fetchall()]
            attempts = [dict(row) for row in con.execute("SELECT * FROM attempts WHERE run_id=? ORDER BY started_at", (run_id,)).fetchall()]
        return {
            "run_id": run_id,
            "status": r["status"],
            "status_v14": INTERNAL_TO_STATUS_V14.get(r["status"], "PARTIAL"),
            "correlation_id": r["correlation_id"],
            "plan_hash": r["plan_hash"],
            "steps": steps,
            "attempts_count": len(attempts),
        }


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--run-id", required=True)
    args = ap.parse_args()
    store = DurableGeoRunStore(args.workspace)
    print(json.dumps(store.get_run_summary(args.run_id), ensure_ascii=False, indent=2))

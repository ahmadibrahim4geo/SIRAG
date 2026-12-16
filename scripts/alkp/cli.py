"""CLI entrypoint for SIRAG ALKP (retrieve, lesson, audit, contract, index)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from scripts.alkp import ALKP_DIR
from scripts.alkp.build_index import DEFAULT_DB_PATH, build_alkp_index
from scripts.alkp.contextual_auditor import audit_arabic_text_contextual
from scripts.alkp.contract import build_writing_contract
from scripts.alkp.retriever import retrieve_rules


def _ensure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def main(argv: list[str] | None = None) -> int:
    _ensure_utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("retrieve")
    r.add_argument("--query", required=True)
    r.add_argument("--category")
    r.add_argument("--mode", default="AUTO")
    r.add_argument("--budget", type=int)
    r.add_argument("--limit", type=int, default=8)
    r.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)

    a = sub.add_parser("audit")
    a.add_argument("--text", required=True)
    a.add_argument("--contract-json")
    a.add_argument("--mode", default="AUTO")
    a.add_argument("--context", default="")

    c = sub.add_parser("contract")
    c.add_argument("--profile-json")
    c.add_argument("--turn-json")

    idx = sub.add_parser("index")
    idx.add_argument("--out", type=Path, default=DEFAULT_DB_PATH)

    args = ap.parse_args(argv)
    if args.cmd == "retrieve":
        scope: dict[str, Any] = {}
        if args.category:
            scope["category"] = args.category
        out = retrieve_rules(args.query, scope=scope, budget=args.budget, mode=args.mode, db_path=args.db, limit=args.limit)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "audit":
        turn = json.loads(args.contract_json) if args.contract_json else {"alkp_mode": args.mode}
        out = audit_arabic_text_contextual(args.text, turn_request=turn, surrounding_context=args.context)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "contract":
        prof = json.loads(args.profile_json) if args.profile_json else None
        turn = json.loads(args.turn_json) if args.turn_json else None
        print(json.dumps(build_writing_contract(prof, turn), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "index":
        print(json.dumps(build_alkp_index(ALKP_DIR, args.out), ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

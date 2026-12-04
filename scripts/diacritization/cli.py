"""CLI entrypoint for SIRAG Arabic Diacritization Engine."""
import argparse
import json
import sys
from pathlib import Path

from .doc_adapter import process_docx_copy
from .operations import SUPPORTED_OPERATIONS, run_dia_operation
from .selective_engine import MODES


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sirag-dia", description="SIRAG Arabic Diacritization Engine (DIA)")
    parser.add_argument("--op", default="ADD", choices=SUPPORTED_OPERATIONS)
    parser.add_argument("--mode", default="D1", choices=MODES)
    parser.add_argument("--remove-policy", default="all", choices=["all", "keep_shadda", "keep_tanwin", "custom"])
    parser.add_argument("--text", default=None)
    parser.add_argument("--input-file", default=None)
    parser.add_argument("--output-file", default=None)
    parser.add_argument("--allow-correction", action="store_true")
    parser.add_argument("--protect", action="append", default=[])
    args = parser.parse_args(argv)

    brief = {
        "operation": args.op,
        "mode": args.mode,
        "remove_policy": args.remove_policy,
        "allow_mark_correction": args.allow_correction,
        "protected_spans": args.protect,
        "external_services_allowed": False,
    }

    if args.input_file and args.input_file.lower().endswith(".docx"):
        if not args.output_file:
            print(json.dumps({"error": "DOCX mode requires --output-file (never overwrite input)"}, ensure_ascii=False))
            return 2
        res = process_docx_copy(args.input_file, args.output_file, brief)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    src_text = args.text if args.text is not None else (Path(args.input_file).read_text(encoding="utf-8") if args.input_file else sys.stdin.read())
    res = run_dia_operation(src_text, brief)
    if args.output_file:
        Path(args.output_file).write_text(res["output_text"], encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

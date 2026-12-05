"""CLI entrypoint for SIRAG Scientific Translation Auditor & Pipeline."""
import argparse
import json
from pathlib import Path
import sys

from .pipeline import audit_translation_pair


def audit_document_cli(argv):
    from .doc_pipeline import audit_long_document_chunks, extract_docx_segments

    parser = argparse.ArgumentParser(prog="sirag-tr document", description="Audit matching paragraph IDs in aligned DOCX copies")
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--direction", default="en-ar")
    parser.add_argument("--checkpoint", type=Path, help="local sensitive audit cache, separate from both inputs")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    if args.resume and not args.checkpoint:
        parser.error("--resume requires --checkpoint")
    if args.checkpoint and any(
        args.checkpoint.resolve() == path.resolve()
        or (args.checkpoint.exists() and path.exists() and args.checkpoint.samefile(path))
        for path in (args.source, args.target)
    ):
        parser.error("--checkpoint must be separate from both input documents")
    result = audit_long_document_chunks(
        extract_docx_segments(args.source), extract_docx_segments(args.target),
        args.direction, args.checkpoint, args.resume,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] != "AUDITED")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["document"]:
        return audit_document_cli(argv[1:])
    parser = argparse.ArgumentParser(prog="sirag-tr", description="SIRAG Scientific Translation Auditor",
                                     epilog="Use 'document --help' to audit aligned DOCX copies.")
    parser.add_argument("--source", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--direction", default="en-ar")
    parser.add_argument("--level", default="L2", choices=["L0", "L1", "L2", "L3"])
    parser.add_argument("--dia-mode", default="D0", choices=["D0", "D1", "D2", "D3", "D4", "D5"])
    parser.add_argument("--mqm-profile", default="SIRAG-MQM-derived-1-5-10", choices=["SIRAG-MQM-derived-1-5-10", "MQM-0-1-5-25"])
    parser.add_argument("--protect", action="append", default=[])
    args = parser.parse_args(argv)

    res = audit_translation_pair(
        source_text=args.source,
        target_text=args.target,
        direction=args.direction,
        protected_spans=args.protect,
        requested_level=args.level,
        target_diacritization_mode=args.dia_mode,
        mqm_profile=args.mqm_profile,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["s7_status"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())

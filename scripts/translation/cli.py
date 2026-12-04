"""CLI entrypoint for SIRAG Scientific Translation Auditor & Pipeline."""
import argparse
import json

from .pipeline import audit_translation_pair


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sirag-tr", description="SIRAG Scientific Translation Auditor")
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

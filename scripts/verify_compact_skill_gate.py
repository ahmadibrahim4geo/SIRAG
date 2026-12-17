#!/usr/bin/env python3
"""SIRAG Phase 14 (P14b / F-09 / F-10 / G14-24) — Automated Compact SKILL.md Verification Gate."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_skill_bundle as bsb  # noqa: E402


def verify_compact_skill_gate() -> dict:
    full_ref = ROOT / "docs" / "SKILL_FULL_REFERENCE.md"
    standalone = ROOT / "standalone" / "SKILL.md"
    root_skill = ROOT / "SKILL.md"

    errors = []
    if not full_ref.is_file():
        errors.append("MISSING_FULL_REFERENCE: docs/SKILL_FULL_REFERENCE.md")
        return {"status": "FAIL", "status_v14": "FAIL", "errors": errors}

    full_txt = full_ref.read_text(encoding="utf-8")
    st_txt = standalone.read_text(encoding="utf-8")
    rt_txt = root_skill.read_text(encoding="utf-8")

    # 1. Root/standalone canonical generator parity
    expected_root = bsb.root_skill(st_txt)
    if rt_txt != expected_root:
        errors.append("ROOT_STANDALONE_DIVERGENCE")

    # 2. All 61 skill mode entries preserved
    ref_modes = re.findall(r"^- \*\*([a-z0-9-]+)\*\* —", full_txt, re.M)
    st_modes = re.findall(r"^- \*\*([a-z0-9-]+)\*\* —", st_txt, re.M)
    rt_modes = re.findall(r"^- \*\*([a-z0-9-]+)\*\* —", rt_txt, re.M)
    if len(st_modes) != 61 or st_modes != ref_modes or rt_modes != ref_modes:
        errors.append(f"SKILL_MODE_MISMATCH: ref={len(ref_modes)} standalone={len(st_modes)} root={len(rt_modes)}")

    # 3. All 10 Operating Contract rules present in compact SKILL.md
    missing_rules = []
    for n in range(1, 11):
        if f"\n{n}. " not in st_txt:
            missing_rules.append(n)
    if missing_rules:
        errors.append(f"MISSING_OPERATING_CONTRACT_RULES: {missing_rules}")

    # 4. Unified E-T0..E-T5 ladder (F-10) & zero active BLOCKED_HUMAN
    if "E-T0..E-T5" not in st_txt:
        errors.append("MISSING_UNIFIED_E_T0_E_T5_LADDER")
    if "BLOCKED_HUMAN" in st_txt or "BLOCKED_HUMAN" in rt_txt:
        errors.append("ACTIVE_BLOCKED_HUMAN_FORBIDDEN_IN_SKILL_MD")
    if "references/01-honesty-and-evidence.md" not in st_txt and "docs/SKILL_FULL_REFERENCE.md" not in st_txt:
        errors.append("MISSING_FULL_REFERENCE_POINTER")

    # 5. Byte reduction measurement (exact UTF-8 bytes, never guessed tokens)
    full_bytes = len(full_txt.encode("utf-8"))
    st_bytes = len(st_txt.encode("utf-8"))
    rt_bytes = len(rt_txt.encode("utf-8"))
    reduction_pct = round((1.0 - (rt_bytes / full_bytes)) * 100.0, 2) if full_bytes else 0.0
    if rt_bytes >= full_bytes * 0.50:
        errors.append(f"INSUFFICIENT_COMPACTION: root={rt_bytes} vs ref={full_bytes}")

    return {
        "schema_version": "1.0.0",
        "gate": "F-09_COMPACT_SKILL_ACTIVATION",
        "status": "PASS" if not errors else "FAIL",
        "status_v14": "PASS" if not errors else "FAIL",
        "evidence_tier": "E-T0",
        "full_reference_bytes_utf8": full_bytes,
        "standalone_compact_bytes_utf8": st_bytes,
        "root_compact_bytes_utf8": rt_bytes,
        "utf8_byte_reduction_pct": reduction_pct,
        "skills_preserved": len(st_modes),
        "operating_contract_rules_preserved": 10 - len(missing_rules),
        "unified_evidence_ladder": "E-T0..E-T5",
        "full_reference_sha256": hashlib.sha256(full_ref.read_bytes()).hexdigest(),
        "root_skill_sha256": hashlib.sha256(root_skill.read_bytes()).hexdigest(),
        "errors": errors,
    }


if __name__ == "__main__":
    res = verify_compact_skill_gate()
    print(json.dumps(res, ensure_ascii=False, indent=2))
    raise SystemExit(0 if res["status"] == "PASS" else 1)

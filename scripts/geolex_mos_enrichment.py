"""Enrich reviewed GeoLex and Arabic academic terminology crosswalks cleanly for Phase 15 MOS gates."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def build_mos_multilingual_terms() -> dict[str, Any]:
    """Crosswalk existing reviewed GeoLex and scientific terms with verified MOS vocabulary scopes without fabricating glosses."""
    cw_path = ROOT / "knowledge/geolex/baseline_crosswalk.json"
    terms_path = ROOT / "knowledge/arabic/diacritization/scientific_terms/terms_500.json"
    disambig_path = ROOT / "knowledge/geolex/disambiguation_pairs_v10.json"
    rhet_path = ROOT / "knowledge/arabic-academic/rhetoric_bank_q5.json"

    cw = json.loads(cw_path.read_text(encoding="utf-8"))
    terms = json.loads(terms_path.read_text(encoding="utf-8"))
    disambig = json.loads(disambig_path.read_text(encoding="utf-8"))
    rhet = json.loads(rhet_path.read_text(encoding="utf-8"))

    term_by_id = {e["sense_id"]: e for e in terms.get("entries", []) if e.get("sense_id")}
    disambig_by_id = {p["concept_id"]: p for p in disambig.get("pairs", []) if p.get("concept_id")}

    mos_vocabularies = ["EN08_UNTERM", "EN09_AGROVOC", "EN10_GETTY_TGN", "EN11_WIKIDATA", "GE18_GEONAMES"]
    records = []
    vocalized_linked = 0
    for rec in cw.get("records", []):
        cid = rec["concept_id"]
        dia_ids = rec.get("legacy_dia_term_ids") or []
        vocalizations = []
        for tid in dia_ids:
            t_entry = term_by_id.get(tid)
            if t_entry and t_entry.get("vocalized_forms"):
                vocalizations.extend(t_entry["vocalized_forms"])
        if vocalizations:
            vocalized_linked += 1
        d_pair = disambig_by_id.get(cid)
        records.append(
            {
                "concept_id": cid,
                "en_term": rec.get("en_term"),
                "ar_preferred": rec.get("ar_preferred"),
                "discipline": rec.get("discipline"),
                "vocalized_ar_forms": list(dict.fromkeys(vocalizations)),
                "has_disambiguation_card": d_pair is not None,
                "review_status": "REVIEWED_LOCAL_SEED_NOT_HUMAN_GOLD",
                "mos_candidate_vocabularies": mos_vocabularies,
                "project_glossary_overridable": True,
            }
        )

    out = {
        "schema_version": "1.0.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "policy": "Zero fabricated translations or unreviewed gold promotion; combines existing reviewed GeoLex crosswalk, diacritized M1 seeds, and Q5 rhetoric bank.",
        "source_sha256": {
            "baseline_crosswalk": hashlib.sha256(cw_path.read_bytes()).hexdigest(),
            "terms_500": hashlib.sha256(terms_path.read_bytes()).hexdigest(),
            "disambiguation_pairs": hashlib.sha256(disambig_path.read_bytes()).hexdigest(),
            "rhetoric_bank_q5": hashlib.sha256(rhet_path.read_bytes()).hexdigest(),
        },
        "counts": {
            "geolex_concepts": len(records),
            "concepts_with_vocalized_arabic": vocalized_linked,
            "scientific_terms_total": len(terms.get("entries", [])),
            "scientific_terms_confidence": dict(Counter(e.get("confidence") for e in terms.get("entries", []))),
            "disambiguation_pairs": len(disambig_by_id),
            "rhetoric_bank_q5_devices": len(rhet.get("devices", [])),
        },
        "records": records,
    }
    return out


def main() -> int:
    data = build_mos_multilingual_terms()
    out_path = ROOT / "knowledge/academic-sources/mos_multilingual_terms.json"
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(out_path.relative_to(ROOT)), **data["counts"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

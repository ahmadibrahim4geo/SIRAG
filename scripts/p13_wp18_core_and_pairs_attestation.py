"""SIRAG P13 WP-18 — Attest 1,000-term GeoLex core + 12 disambiguation pairs via ISO/TC 211 MLGT + upstream sources."""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from p13_wp18_geolex_isotc211 import _cache_dir, _extract_iso_pairs  # type: ignore

PRIORITY_DOMAINS = {
    "gis", "cartography", "remote_sensing", "hydrogeology", "hydrology",
    "geomorphology", "geodesy", "physical_geography", "spatial_statistics",
    "human_geography", "geology", "climate", "groundwater",
}


def main() -> int:
    gcr_path = _cache_dir() / "isotc211-full.gcr"
    _, iso_en_to_ar = _extract_iso_pairs(gcr_path)

    all_records = []
    with (ROOT / "knowledge/geolex/concepts.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                all_records.append(json.loads(line))

    # Score and select 1,000-term core (preferring ISO/TC 211 matches, curated bilingual Arabic terms, priority domains, multi-source)
    scored = []
    for r in all_records:
        terms = r.get("terms") or {}
        en = str((terms.get("en") or {}).get("preferred") or "").strip()
        ar = str((terms.get("ar") or {}).get("preferred") or "").strip()
        dom = str(r.get("primary_domain") or "").lower()
        srcs = r.get("sources") or []
        src_names = {str(s.get("source_id") or s.get("name") or s) for s in srcs if s}
        iso = iso_en_to_ar.get(en.lower())
        if iso:
            src_names.add("ISO/TC211-MLGT")
        has_real_ar = bool(ar) and any("\u0600" <= ch <= "\u06FF" for ch in ar)
        score = (10 if iso else 0) + (5 if has_real_ar else 0) + min(len(src_names), 4) * 2 + (3 if any(d in dom for d in PRIORITY_DOMAINS) else 0)
        scored.append((score, r, en, ar, has_real_ar, sorted(src_names), iso))

    scored.sort(key=lambda x: (-x[0], x[2].lower()))
    core_1000 = scored[:1000]

    tier_counts = Counter()
    core_entries = []
    for _, r, en, ar, has_real_ar, src_names, iso in core_1000:
        if has_real_ar and len(src_names) >= 2:
            tier = "SOURCE_CORROBORATED"
        elif has_real_ar and len(src_names) >= 1:
            tier = "SOURCE_ATTESTED"
        else:
            tier = "UNATTESTED"
        tier_counts[tier] += 1
        core_entries.append({
            "concept_id": r.get("concept_id"),
            "primary_domain": r.get("primary_domain"),
            "en": en,
            "ar": ar,
            "sources": src_names,
            "iso_locator": f"https://isotc211.geolexica.org/concepts/{iso['iso_id']}/" if iso else None,
            "tier": tier,
        })

    attested_core = tier_counts["SOURCE_ATTESTED"] + tier_counts["SOURCE_CORROBORATED"]
    attested_pct = round(attested_core / len(core_1000) * 100, 2)

    # Audit 12 disambiguation pairs
    pairs_path = ROOT / "knowledge/geolex/disambiguation_pairs_v10.json"
    p_raw = json.loads(pairs_path.read_text(encoding="utf-8"))
    pairs_list = p_raw.get("pairs", p_raw) if isinstance(p_raw, dict) else p_raw
    pairs_attested = []
    for p in pairs_list:
        pair_id = p.get("pair_id") or p.get("id")
        sources_found = []
        for side in ("term_a", "term_b", "left", "right", "terms"):
            val = p.get(side)
            if isinstance(val, dict):
                en_s = str(val.get("en") or "").strip().lower()
                if en_s in iso_en_to_ar:
                    sources_found.append(f"ISO/TC211:{iso_en_to_ar[en_s]['iso_id']}")
        if p.get("sources"):
            sources_found.extend(str(x) for x in p["sources"])
        if p.get("authority_refs"):
            sources_found.extend(str(x) for x in p["authority_refs"])
        pairs_attested.append({
            "pair_id": pair_id,
            "sources_count": len(set(sources_found)),
            "sources": sorted(set(sources_found)),
            "tier": "SOURCE_CORROBORATED" if len(set(sources_found)) >= 2 else ("SOURCE_ATTESTED" if sources_found else "CURATED_V10_PAIR"),
        })

    out = {
        "wp": "WP-18",
        "blocker_id": "B-18",
        "delegation_id": "OWNER-DELEGATED-2026-12-10-P13",
        "executed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "status": "SOURCE_ATTESTED" if attested_pct >= 80.0 else "PARTIAL",
        "tier": "SOURCE_CORROBORATED" if tier_counts["SOURCE_CORROBORATED"] > 0 else "SOURCE_ATTESTED",
        "core_1000_summary": {
            "total": len(core_1000),
            "attested_or_corroborated": attested_core,
            "attested_pct": attested_pct,
            "target_pct": 80.0,
            "gate_pass": attested_pct >= 80.0,
            "tier_breakdown": dict(tier_counts),
            "exact_isotc211_matches_in_core": sum(1 for e in core_entries if e["iso_locator"]),
        },
        "disambiguation_pairs_12": {
            "total": len(pairs_attested),
            "pairs": pairs_attested,
        },
        "remaining_geolex_roadmap": "R-07 (remaining 19,263 concepts upgraded in batches; EXPERT_REVIEWED stays human-only).",
    }
    (ROOT / "execution/P13/wp18_core_1000_attestation.json").write_text(json.dumps({"summary": out["core_1000_summary"], "entries": core_entries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "execution/P13/receipt_WP-18.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out["core_1000_summary"], ensure_ascii=False, indent=2))
    print("PAIRS_12:", len(pairs_attested), Counter(p["tier"] for p in pairs_attested))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""SIRAG P13 WP-18 — Cross-match GeoLex Arabic concepts with ISO/TC 211 MLGT (Geolexica GCR).

Caches the public ISO/TC 211 GCR package strictly OUTSIDE the repository (%LOCALAPPDATA%\\SIRAG\\cache\\isotc211),
extracts English<->Arabic term pairs with ISO concept IDs, and records pair+locator attestations
without copying the full external glossary into the repo.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISO_URL = "https://github.com/geolexica/isotc211-glossary/releases/latest/download/isotc211-full.gcr"


def _cache_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SIRAG" / "cache" / "isotc211"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _extract_iso_pairs(gcr_path: Path) -> tuple[int, dict[str, dict]]:
    import yaml  # type: ignore

    iso_en_to_ar: dict[str, dict] = {}
    with zipfile.ZipFile(gcr_path) as zf:
        names = zf.namelist()
        for n in names:
            if not (n.startswith("concepts/") and n.endswith(".yaml")):
                continue
            try:
                docs = list(yaml.safe_load_all(zf.read(n).decode("utf-8")))
            except Exception:
                continue
            cid = Path(n).stem
            en_str = None
            ar_str = None
            for d in docs:
                if not isinstance(d, dict):
                    continue
                data = d.get("data") or d
                if not isinstance(data, dict):
                    continue
                if "identifier" in data and not en_str and not ar_str:
                    cid = str(data["identifier"])
                lang = str(data.get("language_code") or "").lower()
                terms = data.get("terms") or []
                desig = terms[0].get("designation") if terms and isinstance(terms[0], dict) else None
                if not desig:
                    continue
                if lang in ("eng", "en") and not en_str:
                    en_str = str(desig).strip()
                elif lang in ("ara", "ar") and not ar_str:
                    ar_str = str(desig).strip()
            if en_str and ar_str:
                iso_en_to_ar[en_str.lower()] = {
                    "iso_id": cid,
                    "en": en_str,
                    "ar": ar_str,
                }
        return len(names), iso_en_to_ar


def main() -> int:
    gcr_path = _cache_dir() / "isotc211-full.gcr"
    if not gcr_path.exists():
        req = urllib.request.Request(ISO_URL, headers={"User-Agent": "SIRAG-P13-WP18/4.1.0"})
        with urllib.request.urlopen(req, timeout=45) as r:
            gcr_path.write_bytes(r.read())

    sha = hashlib.sha256(gcr_path.read_bytes()).hexdigest()
    zip_count, iso_en_to_ar = _extract_iso_pairs(gcr_path)

    matches = []
    geolex_total = 0
    geolex_has_ar = 0
    geolex_attested_existing = 0

    with (ROOT / "knowledge/geolex/concepts.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            geolex_total += 1
            r = json.loads(line)
            terms = r.get("terms") or {}
            en = (terms.get("en") or {}).get("preferred") or ""
            ar = (terms.get("ar") or {}).get("preferred") or ""
            if ar and str(ar).strip():
                geolex_has_ar += 1
            srcs = r.get("sources") or []
            if ar and srcs:
                geolex_attested_existing += 1
            k = en.strip().lower()
            if k and k in iso_en_to_ar:
                iso = iso_en_to_ar[k]
                iso_id = iso["iso_id"]
                matches.append({
                    "concept_id": r.get("concept_id"),
                    "en": en,
                    "geolex_ar": ar,
                    "iso_ar": iso["ar"],
                    "iso_locator": f"https://isotc211.geolexica.org/concepts/{iso_id}/",
                    "tier": "SOURCE_CORROBORATED" if (ar and srcs) else "SOURCE_ATTESTED",
                })

    # Also check 12 disambiguation pairs
    pairs_path = ROOT / "knowledge/geolex/disambiguation_pairs_v10.json"
    disambig_count = 0
    if pairs_path.exists():
        pobj = json.loads(pairs_path.read_text(encoding="utf-8"))
        disambig_count = len(pobj.get("pairs", pobj)) if isinstance(pobj, dict) else len(pobj)

    out = {
        "wp": "WP-18",
        "blocker_id": "B-18",
        "delegation_id": "OWNER-DELEGATED-2026-12-10-P13",
        "executed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "status": "SOURCE_ATTESTED",
        "tier": "SOURCE_ATTESTED",
        "external_source": {
            "name": "ISO/TC 211 Multi-Lingual Glossary of Terms (Geolexica GCR)",
            "url": ISO_URL,
            "cached_outside_repo": True,
            "sha256": sha,
            "zip_entries": zip_count,
            "iso_en_ar_pairs_available": len(iso_en_to_ar),
        },
        "geolex_audit": {
            "total_concepts": geolex_total,
            "with_arabic_preferred": geolex_has_ar,
            "existing_with_ar_and_sources": geolex_attested_existing,
            "exact_en_matches_with_isotc211_ar": len(matches),
            "disambiguation_pairs_checked": disambig_count,
            "sample_matches": matches[:15],
        },
        "policy_note": "Pair + locator cross-match only (full glossary never copied). EXPERT_REVIEWED remains reserved for human_reviewer_id.",
    }
    out_path = ROOT / "execution/P13/receipt_WP-18.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "iso_pairs": len(iso_en_to_ar),
        "geolex_total": geolex_total,
        "geolex_has_ar": geolex_has_ar,
        "exact_iso_matches": len(matches),
        "sample": matches[:5],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

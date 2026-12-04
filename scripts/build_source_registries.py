"""Compile unified V4.1 source, license, and geospatial registries from verified probe results."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ALIASES = {
    "XAR03": ["AR05"],
    "AR05": ["XAR03"],
    "XGIS08": ["GRS-12"],
    "GRS-12": ["XGIS08"],
    "XGIS04": ["GRS-13"],
    "GRS-13": ["XGIS04"],
    "XGIS05": ["GRS-28"],
    "GRS-28": ["XGIS05"],
}

TABLE_ROW_RE = re.compile(r"^\|\s*(GRS-\d+|X?(?:AR|WR|EX|GIS|NLP)\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|")
URL_RE = re.compile(r"https?://[^\s\)\]>\"']+")
BOOK_RE = re.compile(r"^-\s+(B\d{2}|XB\d{2})\s+[—–-]\s+(.+)$|^-\s+(XB\d{2})\s+(.+)$")
GRB_RE = re.compile(r"^\|\s*(GRB-\d{2})\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|$")
DOMAIN_RE = re.compile(r"^-\s+(UNDRR|IPCC AR6|WMO|OGC|EPSG|USGS|Copernicus|Esri)[^:]*:\s*(https?://\S+)\s+[—–-]\s+(.+)$")


def categorize(sid: str) -> str:
    if sid.startswith(("GRS", "XGIS")):
        return "geospatial"
    if sid.startswith("XEX"):
        return "examiner"
    if sid.startswith(("NLP", "XNLP")):
        return "nlp_benchmark"
    if sid.startswith(("WR", "XWR")):
        return "rhetoric_reporting"
    return "arabic_academic"


def build_registries(plan_path: Path, probe_path: Path, out_root: Path = ROOT) -> dict:
    plan_lines = plan_path.read_text(encoding="utf-8").splitlines()
    probe = {r["source_id"]: r for r in json.loads(probe_path.read_text(encoding="utf-8"))["results"]}

    sources = []
    seen_ids = set()

    for idx, line in enumerate(plan_lines, 1):
        m = TABLE_ROW_RE.match(line)
        if m:
            sid = m.group(1)
            if sid in seen_ids:
                continue
            seen_ids.add(sid)
            p = probe.get(sid, {})
            um = URL_RE.search(line)
            url = um.group(0).rstrip(".,;:") if um else None
            sources.append({
                "source_id": sid,
                "aliases": ALIASES.get(sid, []),
                "category": categorize(sid),
                "plan_line": idx,
                "url": url,
                "final_url": p.get("final_url"),
                "http_status": p.get("http_status"),
                "access_level": p.get("access_state", "UNCHECKED"),
                "title": p.get("title") or m.group(2).strip(),
                "section_headings": p.get("headings", []),
                "license_state": "open_source_or_standard_review_per_repo" if "github.com" in (url or "") else "copyright_metadata_and_original_notes_only",
                "allowed_storage": "bibliographic_metadata_and_original_notes_only",
                "review_date": "2026-12-04",
                "reviewer_status": "metadata_and_headings_verified" if p.get("http_status") == 200 else "unavailable_or_gated_in_probe",
            })
            continue

        mb = BOOK_RE.match(line)
        if mb:
            sid = mb.group(1) or mb.group(3)
            desc = mb.group(2) or mb.group(4)
            if sid not in seen_ids:
                seen_ids.add(sid)
                sources.append({
                    "source_id": sid,
                    "aliases": [],
                    "category": "book_reference",
                    "plan_line": idx,
                    "url": None,
                    "http_status": None,
                    "access_level": "BOOK_METADATA_ONLY",
                    "title": desc.strip(),
                    "section_headings": [],
                    "license_state": "copyrighted_print_no_redistribution",
                    "allowed_storage": "bibliographic_metadata_only",
                    "review_date": "2026-12-04",
                    "reviewer_status": "bibliographic_entry_only",
                })
            continue

        mg = GRB_RE.match(line)
        if mg:
            sid = mg.group(1)
            if sid not in seen_ids:
                seen_ids.add(sid)
                sources.append({
                    "source_id": sid,
                    "aliases": [],
                    "category": "geospatial_book_reference",
                    "plan_line": idx,
                    "url": None,
                    "http_status": None,
                    "access_level": "BOOK_METADATA_ONLY",
                    "title": mg.group(2).strip(),
                    "topics": mg.group(3).strip(),
                    "section_headings": [],
                    "license_state": "copyrighted_print_no_redistribution",
                    "allowed_storage": "bibliographic_metadata_only",
                    "review_date": "2026-12-04",
                    "reviewer_status": "bibliographic_entry_only",
                })
            continue

        md = DOMAIN_RE.match(line)
        if md:
            sid = "SPEC-" + md.group(1).replace(" ", "-")
            if sid not in seen_ids:
                seen_ids.add(sid)
                sources.append({
                    "source_id": sid,
                    "aliases": [],
                    "category": "domain_authority",
                    "plan_line": idx,
                    "url": md.group(2).rstrip(".,;:"),
                    "http_status": None,
                    "access_level": "CANDIDATE_AUTHORITY",
                    "title": md.group(1) + " — " + md.group(3).strip(),
                    "section_headings": [],
                    "license_state": "standard_terms_check_required",
                    "allowed_storage": "bibliographic_metadata_and_original_notes_only",
                    "review_date": "2026-12-04",
                    "reviewer_status": "candidate_registered",
                })

    out_dir = out_root / "knowledge" / "arabic-academic" / "sources"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "source-registry.json").write_text(
        json.dumps({"version": "v4.1-phase01", "generated_at": "2026-12-04", "total_sources": len(sources), "sources": sources}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    lic_manifest = {
        "version": "v4.1-phase01",
        "policy": "No bulk copying of copyrighted websites, phrasebanks, or books. No automatic redistribution of corpora (QALB/ZAEBUC/ALC) or proprietary styles/fonts.",
        "tiers": {
            "bibliographic_metadata_only": sum(1 for s in sources if s["allowed_storage"] == "bibliographic_metadata_only"),
            "bibliographic_metadata_and_original_notes_only": sum(1 for s in sources if s["allowed_storage"] == "bibliographic_metadata_and_original_notes_only"),
        },
        "probe_summary": {
            "web_verified_200": sum(1 for s in sources if s.get("http_status") == 200),
            "non_200_or_timeout": sum(1 for s in sources if s.get("url") and s.get("http_status") not in (None, 200)),
            "books_metadata_only": sum(1 for s in sources if s["access_level"] == "BOOK_METADATA_ONLY"),
        },
    }
    (out_dir / "license-manifest.json").write_text(json.dumps(lic_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    geo_sources = [s for s in sources if s["category"] in ("geospatial", "geospatial_book_reference", "domain_authority")]
    geo_dir = out_root / "knowledge" / "geospatial-research" / "sources"
    geo_dir.mkdir(parents=True, exist_ok=True)
    (geo_dir / "geospatial-sources.json").write_text(
        json.dumps({
            "version": "v4.1-phase01",
            "generated_at": "2026-12-04",
            "owner_reference_repos": [
                {"id": "GIS-Development-Skills", "url": "https://github.com/ahmadibrahim4geo/GIS-Development-Skills", "pinned_remote_commit": "ff570b724e353f78eb324d93c8454b06f4f49a21", "local_verified_commit": "6ecaecf7d18ed461c9fc81f54e26d05a1b775a02", "license": "MIT", "policy": "reference_first_no_auto_exec"},
                {"id": "gis-data-repositories-professional-2026", "url": "https://github.com/ahmadibrahim4geo/gis-data-repositories-professional-2026", "pinned_commit": "a82e70886be723ddd0bfa63c0dec50b346a36655", "license": "MIT", "policy": "discovery_catalog_verify_upstream"},
                {"id": "GIS-Style-Collection", "url": "https://github.com/ahmadibrahim4geo/GIS-Style-Collection", "pinned_commit": "02e6c6d95737d281c89d3a90c5d45181347d5636", "license": "UNVERIFIED_PER_ASSET", "policy": "no_unlicensed_style_redistribution"},
                {"id": "MIRSAD", "url": "https://github.com/ahmadibrahim4geo/MIRSAD", "pinned_commit": None, "license": "UNVERIFIED", "policy": "reference_only"},
                {"id": "SGI", "url": "https://github.com/ahmadibrahim4geo/SGI", "pinned_commit": None, "license": "UNVERIFIED", "policy": "distinguish_illustration_from_measured_map"},
            ],
            "total_geospatial_sources": len(geo_sources),
            "sources": geo_sources,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {"total_sources": len(sources), "geo_sources": len(geo_sources), **lic_manifest["probe_summary"]}


if __name__ == "__main__":
    summary = build_registries(
        Path(r"D:\My Software\Skills\SIRAG_MASTER_INTEGRATED_DEVELOPMENT_PLAN_v4.1.md"),
        ROOT / "reports" / "v41-reference-probe.json",
    )
    print(json.dumps(summary, indent=2))

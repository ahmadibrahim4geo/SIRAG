"""Scan a pinned, locally obtained public Parquet discovery catalog, without executing entries."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import unicodedata


FIELDS = (
    "slug", "name", "category", "catalog_url", "author", "author_url",
    "source_url", "license",
)
TOPIC_QUERIES = {
    "academic-ar": r"كتابة\s+أكاديمية|بلاغة\s+علمية|تدقيق\s+(?:لغوي|عربي)|نحو\s+عربي",
    "academic-en": r"academic (?:prose|writing|editing|style)|scientific (?:writing|clarity)|literature (?:review|matrix)",
    "defense-ar": r"مناقشة\s+(?:الرسالة|الأطروحة)|تحكيم\s+علمي",
    "defense-en": r"thesis defense|dissertation defense|academic examiner|viva voce|peer review",
    "gis-ar": r"خرائط\s+علمية|تحليل\s+مكاني|استشعار\s+عن\s+بعد|نظم\s+المعلومات\s+الجغرافية",
    "gis-en": r"scientific map|cartograph|geospatial|arcmap|qgis|spatial analysis|remote sensing",
    "rigor-ar": r"تحقق\s+إحصائي|إعادة\s+الإنتاج|سند\s+الادعاء",
    "rigor-en": r"statistic(?:s|al) verif|research reproducib|evidence synthesi|claim evidence",
}


def normalized_name(value):
    text = unicodedata.normalize("NFKC", value or "").casefold()
    return " ".join(re.findall(r"[^\W_]+", text, re.UNICODE))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def scan(catalog_path, expected_digest, revision, staging):
    import pyarrow.parquet as parquet

    if not re.fullmatch(r"[a-f0-9]{40}", revision) or not re.fullmatch(r"[a-f0-9]{64}", expected_digest):
        raise ValueError("A pinned Git revision and SHA-256 are required")
    if not catalog_path.is_file() or catalog_path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("Expected a local catalog file no larger than 64 MiB")
    if digest(catalog_path) != expected_digest:
        raise ValueError("Pinned catalog SHA-256 mismatch")
    if staging.get("format") != "sirag-easi-staging-v1":
        raise ValueError("Expected the V4.1 Atlas staging envelope")
    wanted = {normalized_name(row["title"]) for row in staging["candidates"]}
    pattern = {key: re.compile(value) for key, value in TOPIC_QUERIES.items()}
    counts, matches, topics = Counter(), Counter(), Counter()
    candidates = defaultdict(list)
    scanned = 0
    source = parquet.ParquetFile(catalog_path)
    if not set(FIELDS).issubset(source.schema_arrow.names):
        raise ValueError("Pinned catalog columns do not match the discovery schema")
    for batch in source.iter_batches(batch_size=4096, columns=FIELDS):
        for row in batch.to_pylist():
            scanned += 1
            counts[row["category"]] += 1
            name = normalized_name(row["name"])
            for key, test in pattern.items():
                if test.search(name):
                    topics[key] += 1
            if name in wanted:
                matches[name] += 1
                if len(candidates[name]) < 12:
                    candidates[name].append(row)
    if scanned != source.metadata.num_rows:
        raise ValueError("Catalog row count differs from Parquet metadata")
    if digest(catalog_path) != expected_digest:
        raise ValueError("Pinned catalog changed during scan")

    return {
        "status": "DISCOVERY_ONLY",
        "source": {
            "catalog": "ClaudSkills Open Catalog",
            "repository": "https://github.com/claudskills/catalog-public",
            "license": "CC-BY-4.0",
            "revision": revision,
            "asset": "skills.parquet",
            "sha256": expected_digest,
            "attribution": "ClaudSkills.com. Selected columns and title matches extracted by SIRAG.",
        },
        "rows_scanned": scanned,
        "category_counts": dict(sorted(counts.items())),
        "title_queries": TOPIC_QUERIES,
        "title_query_counts": {key: topics[key] for key in TOPIC_QUERIES},
        "atlas_snapshot_sha256": staging["source"]["sha256"],
        "atlas_title_candidates": {
            row["atlas_id"]: {
                "matches": matches[name],
                "shown": candidates.get(name, []),
            }
            for row in staging["candidates"]
            if (name := normalized_name(row["title"])) in matches
        },
        "limits": (
            "Normalized title matches are leads. Upstream identity, permissions and actual capabilities require review. "
            "At most 12 leads per distinct title are shown. Queries cover titles only. Individual skill licenses are unverified."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("atlas_staging", type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    try:
        staging = json.loads(args.atlas_staging.read_text(encoding="utf-8"))
        result = scan(args.catalog, args.sha256, args.revision, staging)
    except (ValueError, OSError, ImportError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()

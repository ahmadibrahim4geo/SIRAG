"""Manifest builder, split-integrity validator, and anti-inflation checks for SIRAG Benchmark."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUIRED_SOURCE_KEYS = (
    "source_id", "title", "url", "retrieval_date", "version",
    "license_code", "license_data", "license_weights",
    "permitted_use", "redistribution_allowed", "attribution",
    "document_hash", "domain", "language", "quality_notes",
    "split", "reviewer", "review_date",
)
VALID_TIERS = {"gold", "silver", "synthetic", "unrated"}
VALID_SPLITS = {"train", "dev", "regression", "holdout"}
VALID_STAGES = {"B0", "B1", "B2", "B3", "B4", "B5", "V4_STRATIFIED", "QUALITY_MAX_V2"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_json(obj) -> str:
    return sha256_bytes(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8"))


def assign_family_split(case_family_id: str) -> str:
    """Deterministic family-level split BEFORE generation/mutation (prevents cross-split leakage)."""
    digest = hashlib.sha256(case_family_id.encode("utf-8")).digest()
    bucket = int.from_bytes(digest[:4], "big") % 100
    if bucket < 70:
        return "train"
    if bucket < 85:
        return "dev"
    if bucket < 95:
        return "regression"
    return "holdout"


def validate_source_record(src: dict):
    missing = [k for k in REQUIRED_SOURCE_KEYS if k not in src]
    if missing:
        raise ValueError(f"Source record missing required fields: {missing}")


def verify_manifest_integrity(manifest: dict, cases: list[dict] | None = None) -> dict:
    """Validate §8/§10/§13.3 manifest integrity: no Gold/Silver overlap, no family leakage, honest Gold rules."""
    stage = manifest.get("benchmark_stage")
    if stage is None and manifest.get("dataset_tier") == "SILVER_AND_HOLDOUT_UNADJUDICATED":
        stage = "V4_STRATIFIED"
    if stage not in VALID_STAGES:
        raise ValueError("Invalid benchmark_stage")
    for src in manifest.get("sources", []):
        validate_source_record(src)

    issues = []
    if cases:
        seen_ids = set()
        family_splits: dict[str, set[str]] = {}
        gold_hashes = set()
        silver_hashes = set()
        for row in cases:
            cid = row.get("case_id")
            if not cid or cid in seen_ids:
                issues.append(f"Duplicate or empty case_id: {cid}")
            seen_ids.add(cid)
            tier = row.get("tier")
            split = row.get("split")
            if tier not in VALID_TIERS or split not in VALID_SPLITS:
                issues.append(f"Invalid tier/split on {cid}: {tier}/{split}")
            if tier == "gold" and not row.get("reviewer_ids"):
                issues.append(f"Gold case {cid} lacks verified human reviewer_ids")
            if tier == "gold" and row.get("review_status") in ("UNREVIEWED", "AUTOMATED_CONSENSUS", None):
                issues.append(f"Gold case {cid} has invalid review_status={row.get('review_status')}")
            fam = row.get("case_family_id") or row.get("family_id")
            family_splits.setdefault(fam, set()).add(split)
            h = row.get("content_hash")
            if tier == "gold" and h:
                gold_hashes.add(h)
            elif tier == "silver" and h:
                silver_hashes.add(h)

        leaks = {fam: sorted(sp) for fam, sp in family_splits.items() if len(sp) > 1}
        if leaks:
            issues.append(f"Cross-split family leakage detected: {list(leaks.items())[:5]}")
        overlap = gold_hashes & silver_hashes
        if overlap:
            issues.append(f"Gold/Silver contamination overlap count={len(overlap)}")

    unique_count = manifest.get("unique_case_count")
    if unique_count is None and stage == "V4_STRATIFIED":
        unique_count = int(manifest.get("silver_count", 0)) + int(manifest.get("holdout_count", 0))
    return {
        "status": "PASS" if not issues else "FAIL",
        "stage": stage,
        "issues": issues,
        "unique_case_count": unique_count or 0,
        "gold_status": manifest.get("gold_status", "BLOCKED"),
    }


def load_manifest(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))

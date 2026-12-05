"""License quarantine, privacy masking, and security validators for GeoLex & Domain Packs (P1/G1/H1)."""
import csv
import io
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUARANTINED_SOURCES = {"gadm", "wdpa", "iucn", "iucn-redlist", "unwto", "agrovoc", "tashkeela"}
CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
SENSITIVE_COORD_TYPES = {"patient_home", "protected_heritage", "private_well", "private_sample"}
HERITAGE_REVIEW_TYPE = re.compile(
    r"(?:^|[.\s,-])(?:archaeological|tombs?|temples?|burial|cemeteries|cemetery|necropolis|sanctuary|graves?)(?:$|[.\s,-])",
    re.IGNORECASE,
)


def sanitize_csv_cell(value: str | None) -> str:
    """Prevent CSV/spreadsheet formula injection by escaping formula-starting cells."""
    s = "" if value is None else str(value)
    if s and s[0] in CSV_FORMULA_PREFIXES:
        return "'" + s
    return s


def safe_csv_rows(headers: list[str], rows: list[list]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([sanitize_csv_cell(h) for h in headers])
    for row in rows:
        writer.writerow([sanitize_csv_cell(c) for c in row])
    return buf.getvalue()


def check_license_gate(record: dict) -> tuple[bool, str]:
    """Ensure no quarantined source or unverified/prohibited license enters distributable approved output."""
    lic = record.get("license_status")
    rel = record.get("release_status")
    sources = record.get("sources") or ([] if not record.get("source_id") else [{"source_id": record["source_id"], "license_status": lic}])
    src_ids = {str(s.get("source_id", "")).lower() for s in sources}
    hit_q = src_ids & QUARANTINED_SOURCES
    if hit_q and rel != "quarantined":
        return False, f"Quarantined source(s) {sorted(hit_q)} cannot enter release_status={rel}"
    if rel in ("approved", "approved_for_suggestion") and lic in ("unknown", "prohibited", None):
        return False, f"License status '{lic}' blocks release_status='{rel}'"
    return True, "OK"


def enforce_privacy_gate(record: dict) -> dict:
    """Block/mask individual medical coordinates, loot-vulnerable heritage coordinates, and private logs."""
    sensitivity = str(record.get("sensitivity") or record.get("privacy") or "public")
    ftype = str(record.get("feature_type") or record.get("entity_type") or "").lower()
    if sensitivity == "restricted_medical" or ftype == "patient_home":
        if record.get("lat") is not None or record.get("lon") is not None:
            raise ValueError("H-A01 Privacy Violation: Individual patient coordinates are strictly forbidden.")
    if sensitivity == "protected_heritage" or ftype == "protected_heritage":
        if record.get("lat") is not None or record.get("lon") is not None:
            out = dict(record)
            out["lat"] = None
            out["lon"] = None
            out["coordinate_precision"] = "MASKED_PROTECTED_HERITAGE"
            return out
    if sensitivity == "private" and record.get("publish_to_bundle") is True:
        raise ValueError("G-A21 Privacy Violation: Private borehole/thesis records cannot be published.")
    return record


def apply_gazetteer_publication_policy(record: dict, source_types: str = "") -> dict:
    """Withhold coordinates of heritage types pending a record-level public-safety review."""
    if "pleiades" in record.get("source_ids", []) and HERITAGE_REVIEW_TYPE.search(
        f"{record.get('feature_type', '')} {source_types}"
    ):
        record = {**record, "sensitivity": "protected_heritage", "heritage_review": "PENDING"}
    return enforce_privacy_gate(record)


def validate_safe_relative_path(raw_path: str, base_dir: Path) -> Path:
    """Prevent path traversal and zip-slip on imports/exports."""
    if not isinstance(raw_path, str) or not raw_path.strip() or "\0" in raw_path:
        raise ValueError("Invalid empty or null-byte path")
    if re.match(r"^[A-Za-z]:", raw_path) or raw_path.startswith(("/", "\\")):
        raise ValueError("Absolute path rejected")
    candidate = (base_dir / raw_path).resolve()
    base_resolved = base_dir.resolve()
    if not candidate.is_relative_to(base_resolved):
        raise ValueError(f"Path traversal blocked: {raw_path}")
    return candidate


def validate_record_against_contract(record: dict, contract_name: str) -> list[str]:
    """Deterministic structural validator matching core/contracts/*.schema.json even when jsonschema is optional."""
    schema_path = ROOT / "core" / "contracts" / contract_name
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    for req in schema.get("required", []):
        if req not in record:
            errors.append(f"Missing required field '{req}'")
    props = schema.get("properties", {})
    for key, spec in props.items():
        if key not in record:
            continue
        val = record[key]
        if "enum" in spec and val not in spec["enum"]:
            errors.append(f"Field '{key}'={val!r} not in {spec['enum']}")
        if "pattern" in spec and isinstance(val, str) and not re.match(spec["pattern"], val):
            errors.append(f"Field '{key}'={val!r} failed pattern {spec['pattern']}")
    if contract_name == "geolex-concept.schema.json":
        ok, msg = check_license_gate(record)
        if not ok:
            errors.append(msg)
    return errors

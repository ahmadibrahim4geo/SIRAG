"""Pure-stdlib JSON Schema (Draft 2020-12 subset) validator & canonical SHA-256 helper for ALKP."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from . import ALKP_DIR

SCHEMAS_DIR = ALKP_DIR / "schemas"


def canonical_content_sha256(record: dict[str, Any]) -> str:
    """Compute canonical SHA-256 over a record excluding `content_sha256` itself."""
    payload = {k: v for k, v in record.items() if k != "content_sha256"}
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def load_schema(name: str) -> dict[str, Any]:
    path = SCHEMAS_DIR / f"{name}.schema.json"
    if not path.is_file():
        raise FileNotFoundError(f"Missing ALKP schema: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _check_type(val: Any, expected: str | list[str]) -> bool:
    if isinstance(expected, list):
        return any(_check_type(val, t) for t in expected)
    if expected == "object":
        return isinstance(val, dict)
    if expected == "array":
        return isinstance(val, list)
    if expected == "string":
        return isinstance(val, str)
    if expected == "integer":
        return isinstance(val, int) and not isinstance(val, bool)
    if expected == "number":
        return isinstance(val, (int, float)) and not isinstance(val, bool)
    if expected == "boolean":
        return isinstance(val, bool)
    if expected == "null":
        return val is None
    return True


def validate_against_schema(data: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    """Validate JSON object against the Draft 2020-12 subset used in ALKP schemas."""
    errors: list[str] = []
    if "type" in schema and not _check_type(data, schema["type"]):
        errors.append(f"{path}: expected type {schema['type']}, got {type(data).__name__}")
        return errors
    if "const" in schema and data != schema["const"]:
        errors.append(f"{path}: expected const {schema['const']!r}, got {data!r}")
    if "enum" in schema and data not in schema["enum"]:
        errors.append(f"{path}: value {data!r} not in enum {schema['enum']!r}")
    if isinstance(data, str):
        if "minLength" in schema and len(data) < schema["minLength"]:
            errors.append(f"{path}: length {len(data)} < minLength {schema['minLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], data):
            errors.append(f"{path}: value {data!r} fails pattern {schema['pattern']}")
    if isinstance(data, (int, float)) and not isinstance(data, bool):
        if "minimum" in schema and data < schema["minimum"]:
            errors.append(f"{path}: value {data} < minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errors.append(f"{path}: value {data} > maximum {schema['maximum']}")
    if isinstance(data, list):
        if "minItems" in schema and len(data) < schema["minItems"]:
            errors.append(f"{path}: len {len(data)} < minItems {schema['minItems']}")
        if "items" in schema:
            for idx, item in enumerate(data):
                errors.extend(validate_against_schema(item, schema["items"], f"{path}[{idx}]"))
    if isinstance(data, dict):
        for req in schema.get("required", []):
            if req not in data:
                errors.append(f"{path}: missing required key {req!r}")
        props = schema.get("properties", {})
        for k, sub in props.items():
            if k in data:
                errors.extend(validate_against_schema(data[k], sub, f"{path}.{k}"))
    return errors


def validate_rule_record(rule: dict[str, Any], schema: dict[str, Any] | None = None) -> list[str]:
    schema = schema or load_schema("rule")
    errs = validate_against_schema(rule, schema)
    if "content_sha256" in rule:
        expected = canonical_content_sha256(rule)
        if rule["content_sha256"] != expected:
            errs.append(f"$.content_sha256: mismatch (expected {expected}, got {rule['content_sha256']})")
    return errs

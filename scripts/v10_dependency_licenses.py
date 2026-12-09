"""Read installed package license metadata without installing or granting rights."""
from importlib import metadata
import hashlib
import json
import re

def normalize_name(name):
    return re.sub(r"[-_.]+", "-", name).lower()

def short_metadata(value):
    if not value:
        return None
    value = str(value).strip()
    if len(value) > 160 or "\n" in value or "\r" in value:
        return {"sha256": hashlib.sha256(value.encode("utf-8")).hexdigest(),
                "kind": "long_metadata_not_reproduced"}
    return value

def inspect_distribution(name, lookup=metadata.distribution):
    try:
        dist = lookup(name)
    except metadata.PackageNotFoundError:
        return {"name": normalize_name(name), "status": "NOT_INSTALLED",
                "redistribution_authorized": False}
    m = dist.metadata
    expression = short_metadata(m.get("License-Expression"))
    declared = short_metadata(m.get("License"))
    classifiers = sorted(set(v for v in (m.get_all("Classifier") or [])
                             if v.startswith("License ::")))
    license_files = sorted(set(str(v) for v in (m.get_all("License-File") or [])))
    return {
        "name": normalize_name(name),
        "version": dist.version,
        "license_expression": expression,
        "license_metadata": declared,
        "license_classifiers": classifiers,
        "declared_license_files": license_files,
        "status": "DECLARED_METADATA_REVIEW_REQUIRED" if any(
            (expression, declared, classifiers, license_files)) else "UNKNOWN",
        "redistribution_authorized": False,
    }

def inventory(names, lookup=metadata.distribution):
    normalized = [normalize_name(n) for n in names]
    if len(set(normalized)) != len(normalized):
        raise ValueError("duplicate distribution name")
    return [inspect_distribution(name, lookup) for name in sorted(normalized)]

if __name__ == "__main__":
    import sys
    print(json.dumps(inventory(sys.argv[1:]), ensure_ascii=True, sort_keys=True))

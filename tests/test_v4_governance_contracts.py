import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.geolex.governance import (
    check_license_gate,
    enforce_privacy_gate,
    safe_csv_rows,
    sanitize_csv_cell,
    validate_record_against_contract,
    validate_safe_relative_path,
)


class TestV4GovernanceAndContracts(unittest.TestCase):
    def test_contract_schemas_parse_and_manifest_quarantines_restricted(self):
        manifest = json.loads((ROOT / "libraries/data-source-registry/sources_manifest.json").read_text(encoding="utf-8"))
        by_id = {s["source_id"]: s for s in manifest["sources"]}
        for q in ("gadm", "wdpa", "iucn-redlist", "unwto", "agrovoc"):
            self.assertEqual(by_id[q]["disposition"], "BLOCKED")
            self.assertFalse(by_id[q]["commercial_allowed"])
        for s in manifest["sources"]:
            errs = validate_record_against_contract(s, "source-manifest-entry.schema.json")
            self.assertEqual(errs, [], f"{s['source_id']} failed contract: {errs}")

    def test_license_gate_blocks_quarantined_and_unknown(self):
        bad_gadm = {
            "concept_id": "sirag:geolex:test-gadm",
            "schema_version": "2.0.0",
            "primary_domain": "political_electoral_geography",
            "terms": {"en": {"preferred": "Admin Unit"}, "ar": {"preferred": "وحدة إدارية", "term_status": "proposed"}},
            "definitions": {"ar": {"text": "وحدة", "authorship": "original_draft"}},
            "sources": [{"source_id": "gadm", "verification_status": "disputed", "license_status": "prohibited"}],
            "review": {"scientific": "pending", "linguistic": "pending", "diacritization": "pending", "license": "rejected"},
            "license_status": "prohibited",
            "release_status": "approved",
        }
        ok, _ = check_license_gate(bad_gadm)
        self.assertFalse(ok)
        self.assertTrue(validate_record_against_contract(bad_gadm, "geolex-concept.schema.json"))

    def test_privacy_gates_medical_heritage_and_csv_injection(self):
        with self.assertRaises(ValueError):
            enforce_privacy_gate({"place_id": "MED-1", "sensitivity": "restricted_medical", "lat": 30.05, "lon": 31.23})
        masked = enforce_privacy_gate({"place_id": "HER-1", "sensitivity": "protected_heritage", "lat": 25.7, "lon": 32.6})
        self.assertIsNone(masked["lat"])
        self.assertIsNone(masked["lon"])
        self.assertEqual(masked["coordinate_precision"], "MASKED_PROTECTED_HERITAGE")

        self.assertEqual(sanitize_csv_cell("=CMD|' /C calc'!A0"), "'=CMD|' /C calc'!A0")
        csv_text = safe_csv_rows(["id", "note"], [["1", "+SUM(A1:A2)"]])
        self.assertIn("'+SUM(A1:A2)", csv_text)

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                validate_safe_relative_path("../../etc/passwd", Path(tmp))


if __name__ == "__main__":
    unittest.main()

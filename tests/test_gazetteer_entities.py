"""Tests for P5/G4/H4 Gazetteer Expansion (15,000+), Geoscience Entities & Resolver."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.entity_resolver import resolve_entity
from scripts.geolex.governance import apply_gazetteer_publication_policy, validate_record_against_contract


class TestGazetteerAndGeoscienceResolver(unittest.TestCase):
    def test_gazetteer_15000_plus_and_no_fabricated_vocalization(self):
        gaz = json.loads((ROOT / "knowledge/arabic/diacritization/geographical_names/gazetteer.json").read_text(encoding="utf-8"))
        entries = gaz["entries"]
        self.assertGreaterEqual(len(entries), 15000)
        unvoc_set = {e["unvocalized"] for e in entries}
        self.assertNotIn("قرقشندة", unvoc_set)

        # Sample schema validation across first, middle, and historical entries
        sample = entries[:35] + entries[5000:5015] + [e for e in entries if e["country_code"] == "HG"][:15]
        for rec in sample:
            self.assertEqual(validate_record_against_contract(rec, "gazetteer-entity.schema.json"), [])
            if "geonames" in rec["source_ids"] or "pleiades" in rec["source_ids"]:
                self.assertEqual(rec["review_status"], "SOURCE_IMPORTED")
                self.assertIsNone(rec["vocalized"])

        # Heritage coordinate masking verified (H-A15)
        her = next(e for e in entries if e["sensitivity"] == "protected_heritage")
        self.assertIsNone(her["lat"])
        self.assertIsNone(her["lon"])
        self.assertEqual(her["coordinate_precision"], "MASKED_PROTECTED_HERITAGE")
        pending = [e for e in entries if e.get("heritage_review") == "PENDING"]
        self.assertGreaterEqual(len(pending), 50)
        self.assertTrue(all(e["lat"] is None and e["lon"] is None for e in pending))
        for entry in entries:
            self.assertEqual(apply_gazetteer_publication_policy(entry), entry)

    def test_geoscience_entities_separated_from_gazetteer(self):
        geo_path = ROOT / "knowledge/geoscience/geoscience_entities.jsonl"
        self.assertTrue(geo_path.exists())
        count = 0
        types = set()
        names = set()
        with geo_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                rec = json.loads(line)
                if count < 50:
                    self.assertEqual(validate_record_against_contract(rec, "geoscience-entity.schema.json"), [])
                count += 1
                types.add(rec["entity_type"])
                names.add(rec["name_original"])
        self.assertGreaterEqual(count, 4000)
        self.assertIn("geochronologic_unit", types)
        self.assertIn("named_geologic_unit", types)
        self.assertIn("Esna Shale", names)
        self.assertIn("Nubia Sandstone", names)
        self.assertIn("Dababiya GSSP Quarry", names)

    def test_contextual_disambiguation_and_abstention(self):
        # G-A04 separation: Esna Formation/Shale vs Esna city
        r_geo = resolve_entity("Esna Shale", text_context="Paleocene stratigraphy in Nile Valley")
        self.assertEqual(r_geo["status"], "RESOLVED")
        self.assertEqual(r_geo["registry"], "geoscience_entities")
        self.assertTrue(r_geo["g_a04_registry_separated"])

        r_city = resolve_entity("إسنا", context_type="place")
        self.assertEqual(r_city["status"], "RESOLVED")
        self.assertEqual(r_city["registry"], "gazetteer")
        self.assertEqual(r_city["entity"]["country_code"], "EG")

        # Ambiguous Tripoli (LY vs LB) and عمان (JO vs OM)
        r_trip_amb = resolve_entity("طرابلس", context_type="place")
        self.assertEqual(r_trip_amb["status"], "AMBIGUOUS_CANDIDATES")
        ccs = {c["country_code"] for c in r_trip_amb["candidates"]}
        self.assertTrue({"LY", "LB"}.issubset(ccs))

        r_trip_lb = resolve_entity("طرابلس", hint_country="LB")
        self.assertEqual(r_trip_lb["status"], "RESOLVED")
        self.assertEqual(r_trip_lb["entity"]["country_code"], "LB")

        r_amman_amb = resolve_entity("عمان", context_type="place")
        self.assertEqual(r_amman_amb["status"], "AMBIGUOUS_CANDIDATES")

        r_oman_voc = resolve_entity("عُمَان", context_type="place")
        self.assertEqual(r_oman_voc["status"], "RESOLVED")
        self.assertEqual(r_oman_voc["entity"]["country_code"], "OM")

        # Abstention on unfamiliar local name
        r_unk = resolve_entity("قرقشندة")
        self.assertEqual(r_unk["status"], "UNVERIFIED_ABSTAIN")

    def test_explicit_registry_country_and_placeholder(self):
        self.assertEqual(resolve_entity("Jurassic", context_type="place")["status"], "UNVERIFIED_ABSTAIN")
        self.assertEqual(resolve_entity("القاهرة", context_type="geoscience")["status"], "UNVERIFIED_ABSTAIN")
        self.assertEqual(resolve_entity("القاهرة", context_type="place", hint_country="FR")["status"], "UNVERIFIED_ABSTAIN")
        self.assertEqual(resolve_entity("Untitled", context_type="place")["status"], "UNVERIFIED_ABSTAIN")

    def test_same_country_homonyms_and_historical_year(self):
        candidates = [
            ({"sample"}, {"place_id": "older", "country_code": "HG", "valid_from": "-50", "valid_to": "10"}),
            ({"sample"}, {"place_id": "later", "country_code": "HG", "valid_from": "50", "valid_to": "150"}),
        ]
        with patch("scripts.geolex.entity_resolver._load_gazetteer", return_value=candidates):
            self.assertEqual(resolve_entity("sample", context_type="place")["candidate_count"], 2)
            result = resolve_entity("sample", context_type="place", target_year=75)
            self.assertEqual(result["entity"]["place_id"], "later")
            self.assertEqual(resolve_entity("sample", context_type="place", target_year=30)["status"], "UNVERIFIED_ABSTAIN")


if __name__ == "__main__":
    unittest.main()

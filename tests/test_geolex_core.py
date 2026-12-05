"""Verification suite for GeoLex core, 10 Domain Packs, 14 Geoscience Tracks, Importers & Latency."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.governance import check_license_gate, sanitize_csv_cell, validate_record_against_contract, validate_safe_relative_path
from scripts.geolex.importers import assert_allowed_url, parse_safe_xml
from scripts.geolex.lookup import benchmark_latency, load_domain_pack_lazy, lookup_geolex


class TestGeoLexCoreAndImporters(unittest.TestCase):
    def test_domain_packs_and_geoscience_tracks(self):
        reg = json.loads((ROOT / "knowledge/domains/domain-registry.json").read_text(encoding="utf-8"))
        self.assertEqual(reg["domain_packs_count"], 10)
        existing_skills = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir() and (p / "SKILL.md").is_file()}
        for i in range(1, 11):
            pack = load_domain_pack_lazy(f"DP-{i:02d}")
            self.assertEqual(validate_record_against_contract(pack, "domain-pack.schema.json"), [])
            for sk in pack["recommended_skills"]:
                self.assertIn(sk, existing_skills)

        tracks = json.loads((ROOT / "knowledge/geoscience/tracks.json").read_text(encoding="utf-8"))
        self.assertEqual(tracks["tracks_count"], 14)
        self.assertEqual(tracks["extended_total_target"], 7000)

    def test_geolex_coverage_uniqueness_and_honest_statuses(self):
        concepts_path = ROOT / "knowledge/geolex/concepts.jsonl"
        self.assertTrue(concepts_path.exists(), "concepts.jsonl must exist")
        ids = set()
        domains = set()
        tracks = set()
        packs = set()
        total = 0
        geology_count = 0
        with concepts_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                rec = json.loads(line)
                cid = rec["concept_id"]
                self.assertNotIn(cid, ids, f"Duplicate concept_id {cid}")
                ids.add(cid)
                total += 1
                domains.add(rec["primary_domain"])
                if rec["primary_domain"] == "geology_earth_sciences":
                    geology_count += 1
                if rec.get("geology_track"):
                    tracks.add(rec["geology_track"])
                if rec.get("domain_pack"):
                    packs.add(rec["domain_pack"])
                ok, msg = check_license_gate(rec)
                self.assertTrue(ok, msg)
                self.assertNotIn(rec["release_status"], ("quarantined",), "Quarantined record in main GeoLex")
                self.assertNotIn(rec["terms"]["ar"]["term_status"], ("human_reviewed_dual", "adjudicated"), "Unverified human promotion")

        self.assertGreaterEqual(total, 15000)
        self.assertGreaterEqual(geology_count, 2500)
        self.assertEqual(len(domains), 23)
        self.assertEqual(len(tracks), 14)
        self.assertEqual(len(packs), 10)

    def test_acronyms_disambiguation_and_lookup_latency(self):
        acro = json.loads((ROOT / "knowledge/geolex/acronyms.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(acro["acronym_count"], 100)
        keys = {e["acronym"] for e in acro["entries"]}
        for req in ("GCP", "SVM", "PC", "RS", "SRS", "LAS", "LAT", "SAR", "LOD", "SMR", "MAUP", "GSSP"):
            self.assertIn(req, keys)

        res_ar = lookup_geolex("التعرية", limit=5)
        self.assertGreaterEqual(res_ar["count"], 1)
        res_en = lookup_geolex("Spatial resolution", limit=5)
        self.assertGreaterEqual(res_en["count"], 1)
        perf = benchmark_latency(iterations=20)
        self.assertLessEqual(perf["p95_ms"], 200.0)

    def test_importer_security_and_license_isolation(self):
        with self.assertRaises(PermissionError):
            assert_allowed_url("https://geodata.ucdavis.edu/gadm/gadm4.1.zip", source_id="gadm")
        with self.assertRaises(PermissionError):
            assert_allowed_url("https://untrusted.example.com/data.json", source_id="unknown")
        with self.assertRaises(ValueError):
            assert_allowed_url("http://macrostrat.org/api/v2/defs/minerals", source_id="macrostrat")
        with self.assertRaises(ValueError):
            parse_safe_xml('<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><a/>')
        with self.assertRaises(ValueError):
            validate_safe_relative_path("../escape.txt", ROOT / "knowledge/geolex")
        self.assertEqual(sanitize_csv_cell("=CMD|calc"), "'=CMD|calc")


if __name__ == "__main__":
    unittest.main()

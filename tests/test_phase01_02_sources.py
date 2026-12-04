import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Phase01And02SourceTests(unittest.TestCase):
    def test_unified_source_registry_and_aliases(self):
        reg_path = ROOT / "knowledge" / "arabic-academic" / "sources" / "source-registry.json"
        data = json.loads(reg_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(data["total_sources"], 140)
        by_id = {s["source_id"]: s for s in data["sources"]}
        self.assertEqual(len(by_id), len(data["sources"]))
        self.assertIn("AR07", by_id)
        self.assertEqual(by_id["AR07"]["http_status"], 200)
        self.assertIn("XAR03", by_id["AR05"]["aliases"])
        self.assertIn("GRS-12", by_id["XGIS08"]["aliases"])
        books = [s for s in data["sources"] if s["access_level"] == "BOOK_METADATA_ONLY"]
        self.assertGreaterEqual(len(books), 40)

    def test_extraction_ledger_links_verified_sources_with_no_auto_apply(self):
        reg = json.loads(
            (ROOT / "knowledge" / "arabic-academic" / "sources" / "source-registry.json").read_text(encoding="utf-8")
        )
        known_ids = {s["source_id"] for s in reg["sources"]}
        ledger_lines = (
            (ROOT / "knowledge" / "arabic-academic" / "sources" / "extraction-ledger.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        )
        self.assertGreaterEqual(len(ledger_lines), 20)
        for line in ledger_lines:
            row = json.loads(line)
            self.assertIn(row["source_id"], known_ids)
            self.assertTrue(row["source_locator"])
            self.assertFalse(row["auto_apply"])
            self.assertTrue(row["counterexample_required"])

    def test_geospatial_sources_and_easi_ledger(self):
        geo = json.loads(
            (ROOT / "knowledge" / "geospatial-research" / "sources" / "geospatial-sources.json").read_text(encoding="utf-8")
        )
        self.assertGreaterEqual(geo["total_geospatial_sources"], 60)
        easi = json.loads(
            (ROOT / "integrations" / "external-skills" / "easi-evaluation-ledger.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(easi["priority_easi_decisions"]), 21)
        for row in easi["priority_easi_decisions"]:
            self.assertIn(row["decision"], {"ADAPT_IDEAS_ONLY", "REFERENCE_ONLY", "REJECT", "ADOPT_AS_OPTIONAL_DEP"})


if __name__ == "__main__":
    unittest.main()

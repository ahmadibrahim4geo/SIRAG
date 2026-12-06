# -*- coding: utf-8 -*-
"""Phase 03 tests: Unified GeoLex v2.0 concepts, UNESCO OFFICIAL_DIRECT attribution, exporters, and 19-facet master indexes."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.exporters import export_csv, export_jsonl, export_skos_jsonld, export_tbx
from scripts.geolex.lookup import lookup_geolex


class Phase03GeoLexAndIndexesTests(unittest.TestCase):
    def test_unesco_official_direct_and_provisional_distinction(self):
        res = lookup_geolex("Hydrogeology", limit=5, evidence_status="OFFICIAL_DIRECT")
        self.assertGreaterEqual(res["count"], 1)
        hit = next(r for r in res["results"] if r["concept_id"] == "sirag:geolex:hydrogeology")
        self.assertEqual(hit["terms"]["ar"]["preferred"], "علم المياه الجوفية")
        self.assertEqual(hit["terms"]["ar"]["term_status"], "source_imported")
        self.assertIn("concept11444", hit["exact_locator"])

        gw = lookup_geolex("Groundwater", limit=5, evidence_status="OFFICIAL_DIRECT")
        hit_gw = next(r for r in gw["results"] if r["concept_id"] == "sirag:geolex:groundwater")
        self.assertEqual(hit_gw["terms"]["ar"]["preferred"], "مياه جوفية")

        # Editorial v2 concepts must NEVER claim OFFICIAL_DIRECT
        cn = lookup_geolex("Curve number", limit=5)
        self.assertGreaterEqual(cn["count"], 1)
        cn_hit = next(r for r in cn["results"] if r["concept_id"] == "sirag:geolex:curve-number-cn")
        self.assertEqual(cn_hit["evidence_status"], "SIRAG_PREFERRED")
        self.assertIn("sirag:geolex:rational-runoff-c", cn_hit["relations"]["not_equivalent"])

    def test_exporters_jsonl_csv_tbx_skos_and_formula_safety(self):
        rec = {
            "concept_id": "sirag:geolex:test-exp",
            "primary_domain": "hydrology_water_resources",
            "subdomain": "hydraulics",
            "terms": {"en": {"preferred": "=FormulaTest"}, "ar": {"preferred": "اختبار", "term_status": "proposed"}},
            "evidence_status": "PROVISIONAL",
            "license_status": "redistributable",
            "release_status": "approved_for_suggestion",
            "sources": [{"source_id": "sirag-original", "locator": "test"}],
        }
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            self.assertEqual(export_jsonl([rec], d / "out.jsonl"), 1)
            self.assertEqual(export_csv([rec], d / "out.csv"), 1)
            csv_txt = (d / "out.csv").read_text(encoding="utf-8")
            self.assertIn("'=FormulaTest", csv_txt)

            self.assertEqual(export_tbx([rec], d / "out.tbx"), 1)
            root = ET.fromstring((d / "out.tbx").read_text(encoding="utf-8"))
            self.assertTrue(root.tag.endswith("tbx"))

            self.assertEqual(export_skos_jsonld([rec], d / "out.skos.jsonld"), 1)
            skos = json.loads((d / "out.skos.jsonld").read_text(encoding="utf-8"))
            self.assertEqual(skos["@graph"][0]["@type"], "skos:Concept")

    def test_master_indexes_and_r01_r60_sources(self):
        idx = json.loads((ROOT / "knowledge/indexes/master_indexes.json").read_text(encoding="utf-8"))
        facets = idx["facets"]
        required_facets = {
            "by_domain", "by_concept", "by_language", "by_research_method",
            "by_country_jurisdiction", "by_dataset", "by_engine", "by_workflow",
            "by_report_type", "by_evidence_level", "by_open_license_status",
            "by_benchmark_coverage", "by_acronym", "by_geographical_entity",
            "by_scientific_question", "by_major_research_field",
            "by_scientific_linguistic_error", "by_template_and_report",
            "by_source_with_update_date",
        }
        self.assertTrue(required_facets <= set(facets.keys()))
        v2_src = json.loads((ROOT / "libraries/data-source-registry/v2_sources_r01_r60.json").read_text(encoding="utf-8"))
        self.assertEqual(len(v2_src["sources"]), 60)
        self.assertGreaterEqual(len(v2_src["v1_geoai_candidates"]), 17)


if __name__ == "__main__":
    unittest.main()

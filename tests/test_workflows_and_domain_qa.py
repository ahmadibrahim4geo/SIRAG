"""Tests for P6/G6/H6: 34 Applied Workflows (GEO-W01..18, HG-W01..16), Engine Matrix & G-A/H-A QA Gates."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.domain_qa import (
    audit_domain_claims,
    circular_mean_deg,
    validate_laboratory_record,
    validate_map_cross_section_spec,
    validate_structural_observation,
)


class TestWorkflowsAndDomainQA(unittest.TestCase):
    def test_34_workflows_and_engine_capabilities(self):
        geo = json.loads((ROOT / "knowledge/geoscience/workflows_geo_w01_18.json").read_text(encoding="utf-8"))
        hg = json.loads((ROOT / "knowledge/domains/workflows_hg_w01_16.json").read_text(encoding="utf-8"))
        self.assertEqual(geo["workflow_count"], 18)
        self.assertEqual(hg["workflow_count"], 16)
        self.assertEqual(len(geo["workflows"]) + len(hg["workflows"]), 34)
        for wf in geo["workflows"]:
            self.assertIn("verification_fixture", wf)
            self.assertGreaterEqual(len(wf["required_inputs"]), 1)
        for wf in hg["workflows"]:
            self.assertIn("verification_fixture", wf)
            self.assertGreaterEqual(len(wf["equation_ids"]), 1)

        caps = json.loads((ROOT / "reports/ENGINE_CAPABILITIES.json").read_text(encoding="utf-8"))
        self.assertIn("cli_engines", caps)
        self.assertIn("microsoft_word_com", caps["cli_engines"])

    def test_geoscience_qa_gates(self):
        # G-A09: circular mean of 359 deg and 1 deg near 0, NEVER 180
        mean = circular_mean_deg([359.0, 1.0])
        self.assertTrue(mean < 1e-3 or abs(mean - 360.0) < 1e-3)

        # G-A08: abstain when strike/dip convention unknown
        s_abstain = validate_structural_observation(90.0, 30.0, convention=None)
        self.assertEqual(s_abstain["status"], "ABSTAIN_CONVENTION_REQUIRED")
        s_ok = validate_structural_observation(90.0, 30.0, convention="RHR")
        self.assertEqual(s_ok["dip_direction_deg"], 180.0)

        # G-A11, G-A12, G-A13 lab guards
        lab = validate_laboratory_record("<0.05", "ppm", "XRD", lod=0.05)
        self.assertTrue(lab["censored_below_lod"])
        self.assertFalse(lab["numeric_substitute_allowed"])
        self.assertIn("mineral phases", lab["phase_vs_element_note"])

        # G-A16, G-A17, G-A26, G-A27, H-A12 map & cross-section QA
        bad_spec = validate_map_cross_section_spec({
            "kind": "cross_section",
            "has_dem": True,
            "vertical_datum": "LAT",
            "merged_with_datum": "MSL",
            "request_type": "structural_foundation_safety",
        })
        self.assertFalse(bad_spec["valid"])
        gates = {i["gate"] for i in bad_spec["issues"]}
        self.assertTrue({"G-A17", "G-A16", "H-A12", "G-A26", "G-A27"}.issubset(gates))

    def test_claim_and_methodological_traps(self):
        self.assertEqual(audit_domain_claims("المناخ هو السبب الحتمي لتخلف الإقليم")[0]["gate_id"], "H-A22")
        self.assertEqual(audit_domain_claims("Environmental determinism explains regional development")[0]["gate_id"], "H-A22")
        self.assertEqual(audit_domain_claims("This reflects an ecological fallacy across tracts")[0]["gate_id"], "H-A03")
        self.assertEqual(audit_domain_claims("استخرجت المعالم الخطية وهي صدوع مؤكدة في الميدان.")[0]["gate_id"], "G-A01")
        self.assertEqual(audit_domain_claims("LST satellite surface temp equals pedestrian air temperature.")[0]["gate_id"], "H-A18")
        self.assertEqual(audit_domain_claims("GBIF presence-only points show true abundance and absence proven.")[0]["gate_id"], "H-A14")
        self.assertEqual(audit_domain_claims("OurAirports replaces official AIRAC certification.")[0]["gate_id"], "H-A20")
        self.assertEqual(audit_domain_claims("Band ratio anomaly shows proven reserve.")[0]["gate_id"], "G-A14")


if __name__ == "__main__":
    unittest.main()

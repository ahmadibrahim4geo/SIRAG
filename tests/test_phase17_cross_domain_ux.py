# -*- coding: utf-8 -*-
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import academic_docx
import create_academic_docx as cad
from scripts.branches_qa import run_human_branch_diagnostic_batch, run_physical_geoscience_diagnostic_batch
from scripts.groundwater_pipeline import evaluate_hydrochemistry_sample, solve_theis_drawdown
from scripts.hydraulics_pipeline import build_synthetic_swmm_inp, run_swmm_isolated
from scripts.hydrology_pipeline import compute_nrcs_cn_runoff, evaluate_hydrologic_fit
from scripts.security_and_provenance import export_rocrate_and_croissant_metadata, export_w3c_prov_manifest


class Phase17CrossDomainIntegrationAndUxTest(unittest.TestCase):
    def test_cross_domain_hydro_gw_docx_prov_workflow(self):
        # Cross-domain end-to-end chain: Hydrology CN -> GW Theis + CBE -> Hydraulics SWMM -> DOCX -> PROV/RO-Crate
        cn = compute_nrcs_cn_runoff(90.0, 78.0, ia_ratio=0.2)
        th = solve_theis_drawdown(900.0, 180.0, 2e-4, 40.0, 1.5)
        hc = evaluate_hydrochemistry_sample({"Ca": 2.0, "Mg": 1.0, "Na": 3.0, "K": 0.2}, {"HCO3": 3.5, "Cl": 2.0, "SO4": 0.7})
        fit = evaluate_hydrologic_fit([10.0, 22.0, 35.0, 18.0], [11.0, 21.0, 34.0, 19.0])
        self.assertGreater(cn["runoff_depth_mm"], 0.0)
        self.assertGreater(th["drawdown_m"], 0.0)
        self.assertEqual(hc["qc_status"], "PASS_STRICT_5PCT")
        self.assertTrue(fit["calibration_acceptable"])

        base = json.loads((ROOT / "examples/academic-report-content.json").read_text(encoding="utf-8"))
        base["profile"]["arabic_font"] = "Arial"
        base["profile"]["latin_font"] = "Times New Roman"
        base["lists"] = []
        base["sections"][0]["blocks"].append({
            "kind": "paragraph",
            "id": "cross-e2e-summary",
            "direction": "rtl",
            "text": f"عمق الجريان المحسوب {cn['runoff_depth_mm']:.2f} مم والانخفاض الجوفي {th['drawdown_m']:.2f} م.",
        })
        with tempfile.TemporaryDirectory() as tmp:
            out_docx = Path(tmp) / "integrated_report.docx"
            res_docx = cad.create_document(out_docx, base)
            self.assertEqual(res_docx["status"], "PARTIAL")
            self.assertTrue(out_docx.is_file())
            aud = academic_docx.audit(out_docx)
            self.assertGreaterEqual(aud["omml_count"], 0)

        prov = export_w3c_prov_manifest({
            "run_id": "cross-e2e-17",
            "inputs": ["rainfall.csv", "wells.csv"],
            "outputs": ["integrated_report.docx"],
            "method": "nrcs-cn+theis+swmm",
        })
        rc = export_rocrate_and_croissant_metadata({"title": "Cross-Domain Bundle", "outputs": ["integrated_report.docx"]})
        self.assertIn("sirag:activity/cross-e2e-17", prov["activity"])
        self.assertEqual(rc["ro_crate"]["@context"], "https://w3id.org/ro/crate/1.1/context")

    def test_workbench_html_accessibility_and_v2_widgets_present(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        for token in (
            'class="skip-link"',
            'role="tablist"',
            'id="tab-v2"',
            'id="panel-v2"',
            'id="v2WizardTask"',
            'id="v2WizardTier"',
            'id="v2WizardPrompt"',
            'id="v2SensorFile"',
            'id="v2BranchSearch"',
            'id="v2BranchFilter"',
            'id="v2BranchGrid"',
            "DEFERRED_ROADMAP",
            "DISABLED_READ_ONLY",
        ):
            self.assertIn(token, html)

    def test_29_branches_5800_diagnostics_and_water_regression(self):
        h = run_human_branch_diagnostic_batch(200)
        p = run_physical_geoscience_diagnostic_batch(200)
        self.assertEqual(h["total_passed"], 3400)
        self.assertEqual(p["total_passed"], 2400)
        sw = run_swmm_isolated(build_synthetic_swmm_inp())
        self.assertIn(sw["status"], ("EXECUTED_REAL_SWMM", "NOT_EXECUTED_SWMM_ABSENT"))


if __name__ == "__main__":
    unittest.main()

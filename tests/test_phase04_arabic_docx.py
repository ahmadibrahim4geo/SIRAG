# -*- coding: utf-8 -*-
"""Phase 04 tests: Abjad normalization & mismatch detection, OMML Word equations, and independent evaluation harness."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import academic_docx
import academic_index_validator as aiv
import arabic_independent_eval as aie
import arabic_proofread
import create_academic_docx as cad

WORD_EXE = Path(r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE")


class Phase04ArabicDocxTests(unittest.TestCase):
    def test_abjad_word_zwnj_and_strict_vs_variant_policy(self):
        self.assertEqual(aiv.normalize("\u200cأ"), "أ")
        ledger = {
            "docx_sha256": "d1",
            "pdf_sha256": "p1",
            "page_count": 3,
            "independent_observation": True,
            "targets": [{"id": "toc", "number": "1", "physical_page": 2, "printed_page": "أ"}],
            "expected": [{"index": "contents", "id": "toc"}],
            "observed": [{"index": "contents", "id": "toc", "number": "1", "physical_page": 2, "printed_page": "ا"}],
        }
        strict = aiv.audit(ledger, "d1", "p1", 3, abjad_policy="strict_hamza")
        self.assertEqual(strict["status"], "FAIL")
        self.assertEqual(strict["issues"][0]["code"], "ABJAD_ALIF_VARIANT_MISMATCH")

        accepted = aiv.audit(ledger, "d1", "p1", 3, abjad_policy="alif_variant_accepted")
        self.assertEqual(accepted["status"], "PASS_SUPPLIED_EVIDENCE_ONLY")

    def test_omml_equation_creation_protection_and_optional_word_render(self):
        base = json.loads((ROOT / "examples/academic-report-content.json").read_text(encoding="utf-8"))
        base["profile"]["arabic_font"] = "Arial"
        base["profile"]["latin_font"] = "Times New Roman"
        base["lists"] = []
        base["sections"][0]["blocks"].append({
            "kind": "equation",
            "id": "eq1",
            "omml": True,
            "direction": "ltr",
            "text": "Q = 0.278 * C * i * A",
            "caption": "Rational peak discharge equation",
            "source": "SIRAG Hydrology Reference",
        })
        with tempfile.TemporaryDirectory() as td:
            out_docx = Path(td) / "omml_test.docx"
            res = cad.create_document(out_docx, base)
            self.assertEqual(res["status"], "PARTIAL")
            aud = academic_docx.audit(out_docx)
            self.assertGreaterEqual(aud["omml_count"], 1)
            scan = arabic_proofread.scan_docx(out_docx, ["spelling", "grammar"])
            self.assertGreaterEqual(len(scan["paragraphs_excluded"]), 1)

            if WORD_EXE.is_file() and os.getenv("SIRAG_VALIDATION_DEFER_WORD_COM") != "1":
                import pymupdf
                out_pdf = Path(td) / "omml_test.pdf"
                ps = f"$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0; $d = $w.Documents.Open('{out_docx}', $false, $true); $d.ExportAsFixedFormat('{out_pdf}', 17); $d.Close(0); $w.Quit()"
                subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=45)
                with pymupdf.open(out_pdf) as pdf:
                    full = "\n".join(pg.get_text("text") for pg in pdf)
                    self.assertIn("0.278", full)

    def test_independent_arabic_evaluation_harness_requires_consent_and_anonymizes(self):
        anon = aie.anonymize_manuscript_record({"text": "تواصل: user@example.org حول التوزيع", "consent_recorded": True})
        self.assertNotIn("user@example.org", anon["text"])
        self.assertTrue(anon["author_copyright_preserved"])

        with self.assertRaises(ValueError):
            aie.evaluate_before_after([{"consent_recorded": False, "gold_errors": [], "predicted_edits": []}])

        metrics = aie.evaluate_before_after([{
            "consent_recorded": True,
            "gold_errors": [{"start": 0, "end": 3, "category": "spelling"}],
            "predicted_edits": [{"start": 0, "end": 3, "category": "spelling"}],
            "protected_spans": [{"start": 10, "end": 15}],
        }])
        self.assertEqual(metrics["precision"], 1.0)
        self.assertEqual(metrics["recall"], 1.0)
        self.assertEqual(metrics["f0_5"], 1.0)
        self.assertEqual(metrics["protected_span_violations"], 0)
        self.assertIn("DEFERRED_ROADMAP", metrics["certification_status"])


if __name__ == "__main__":
    unittest.main()

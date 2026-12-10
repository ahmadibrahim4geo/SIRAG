"""SIRAG P13 G9 — Cross-module Quranic span protection test.

Verifies that a Quranic verse enclosed in ﴿...﴾ is never modified across:
  1. DIA (diacritization ADD / REMOVE / REVIEW)
  2. Arabic proofreader (detect)
  3. ACR document engine (analyze_docx + propose_from_analysis -> KEEP only, 0 edits)
  4. Translation protected-span parity audit
  5. DOCX round-trip preservation
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import arabic_proofread  # type: ignore
import acr_document_engine  # type: ignore
from diacritization.operations import run_dia_operation  # type: ignore
from translation.claim_and_numbers import audit_pair_deterministic  # type: ignore

VERSE = "﴿وَجَعَلْنَا مِنَ الْمَاءِ كُلَّ شَيْءٍ حَيٍّ﴾"
SAMPLE_TEXT = f"تؤكد الدراسة أهمية المياه الجوفية، مصداقًا لقوله تعالى {VERSE} (الأنبياء: 30)، وقد تم القيام بإجراء عملية تحليل البيانات."


class TestP13G9QuranProtection(unittest.TestCase):
    def test_dia_preserves_quranic_span(self):
        for op, mode in [("ADD", "D5"), ("REMOVE", "D0"), ("REVIEW", "D5")]:
            res = run_dia_operation(SAMPLE_TEXT, {"operation": op, "mode": mode})
            self.assertTrue(res["protected_spans_preserved"], f"DIA {op} violated protected span")
            if "output_text" in res:
                self.assertIn(VERSE, res["output_text"], f"DIA {op} altered Quranic verse")

    def test_proofreader_never_flags_inside_quranic_span(self):
        res = arabic_proofread.detect(SAMPLE_TEXT, ["spelling", "grammar", "punctuation", "style"])
        v_start = SAMPLE_TEXT.index(VERSE)
        v_end = v_start + len(VERSE)
        for issue in res["issues"]:
            overlaps = issue["start"] < v_end and issue["end"] > v_start
            self.assertFalse(overlaps, f"Proofreader flagged inside Quranic span: {issue}")

    def test_acr_never_proposes_edit_on_quranic_paragraph(self):
        with tempfile.TemporaryDirectory(prefix="sirag_g9_") as td:
            p = Path(td) / "quran_guard.docx"
            doc = Document()
            doc.add_paragraph(SAMPLE_TEXT)
            doc.save(p)
            analysis = acr_document_engine.analyze_docx(p)
            plan = acr_document_engine.propose_from_analysis(analysis)
            self.assertTrue(len(plan["proposals"]) >= 1)
            for prop in plan["proposals"]:
                self.assertEqual(prop["action"], "KEEP", f"ACR proposed non-KEEP on Quranic verse: {prop}")
                self.assertEqual(prop["proposed_text"], prop["original_snapshot"])

    def test_translation_parity_detects_missing_quranic_span(self):
        ok_issues = audit_pair_deterministic(
            f"قال تعالى {VERSE} في سورة الأنبياء.",
            f"As stated {VERSE} in Surah Al-Anbiya.",
            direction="ar->en",
        )
        bad_issues = audit_pair_deterministic(
            f"قال تعالى {VERSE} في سورة الأنبياء.",
            "As stated in Surah Al-Anbiya.",
            direction="ar->en",
        )
        ok_prot = [x for x in ok_issues if "PROTECT" in str(x).upper() or "QURAN" in str(x).upper()]
        bad_prot = [x for x in bad_issues if "PROTECT" in str(x).upper() or "QURAN" in str(x).upper()]
        self.assertEqual(len(ok_prot), 0, f"Unexpected protected violation: {ok_prot}")
        self.assertGreater(len(bad_prot), 0, f"Expected protected violation when Quranic verse dropped: {bad_issues}")

    def test_quran_reference_rejects_corrupted_hash_and_offline_fetch(self):
        import os
        from quran_reference import quran_reference as qr  # type: ignore

        with self.assertRaises(PermissionError):
            qr.fetch("tanzil_simple", allow_network=False)

        with tempfile.TemporaryDirectory(prefix="sirag_g9_cache_") as td:
            old_env = os.environ.get("SIRAG_CACHE_DIR")
            os.environ["SIRAG_CACHE_DIR"] = td
            try:
                sample = Path(td) / "sample_tanzil.txt"
                sample.write_text("1|1|بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ\n", encoding="utf-8")
                entry = qr.register("tanzil_simple", sample, "https://tanzil.net/download/")
                self.assertEqual(len(qr.load_tanzil()), 1)
                # Tamper with cached file and assert SHA-256 verification fails closed
                cached = qr.cache_dir() / entry["file"]
                cached.write_text("1|1|مُحَرَّف\n", encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    qr.load_tanzil()
            finally:
                if old_env is None:
                    os.environ.pop("SIRAG_CACHE_DIR", None)
                else:
                    os.environ["SIRAG_CACHE_DIR"] = old_env

    def test_quran_reference_refuses_in_repo_cache_and_bad_line_format(self):
        from quran_reference import quran_reference as qr  # type: ignore

        with self.assertRaises(RuntimeError):
            qr._assert_outside_repo(ROOT / "execution" / "illegal_quran.txt")

        with tempfile.TemporaryDirectory(prefix="sirag_g9_bad_") as td:
            bad = Path(td) / "corrupt.txt"
            bad.write_text("NOT_A_VALID_QURAN_LINE\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                qr.load_tanzil(bad)


if __name__ == "__main__":
    unittest.main()

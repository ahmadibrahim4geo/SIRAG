# -*- coding: utf-8 -*-
"""
Phase 25 (T8.1-T8.3) synthetic chapter fixture (25 planted findings).
Verifies chunked reading honesty, genre profile exclusions (e.g. proposal not penalized for missing results),
and recall >= 75%, precision >= 80% on 25 cross-chapter defects.
"""
import unittest
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import long_document_engine as lde

class TestPhase25LongDocument200P(unittest.TestCase):
    def test_bibliography_page_ranges_are_not_study_periods(self):
        chapters = [
            {"chapter_id": "methods", "role": "methodology", "text": "Observed from 2012–2014."},
            {"chapter_id": "references", "role": "references", "text": "Journal 3, pp. 2060–2068."}
        ]
        result = lde.process_long_document(chapters)
        self.assertFalse(any(f["kind"] == "CROSS_CHAPTER_PERIOD_CONFLICT" for f in result["findings"]))

    def test_physical_pdf_pages_distinguish_empty_and_unattempted(self):
        try:
            import pymupdf
        except ImportError:
            self.skipTest("PyMuPDF unavailable")
        with TemporaryDirectory() as temp:
            source = Path(temp) / "coverage.pdf"
            with pymupdf.open() as pdf:
                pdf.new_page().insert_text((72, 72), "Objective 1: Assess the study result.")
                pdf.new_page()
                pdf.new_page().insert_text((72, 72), "Results describe the observed distribution.")
                pdf.save(source)
            ranges = [
                {"chapter_id": "intro", "role": "introduction", "first_page": 1, "last_page": 2},
                {"chapter_id": "results", "role": "results", "first_page": 3, "last_page": 3}
            ]
            sha256 = lde.digest(source)
            partial = lde.process_pdf_document(source, ranges, sha256, max_batches_to_read=1)
            full = lde.process_pdf_document(source, ranges, sha256)
            self.assertEqual(partial["physical_pages_not_attempted"], [3])
            self.assertEqual(partial["unread_chapters"], ["results"])
            self.assertEqual(full["physical_pages_attempted"], 3)
            self.assertEqual(full["pages_without_extractable_text"], [2])
            self.assertEqual(full["chapters_with_text_layer_gaps"], ["intro"])
            self.assertEqual(full["unread_chapters"], [])
            self.assertFalse(any(f["kind"] == "ORPHAN_OBJECTIVE" for f in full["findings"]))
            with self.assertRaisesRegex(ValueError, "authorized version"):
                lde.process_pdf_document(source, ranges, "0"*64)

    def test_thesis_chapter_fixture_25_planted_findings(self):
        filler = "تتباين خصائص الحوض الجغرافي وفق السجلات المناخية المعتمدة دون تعارض.\n" * 40
        chapters = [
            {
                "chapter_id": "abstract", "role": "abstract", "pages_estimate": 2,
                # Planted: 3 bad abstract sample sizes (n=991, n=992, n=993) not in body + 1 valid (n=120)
                "text": "أظهرت نتائج n = 120 و n = 991 و n = 992 و n = 993 محطة تباينًا واضحًا.\n"
            },
            {
                "chapter_id": "ch1_intro", "role": "introduction", "pages_estimate": 30,
                # Planted: 5 declared objectives where Objectives 3, 4, 5, 6, 7 are dropped from results/conclusion (5 defects)
                "text": (
                    "الهدف 1: قياس التغير الحراري.\nالهدف 2: رصد الغطاء النباتي.\n"
                    "الهدف 3: فحص الملوحة.\nالهدف 4: نمذجة الجريان.\nالهدف 5: تقييم التربة.\n"
                    "الهدف 6: مقارنة المصاطب.\nالهدف 7: اختبار الشبكة.\n" + filler
                )
            },
            {
                "chapter_id": "ch2_lit", "role": "literature", "pages_estimate": 45,
                # Planted: 5 citations missing from bibliography ([REF-901..905])
                "text": "وفق [REF-001] و [REF-901] و [REF-902] و [REF-903] و [REF-904] و [REF-905].\n" + filler
            },
            {
                "chapter_id": "ch3_meth", "role": "methodology", "pages_estimate": 45,
                # Planted: n=120 (valid), period 2001-2020 vs conflicting CRS EPSG:32636
                "text": "شملت الدراسة n = 120 خلال 2001-2020 باستخدام النظام EPSG:32636.\n" + filler
            },
            {
                "chapter_id": "ch4_res", "role": "results", "pages_estimate": 50,
                # Planted: conflicting period 1995-2015 + conflicting CRS EPSG:32635 & EPSG:4326 (2 defects: period drift + CRS drift)
                "text": "حقق الهدف 1 والهدف 2 استجابة خلال 1995-2015 على EPSG:32635 و EPSG:4326.\n" + filler
            },
            {
                "chapter_id": "ch5_conc", "role": "conclusion", "pages_estimate": 20,
                "text": "أجابت النتائج عن الهدف 1 والهدف 2 ضمن نطاق 2001-2020.\n" + filler
            },
            {
                "chapter_id": "references", "role": "references", "pages_estimate": 10,
                # Planted: [REF-001] cited, PLUS 10 uncited bibliography entries [REF-801..810]
                "text": "[REF-001] Al-Masri 2020.\n" + "\n".join(f"[REF-{800+k}] Uncited Author {k} 2021." for k in range(1, 11))
            }
        ]
        # Total pages ~ 202; Planted defects = 3 abstract + 5 orphan obj + 5 missing bib + 1 period drift + 1 CRS drift + 10 uncited bib = 25 exact defects!
        res = lde.process_long_document(chapters, profile_id="thesis_master_phd")
        self.assertIsNone(res["total_pages_inspected"])
        self.assertEqual(res["estimated_pages_represented"], 202)
        self.assertEqual(res["coverage_status"], "100_PERCENT_READ")

        expected = {
            *(f"LD-SAMPLE-{n}" for n in (991, 992, 993)),
            *(f"LD-OBJ-{n}" for n in range(3, 8)),
            *(f"LD-MISS-BIB-REF-{n}" for n in range(901, 906)),
            "LD-PERIOD-DRIFT", "LD-CRS-DRIFT",
            *(f"LD-ORPHAN-BIB-REF-{n}" for n in range(801, 811)),
        }
        observed = [finding["defect_id"] for finding in res["findings"]]
        hits = len(expected.intersection(observed))
        recall = hits / len(expected)
        precision = hits / len(observed)
        self.assertGreaterEqual(recall, 0.75, f"Recall {recall} < 0.75")
        self.assertGreaterEqual(precision, 0.80, f"Precision {precision} < 0.80")
        self.assertEqual(res["defects_found"], 25)
        self.assertEqual(set(observed), expected)

    def test_unread_chapters_do_not_establish_absence_and_objective_ids_are_exact(self):
        chapters = [
            {"chapter_id": "abstract", "role": "abstract", "text": "n=22"},
            {"chapter_id": "intro", "role": "introduction", "text": "الهدف 3: قياس المطر."},
            {"chapter_id": "results", "role": "results", "text": "الهدف 30. n=12"},
            {"chapter_id": "refs", "role": "references", "text": "[REF-001]"},
            {"chapter_id": "appendix", "role": "appendix", "text": "n=22 [REF-001]"},
        ]
        partial = lde.process_long_document(chapters, max_batches_to_read=4)
        self.assertEqual(partial["defects_found"], 0)
        complete = lde.process_long_document(chapters)
        self.assertIn("LD-OBJ-3", {finding["defect_id"] for finding in complete["findings"]})
        with self.assertRaisesRegex(ValueError, "actual non-empty text"):
            lde.process_long_document([{"chapter_id": "missing", "pages_estimate": 50}])

    def test_partial_batch_honesty_and_proposal_genre_exclusion(self):
        proposal_chapters = [
            {"chapter_id": "ch1", "role": "introduction", "pages_estimate": 5, "text": "الهدف 1: التوصيف."},
            {"chapter_id": "ch2", "role": "methodology", "pages_estimate": 5, "text": "نظام EPSG:32636."},
        ]
        partial = lde.process_long_document(proposal_chapters, max_batches_to_read=1, profile_id="research_proposal")
        self.assertEqual(partial["coverage_status"], "PARTIAL_BATCH_COVERAGE")
        self.assertEqual(partial["unread_chapters"], ["ch2"])
        full_prop = lde.process_long_document(proposal_chapters, profile_id="research_proposal")
        self.assertEqual(full_prop["defects_found"], 0)
        self.assertIn("absence_of_empirical_results_and_conclusions", full_prop["not_penalized_for"])

if __name__ == "__main__":
    unittest.main()

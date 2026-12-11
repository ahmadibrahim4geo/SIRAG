"""SIRAG Phase 14 (P14.03, P14.05, P14.06, P14.07, P14.08, P14b) comprehensive Python test suite."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from docx import Document
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import acr_document_engine as acr  # type: ignore
import arabic_choropleth_win as acw  # type: ignore
import feedback_intake as fi  # type: ignore
import generate_docs_index as gdi  # type: ignore
import overclaim_lint as ol  # type: ignore
import research_production_gate as rpg  # type: ignore
import similarity_engine as sim  # type: ignore
import source_index_and_ocr as sio  # type: ignore
import status_v14 as sv14  # type: ignore
import unified_docx_review as udr  # type: ignore
import verify_compact_skill_gate as vcsg  # type: ignore

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


class P14AcrFullDecisionsTests(unittest.TestCase):
    def test_f03_all_acr_actions_positive_negative_and_appendix_separation(self):
        with tempfile.TemporaryDirectory(prefix="sirag-p14-acr-") as td:
            root = Path(td)
            src = root / "manuscript.docx"
            out = root / "manuscript_reduced.docx"
            doc = Document()
            doc.add_heading("الفصل الأول: المنهجية والنتائج", level=1)  # P-0000
            doc.add_paragraph("العدد الإجمالي الكلي للآبار بلغ 40 بئرًا وفق EPSG:32636.")  # P-0001 CONDENSE
            doc.add_paragraph("تم القيام بعملية تحليل البيانات بواسطة استخدام النموذج العددي عند 12.5 م/يوم.")  # P-0002 REPHRASE
            doc.add_paragraph("رُصدت النفاذية في الوادي.")  # P-0003 MERGE with P-0004
            doc.add_paragraph("بلغت النفاذية 14.2 م/يوم.")  # P-0004
            doc.add_paragraph("أولًا جمع العينات (18 عينة)؛ وثانيًا مقارنة الدراسات السابقة؛ وثالثًا التوصيات.")  # P-0005 SPLIT
            doc.add_paragraph("خلفية تاريخية موسعة عن تطور المساحة منذ القرن التاسع عشر.")  # P-0006 APPENDIX
            doc.add_paragraph("فقرة ستُنقل إلى نهاية الفصل مع حفظ الرقم 99.")  # P-0007 RELOCATE
            doc.add_paragraph("خاتمة الفصل المستقلة.")  # P-0008 target for RELOCATE & ADD_CROSS_REFERENCE
            doc.save(src)

            src_sha = acr.file_sha256(src)
            plan = {
                "input_sha256": src_sha,
                "proposals": [
                    {"issue_id": "I1", "unit_id": "P-0001", "action": "CONDENSE", "proposed_text": "إجمالي عدد الآبار بلغ 40 بئرًا وفق EPSG:32636."},
                    {"issue_id": "I2", "unit_id": "P-0002", "action": "REPHRASE", "proposed_text": "حُلّلت البيانات باستخدام النموذج العددي عند 12.5 م/يوم."},
                    {"issue_id": "I3", "unit_id": "P-0003", "action": "MERGE", "merge_with_unit_id": "P-0004", "proposed_text": "رُصدت النفاذية في الوادي وبلغت 14.2 م/يوم."},
                    {"issue_id": "I4", "unit_id": "P-0005", "action": "SPLIT", "proposed_parts": ["أولًا جمع العينات (18 عينة).", "ثانيًا مقارنة الدراسات السابقة.", "ثالثًا التوصيات."]},
                    {"issue_id": "I5", "unit_id": "P-0006", "action": "APPENDIX", "appendix_ref": "ملحق (أ)"},
                    {"issue_id": "I6", "unit_id": "P-0007", "action": "RELOCATE", "target_unit_id": "P-0008"},
                    {"issue_id": "I7", "unit_id": "P-0008", "action": "ADD_CROSS_REFERENCE", "cross_reference_text": "انظر ملحق (أ)"},
                    {"issue_id": "I8", "unit_id": "P-0008", "action": "ADD_SUPPORTED_CONTENT", "proposed_text": "ادعاء بلا مصدر", "evidence_refs": []},
                ],
            }
            res = acr.apply_approved_docx(src, out, plan, approved_issue_ids=["I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8"], expected_source_sha256=src_sha)
            self.assertEqual(res["status"], "APPLIED_COPY_ON_WRITE_VERIFIED")
            self.assertTrue(res["original_preserved"])
            self.assertEqual(set(res["applied_ids"]), {"I1", "I2", "I3", "I4", "I5", "I6", "I7"})
            self.assertTrue(any(s["issue_id"] == "I8" and "AUTHOR_INPUT_REQUIRED" in s["reason"] for s in res["skipped"]))
            self.assertGreater(res["word_counts"]["appendix_relocated_words"], 0)

            # Negative test: LOCAL_ONLY_SAFE blocks structural DELETE/MERGE on partial excerpt
            blocked = acr.apply_approved_docx(
                src, root / "blocked.docx",
                {"input_sha256": src_sha, "proposals": [{"issue_id": "B1", "unit_id": "P-0003", "action": "MERGE", "context_gate": "LOCAL_ONLY_SAFE", "proposed_text": "x"}]},
                approved_issue_ids=["B1"],
            )
            self.assertEqual(blocked["status"], "BLOCKED")
            self.assertIn("LOCAL_ONLY_SAFE", blocked["reason"])


class P14UnifiedDocxReviewTests(unittest.TestCase):
    def test_f04_annotated_full_copy_compound_clean_copy_and_idempotency(self):
        with tempfile.TemporaryDirectory(prefix="sirag-p14-udr-") as td:
            root = Path(td)
            src = root / "chapter.docx"
            ann = root / "chapter_annotated.docx"
            clean = root / "chapter_clean.docx"
            red_corr = root / "chapter_red_corrected.docx"

            doc = Document()
            doc.add_heading("المبحث الأول: المناخ", level=1)
            doc.add_paragraph("ومن الجدير بالإشارة في هذا الصدد أن المنطقة تتسم بإرتفاع درجات الحرارة بمقدار 1.8 °C.")
            doc.add_paragraph("فقرة علمية سليمة تمامًا تعرض قيمة 42 مم/سنة وفق EPSG:32636 (سالم، 2023).")
            doc.save(src)

            # 1. annotated-full-copy keeps original black + red #C00000 proposal below + real Word comment
            r_ann = udr.run_unified_review(
                src, mode="annotated-full-copy", target=ann,
                categories=["spelling", "padding", "redundancy"], write_approved=True,
            ) if False else udr.run_unified_review(
                src, mode="annotated-full-copy", target=ann,
                categories=["spelling", "padding", "redundancy"],
            )
            self.assertEqual(r_ann["mode"], "annotated-full-copy")
            self.assertTrue(r_ann["original_text_preserved"])
            self.assertEqual(r_ann["annotated_paragraphs_count"], 1)
            self.assertEqual(r_ann["annotations"][0]["original_locator"]["page_number_status"], "رقم الصفحة غير متحقق")

            with zipfile.ZipFile(ann) as zf:
                self.assertIn("word/comments.xml", zf.namelist())
                doc_xml = etree.fromstring(zf.read("word/document.xml"))
                red_colors = doc_xml.xpath(".//w:rPr/w:color[@w:val='C00000']", namespaces=NS)
                self.assertGreaterEqual(len(red_colors), 1)
                # Ensure proposals NEVER use Heading styles (TOC protection)
                headings = doc_xml.xpath(".//w:p[./w:pPr/w:pStyle[starts-with(@w:val,'Heading')]]", namespaces=NS)
                self.assertEqual(len(headings), 1)

            # Re-auditing annotated copy must NOT flag SIRAG proposal blocks (E14-17)
            re_audit = udr.run_unified_review(ann, mode="audit", categories=["spelling", "padding", "redundancy"])
            for f in re_audit["findings"]:
                self.assertFalse(udr.is_sirag_review_block_text(f["original"]))

            # 2. Compound multi-category single pass -> clean-revised-copy
            r_clean = udr.run_unified_review(
                src, mode="clean-revised-copy", target=clean,
                categories=["spelling", "padding", "redundancy"], approved=True,
            )
            self.assertEqual(r_clean["mode"], "clean-revised-copy")
            self.assertFalse(r_clean["contains_sirag_proposals"])
            self.assertGreaterEqual(r_clean["applied_count"], 2)
            self.assertIn("spelling", r_clean["category_evidence_summary"])
            self.assertIn("padding", r_clean["category_evidence_summary"])
            with zipfile.ZipFile(clean) as zf:
                txt_clean = "".join(etree.fromstring(zf.read("word/document.xml")).xpath(".//w:t/text()", namespaces=NS))
                self.assertIn("بارتفاع", txt_clean)
                self.assertNotIn("ومن الجدير بالإشارة", txt_clean)
                self.assertIn("1.8", txt_clean)

            # 3. red-corrected-copy applies #C00000 ONLY on corrected spans + comment
            r_red = udr.run_unified_review(
                src, mode="red-corrected-copy", target=red_corr,
                categories=["spelling"], approved=True,
            )
            self.assertEqual(r_red["deliverable_profile"], "red-corrected-copy")
            with zipfile.ZipFile(red_corr) as zf:
                self.assertIn("word/comments.xml", zf.namelist())


class P14SimilaritySourceOcrProductionFeedbackTests(unittest.TestCase):
    def test_f06_e14_09_10_17_21_pre_similarity_audit_card(self):
        # E14-21: cited manuscript WITHOUT corpus -> NOT_COMPUTABLE_NO_CORPUS, never 0%!
        paras = [
            {"paragraph_id": "P-0000", "section": "مقدمة", "text": "تشير الدراسات الهيدروجيولوجية إلى تراجع منسوب المياه الجوفية في الأحواض الجافة (أحمد، 2024)."},
            {"paragraph_id": "P-0001", "section": "الإطار النظري", "text": "كما ورد في النص الحرفي «تتأثر تغذية الخزان الجوفي بمعدلات التبخر السطحي والتسرب العميق» (سالم، 2022) والآية ﴿وَجَعَلْنَا مِنَ الْمَاءِ كُلَّ شَيْءٍ حَيٍّ﴾."},
            {"paragraph_id": "P-0002", "section": "الإطار النظري", "text": "كما تشير الدراسات الهيدروجيولوجية إلى تراجع منسوب المياه الجوفية في الأحواض الجافة دون إضافة جديدة."},
            {"paragraph_id": "P-0003", "section": "النتائج", "text": "تشير الدراسات الهيدروجيولوجية إلى تراجع منسوب المياه الجوفية في الأحواض الجافة بصورة ملحوظة."},
        ]
        res_no_corpus = sim.run_similarity_audit(paragraphs=paras)
        card = res_no_corpus["pre_similarity_audit_card"]
        self.assertGreater(card["1_direct_quotation"]["direct_quotation_ratio"], 0)
        self.assertGreater(card["2_internal_self_overlap"]["internal_self_overlap_ratio"], 0)
        self.assertGreater(card["2_internal_self_overlap"]["functional_repeated_words_separated"], 0)
        self.assertGreater(card["3_cited_text_share"]["cited_text_share_paragraphs"], 0)
        self.assertFalse(card["3_cited_text_share"]["is_similarity_or_plagiarism_ratio"])
        self.assertEqual(card["4_source_overlap_and_coverage"]["source_overlap_ratio"], "NOT_COMPUTABLE_NO_CORPUS")
        self.assertEqual(card["4_source_overlap_and_coverage"]["global_commercial_index_status"]["turnitin_ithenticate"], "NOT_RUN")

        # E14-09 / E14-10: mixed local corpus (1 fulltext, 1 metadata-only, 1 low-confidence OCR)
        corpus = [
            {"source_id": "ref1.txt", "access_level": "FULLTEXT_COMPARED", "extraction_method": "NATIVE_TEXT", "text": "تؤكد القياسات أن الدراسات الهيدروجيولوجية إلى تراجع منسوب المياه الجوفية في الأحواض الجافة مستمرة."},
            {"source_id": "ref2_paywalled.doi", "access_level": "METADATA_ONLY", "extraction_method": "NONE", "text": ""},
            {"source_id": "ref3_ocr_bad.pdf", "access_level": "FULLTEXT_COMPARED", "extraction_method": "OCR", "ocr_confidence": 0.45, "text": "تتأثر تغذية الخزان الجوفي بمعدلات التبخر السطحي والتسرب العميق جدا."},
        ]
        res_corp = sim.run_similarity_audit(paragraphs=paras, corpus_sources=corpus)
        c4 = res_corp["pre_similarity_audit_card"]["4_source_overlap_and_coverage"]
        self.assertIsInstance(c4["source_overlap_ratio"], float)
        self.assertGreater(c4["source_overlap_ratio"], 0.0)
        self.assertEqual(c4["source_coverage"]["coverage_label"], "2/3")
        self.assertEqual(c4["source_coverage"]["access_breakdown"]["METADATA_ONLY"], 1)
        self.assertGreater(c4["ocr_low_confidence_candidate_words_excluded"], 0)
        self.assertTrue(any(m["match_confidence_tag"] == "OCR_LOW_CONFIDENCE" for m in c4["matches"]))

    def test_p14_06_sqlite_fts5_source_index_dedup_and_purge(self):
        with tempfile.TemporaryDirectory(prefix="sirag-p14-src-") as td:
            root = Path(td)
            folder = root / "refs"
            folder.mkdir()
            (folder / "hydro_a.txt").write_text("خصائص الخزان الجوفي في وادي العريش بمعدل تغذية 38.5 مم/سنة.", encoding="utf-8")
            (folder / "hydro_a_dup.txt").write_text("خصائص الخزان الجوفي في وادي العريش بمعدل تغذية 38.5 مم/سنة.", encoding="utf-8")
            db = root / "index.sqlite"
            idx_res = sio.index_source_folder(folder, db)
            self.assertEqual(idx_res["indexed_count"], 1)
            self.assertEqual(idx_res["dedup_skipped_count"], 1)
            hits = sio.query_source_index(db, "العريش")
            self.assertEqual(len(hits), 1)
            p_res = sio.purge_source_index(db)
            self.assertEqual(p_res["status"], "PURGED")
            self.assertFalse(db.exists())

    def test_p14_08_research_production_readiness_e14_11_and_e14_12(self):
        # E14-12: no data & no sources -> PROPOSAL_OR_SKELETON_ONLY, empirical claims blocked
        no_data = rpg.assess_research_production_readiness({
            "requested_deliverable": "paper",
            "objectives": [{"id": "O1", "text": "تقدير التغذية الجوفية"}],
            "authorized_datasets": [],
            "verified_sources": [],
            "empirical_claims": [{"claim_id": "C1"}],
        })
        self.assertEqual(no_data["readiness_state"], "PROPOSAL_OR_SKELETON_ONLY")
        self.assertFalse(no_data["production_final_allowed"])
        self.assertEqual(len(no_data["unsupported_empirical_claims"]), 1)

        # E14-11: full authorized data + verified sources + clean draft -> FULL_RESEARCH_READY
        full_ok = rpg.assess_research_production_readiness({
            "requested_deliverable": "paper",
            "objectives": [{"id": "O1", "data_id": "D1", "method": "Theis", "analysis_receipt": "r.json", "result_value": 14.2, "evidence_locator": "Table 1", "paragraph_id": "P-01"}],
            "authorized_datasets": [{"source_id": "D1", "path": "wells.csv"}],
            "verified_sources": [{"source_id": "S1", "access_level": "FULLTEXT_COMPARED"}],
            "empirical_claims": [{"claim_id": "C1", "evidence_locator": "Table 1", "analysis_receipt": "r.json"}],
            "draft_paragraphs": ["بلغت النفاذية 14.2 م/يوم وفق الجدول 1."],
        })
        self.assertEqual(full_ok["readiness_state"], "FULL_RESEARCH_READY")
        self.assertTrue(full_ok["production_final_allowed"])

    def test_p14b_f08_feedback_intake_and_owner_burden_lint(self):
        with tempfile.TemporaryDirectory(prefix="sirag-p14-fb-") as td:
            root = Path(td)
            fb1 = root / "sirag_feedback_2026-12-11.json"
            fb1.write_text(json.dumps({
                "schema_version": "1.0.0",
                "sirag_version": "4.2.0",
                "manuscript_text_included": True,
                "decisions": [
                    {"issue_id": "F1", "category": "spelling", "decision": "ACCEPT", "reason": "صحيح"},
                    {"issue_id": "F2", "category": "spelling", "decision": "ACCEPT", "reason": "صحيح"},
                    {"issue_id": "F3", "category": "spelling", "decision": "REJECT", "reason": "مصطلح", "consented_short_excerpt": "تتسم المنطقة بإرتفاع واضح."},
                    {"issue_id": "F4", "category": "spelling", "decision": "REJECT", "reason": "مصطلح"},
                    {"issue_id": "F5", "category": "spelling", "decision": "REJECT", "reason": "مصطلح"},
                    {"issue_id": "F6", "category": "style", "decision": "ACCEPT", "reason": "جيد"},
                ],
            }, ensure_ascii=False), encoding="utf-8")

            res = fi.process_feedback_bundles([fb1], decision_jsonl_out=root / "dec.jsonl", remediation_queue_out=root / "rem.json")
            self.assertEqual(res["accepted_bundles"], 1)
            self.assertEqual(res["category_metrics"]["spelling"]["status"], "AGGREGATED")
            self.assertEqual(res["category_metrics"]["style"]["status"], "SUPPRESSED_SMALL_CELL")
            self.assertEqual(len(res["remediation_tickets_opened"]), 1)
            self.assertTrue(any(r["lifecycle_state"] == "REPRODUCED" for r in res["records"]))

            # Unconsented manuscript text must be rejected
            bad_fb = root / "bad.json"
            bad_fb.write_text(json.dumps({
                "manuscript_text_included": False,
                "decisions": [{"issue_id": "X1", "category": "spelling", "decision": "REJECT", "consented_short_excerpt": "secret text"}],
            }), encoding="utf-8")
            res_bad = fi.process_feedback_bundles([bad_fb])
            self.assertEqual(len(res_bad["rejected_bundles"]), 1)

        # Verify owner_burden critical rule catches owner human-review requests & active BLOCKED_HUMAN
        errs_bad = ol.validate_owner_burden_text("يُطلب من المالك إحضار مراجعين متخصصين.\nالحالة: BLOCKED_HUMAN")
        self.assertGreaterEqual(len(errs_bad), 2)
        errs_ok = ol.validate_owner_burden_text("لا يطلب التقرير إحضار مراجعين من المالك، وصفر BLOCKED_HUMAN في الحالة الحالية.")
        self.assertEqual(errs_ok, [])
        self.assertEqual(sv14.map_legacy_status("PASS_FIXTURES"), "PASS")
        self.assertEqual(sv14.map_legacy_status("BLOCKED_HUMAN"), "DEFERRED_ROADMAP")

    def test_f09_f13_p14b_compact_skill_docs_index_and_status_v14_gates(self):
        # F-09 compact SKILL.md gate
        sk = vcsg.verify_compact_skill_gate()
        self.assertEqual(sk["status_v14"], "PASS")
        self.assertEqual(sk["errors"], [])
        self.assertEqual(sk["skills_preserved"], 61)
        self.assertEqual(sk["operating_contract_rules_preserved"], 10)
        self.assertGreaterEqual(sk["utf8_byte_reduction_pct"], 70.0)

        # F-13 docs/INDEX.md zero drift
        expected_md, idx_summary = gdi.build_index_markdown()
        current_idx = (ROOT / "docs" / "INDEX.md").read_text(encoding="utf-8")
        self.assertEqual(current_idx, expected_md)
        self.assertGreaterEqual(idx_summary["total"], 80)

        # F-11 / F-12 zero active BLOCKED_HUMAN in consolidated blockers
        cbm = json.loads((ROOT / "execution" / "P14" / "CONSOLIDATED_BLOCKERS_MASTER.json").read_text(encoding="utf-8"))
        self.assertEqual(cbm["counts"]["human_review_blockers"], 0)
        self.assertEqual(cbm["human_review_blockers"], [])

        # Canonical status_v14 across execution/P14
        v14_errs = sv14.validate_json_status_v14([ROOT / "execution" / "P14"])
        self.assertEqual(v14_errs, [])

    def test_p14_ci02_windows_arabic_choropleth_backend(self):
        try:
            import arabic_reshaper  # noqa: F401
            import bidi  # noqa: F401
        except ImportError:
            self.skipTest("arabic_reshaper/python-bidi optional on minimal CI runner")
        with tempfile.TemporaryDirectory(prefix="sirag-p14-map-") as td:
            out_png = Path(td) / "map.png"
            res = acw.render_arabic_choropleth_windows(out_png)
            self.assertEqual(res["status_v14"], "PASS")
            self.assertTrue(res["title_connected_forms_present"])
            self.assertTrue(res["title_digits_preserved"])
            self.assertEqual(res["dpi"], [300, 300])
            self.assertGreater(out_png.stat().st_size, 5000)


if __name__ == "__main__":
    unittest.main()

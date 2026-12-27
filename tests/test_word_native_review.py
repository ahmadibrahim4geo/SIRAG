#!/usr/bin/env python3
"""Unit tests for SIRAG Native Word Hybrid Review (Track Changes + RTL Comments + Modern Comments + Decision Audit)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

HAS_DOCX = all(importlib.util.find_spec(m) for m in ("docx", "lxml"))
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W14_NS = "http://schemas.microsoft.com/office/word/2010/wordml"
W15_NS = "http://schemas.microsoft.com/office/word/2012/wordml"
W16CID_NS = "http://schemas.microsoft.com/office/word/2016/wordml/cid"
NS = {"w": W_NS, "w14": W14_NS, "w15": W15_NS, "w16cid": W16CID_NS}


@unittest.skipUnless(HAS_DOCX, "python-docx and lxml required")
class TestWordNativeReview(unittest.TestCase):
    def test_hybrid_track_and_comments_separation_rtl_and_tables(self):
        from docx import Document
        import unified_docx_review as udr
        from docx_review import digest

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "manuscript.docx"
            out = root / "manuscript_hybrid.docx"
            manifest = root / "review_manifest.json"

            d = Document()
            d.sections[0].header.paragraphs[0].text = "رأس الصفحة المحفوظ"
            # P0: Two spelling errors inside the same run + protected numbers
            d.add_paragraph("يهدف البحث إلى إستخدام النماذج وتحديد مسؤلية الجهات في عام 2025 بنسبة 12.5%.")
            # P1: Cross-run uniform spelling error
            p1 = d.add_paragraph()
            p1.add_run("تشير النتائج إلى بإر")
            p1.add_run("تفاع المنسوب بمقدار 3.2 متر.")
            # P2: Methodological / evidence claim (MUST stay comment-only!)
            p2_text = "تثبت هذه النتائج أن الدراسات السابقة نادرة في هذا الموضوع."
            d.add_paragraph(p2_text)
            # P3: Mixed-formatting cross-run spelling (MUST safely degrade to comment-only in hybrid mode)
            p3 = d.add_paragraph()
            r_b = p3.add_run("إستخ")
            r_b.bold = True
            p3.add_run("دام النماذج.")
            # Table cell with spelling error + protected number
            tbl = d.add_table(rows=1, cols=1)
            tbl.cell(0, 0).text = "تم رصد إرتفاع في 45 بئرًا."
            d.save(src)
            src_sha = digest(src)

            extra = [
                {
                    "finding_id": "METH-EVID-01",
                    "location": {"paragraph_index": 2, "start": 0, "end": len(p2_text)},
                    "original": p2_text,
                    "suggestion": "تشير هذه النتائج الأولية إلى محدودية الدراسات المنشورة ضمن نطاق البحث المفحوص.",
                    "category": "scientific_hedging",
                    "classification": "SCIENTIFIC_REVIEW",
                    "confidence": "context_required",
                    "rationale": "الدليل المقدم لا يكفي لإثبات ندرة الدراسات مطلقًا دون حصر منهجي لقاعدة البحث.",
                    "detector": "ai-contextual",
                }
            ]

            res = udr.run_unified_review(
                src,
                mode="track-and-comments",
                target=out,
                categories=["spelling", "scientific_hedging"],
                extra_findings=extra,
                author_by_category=True,
                review_manifest=manifest,
            )

            self.assertEqual(digest(src), src_sha)
            self.assertTrue(out.is_file())
            self.assertTrue(manifest.is_file())
            self.assertGreaterEqual(res["tracked_count"], 4)  # P0(2) + P1(1) + table(1)
            self.assertGreaterEqual(res["comment_only_count"], 2)  # P2(method) + P3(mixed-format fallback)
            self.assertTrue(res["table_paragraphs_reviewed"])

            with zipfile.ZipFile(out) as z:
                doc_xml = etree.fromstring(z.read("word/document.xml"))
                c_xml = etree.fromstring(z.read("word/comments.xml"))
                c_raw = z.read("word/comments.xml").decode("utf-8")
                settings_raw = z.read("word/settings.xml").decode("utf-8")

                # Track revisions enabled in settings
                self.assertIn("trackRevisions", settings_raw)

                # Multiple span-level revisions in P0 (not whole paragraph!)
                body_ps = doc_xml.xpath(".//w:body//w:p", namespaces=NS)
                p0_dels = body_ps[0].xpath(".//w:del//w:delText/text()", namespaces=NS)
                p0_ins = body_ps[0].xpath(".//w:ins//w:t/text()", namespaces=NS)
                self.assertEqual(p0_dels, ["إستخدام", "مسؤلية"])
                self.assertEqual(p0_ins, ["استخدام", "مسؤولية"])

                # Cross-run uniform spelling in P1 tracked cleanly
                p1_dels = body_ps[1].xpath(".//w:del//w:delText/text()", namespaces=NS)
                p1_ins = body_ps[1].xpath(".//w:ins//w:t/text()", namespaces=NS)
                self.assertEqual(p1_dels, ["بإرتفاع"])
                self.assertEqual(p1_ins, ["بارتفاع"])

                # P2 methodological note MUST NOT have w:del or w:ins (comment-only!)
                self.assertEqual(body_ps[2].xpath(".//w:del|.//w:ins", namespaces=NS), [])
                self.assertTrue(body_ps[2].xpath(".//w:commentRangeStart", namespaces=NS))
                p2_plain = "".join(body_ps[2].xpath("./w:r/w:t/text()", namespaces=NS))
                self.assertEqual(p2_plain, p2_text)

                # Table cell tracked cleanly
                tbl_ps = doc_xml.xpath(".//w:tbl//w:p", namespaces=NS)
                self.assertEqual(tbl_ps[0].xpath(".//w:del//w:delText/text()", namespaces=NS), ["إرتفاع"])
                self.assertEqual(tbl_ps[0].xpath(".//w:ins//w:t/text()", namespaces=NS), ["ارتفاع"])

                # Clean Arabic comments: NO raw internal enum tokens, YES RTL bidi & ar-SA, YES category authors
                for forbidden in ("STYLE_SUGGESTION", "CONFIRMED_ERROR", "SCIENTIFIC_REVIEW", "ARTICLE_OR_NOMINAL_SUFFIX", "NOMINAL"):
                    self.assertNotIn(forbidden, c_raw)
                self.assertIn("SIRAG - إملاء وترقيم", c_raw)
                self.assertIn("SIRAG - منهج وأدلة", c_raw)
                self.assertTrue(c_xml.xpath(".//w:pPr/w:bidi[@w:val='1']", namespaces=NS))
                self.assertTrue(c_xml.xpath(".//w:rPr/w:lang[@w:bidi='ar-SA']", namespaces=NS))

    def test_diacritization_track_and_clean_arabic_morph_rationale(self):
        from docx import Document
        import unified_docx_review as udr
        from docx_review import digest

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "dia.docx"
            out = root / "dia_hybrid.docx"
            d = Document()
            d.add_paragraph("تتأثر الموارد المائية بالتغير المناخي.")
            d.save(src)

            res = udr.run_unified_review(
                src,
                mode="track-and-comments",
                target=out,
                categories=["diacritization"],
                diacritization_mode="D2",
                expected_sha256=digest(src),
                author_by_category=True,
            )
            self.assertGreaterEqual(res["tracked_count"], 1)
            with zipfile.ZipFile(out) as z:
                c_raw = z.read("word/comments.xml").decode("utf-8")
                self.assertNotIn("NOMINAL", c_raw)
                self.assertNotIn("ARTICLE_OR_NOMINAL_SUFFIX", c_raw)
                self.assertNotIn("STYLE_SUGGESTION", c_raw)
                self.assertIn("SIRAG - تشكيل وضبط", c_raw)

    def test_preserves_existing_supervisor_modern_comments(self):
        from docx import Document
        import unified_docx_review as udr

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "with_modern_comments.docx"
            out = root / "with_modern_comments_reviewed.docx"

            d = Document()
            p0 = d.add_paragraph("فقرة عليها تعليق المشرف السابق.")
            d.add_comment(p0.runs[0], text="ملاحظة المشرف الأصلية", author="Supervisor")
            d.add_paragraph("ينبغي إستخدام المعيار المعتمد.")
            d.save(src)

            # Inject Modern Comments extension parts (commentsExtended.xml + commentsIds.xml) + paraId on supervisor comment
            src_mod = root / "modern_src.docx"
            with zipfile.ZipFile(src) as zin:
                c_el = etree.fromstring(zin.read("word/comments.xml"))
                sup_p = c_el.xpath(".//w:comment/w:p", namespaces=NS)[0]
                sup_p.set(f"{{{W14_NS}}}paraId", "11223344")
                c_ext = etree.Element(f"{{{W15_NS}}}commentsEx", nsmap={"w15": W15_NS})
                etree.SubElement(c_ext, f"{{{W15_NS}}}commentEx", {f"{{{W15_NS}}}paraId": "11223344", f"{{{W15_NS}}}done": "0"})
                c_ids = etree.Element(f"{{{W16CID_NS}}}commentsIds", nsmap={"w16cid": W16CID_NS})
                etree.SubElement(c_ids, f"{{{W16CID_NS}}}commentId", {f"{{{W16CID_NS}}}paraId": "11223344", f"{{{W16CID_NS}}}durableId": "55667788"})
                with zipfile.ZipFile(src_mod, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                    for item in zin.infolist():
                        if item.filename == "word/comments.xml":
                            zout.writestr(item, etree.tostring(c_el, encoding="UTF-8", xml_declaration=True, standalone=True))
                        else:
                            zout.writestr(item, zin.read(item.filename))
                    zout.writestr("word/commentsExtended.xml", etree.tostring(c_ext, encoding="UTF-8", xml_declaration=True, standalone=True))
                    zout.writestr("word/commentsIds.xml", etree.tostring(c_ids, encoding="UTF-8", xml_declaration=True, standalone=True))

            res = udr.run_unified_review(src_mod, mode="track-and-comments", target=out, categories=["spelling"])
            self.assertTrue(res["modern_comments_preserved"])
            self.assertEqual(res["tracked_count"], 1)

            with zipfile.ZipFile(out) as z:
                c_xml = etree.fromstring(z.read("word/comments.xml"))
                ext_xml = etree.fromstring(z.read("word/commentsExtended.xml"))
                ids_xml = etree.fromstring(z.read("word/commentsIds.xml"))
                authors = c_xml.xpath(".//w:comment/@w:author", namespaces=NS)
                self.assertIn("Supervisor", authors)
                self.assertIn("SIRAG", authors)
                self.assertGreaterEqual(len(ext_xml.xpath(".//*[local-name()='commentEx']")), 2)
                self.assertGreaterEqual(len(ids_xml.xpath(".//*[local-name()='commentId']")), 2)

    def test_round_trip_decision_audit_and_pre_submission_gate(self):
        from docx import Document
        import unified_docx_review as udr

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "rt_src.docx"
            out = root / "rt_hybrid.docx"
            manifest = root / "rt_manifest.json"
            after_review = root / "rt_after_researcher.docx"

            d = Document()
            d.add_paragraph("يجب إستخدام المنهجية وتحديد مسؤلية الفريق.")
            d.save(src)

            udr.run_unified_review(
                src,
                mode="track-and-comments",
                target=out,
                categories=["spelling"],
                attach_rationale_comments=False,
                review_manifest=manifest,
            )

            # Before researcher decides: submission_ready MUST be False
            pre = udr.run_unified_review(out, mode="decision-audit", review_manifest=manifest)
            self.assertFalse(pre["submission_ready"])
            self.assertEqual(pre["pending_revisions_count"], 4)  # 2 del + 2 ins
            self.assertEqual(len(pre["pending_finding_ids"]), 2)

            # Simulate researcher accepting finding 1 (إستخدام -> استخدام) and rejecting finding 2 (مسؤلية stays مسؤلية)
            with zipfile.ZipFile(out) as zin:
                doc_xml = etree.fromstring(zin.read("word/document.xml"))
                p0 = doc_xml.xpath(".//w:body//w:p", namespaces=NS)[0]
                dels = p0.findall(f"{{{W_NS}}}del")
                inss = p0.findall(f"{{{W_NS}}}ins")
                # Accept first: remove del[0], unwrap ins[0]
                p0.remove(dels[0])
                ins0_idx = p0.index(inss[0])
                ins0_run = inss[0].find(f"{{{W_NS}}}r")
                p0.remove(inss[0])
                p0.insert(ins0_idx, ins0_run)
                # Reject second: unwrap del[1] back to w:t, remove ins[1]
                del1_idx = p0.index(dels[1])
                del1_run = dels[1].find(f"{{{W_NS}}}r")
                dt = del1_run.find(f"{{{W_NS}}}delText")
                dt.tag = f"{{{W_NS}}}t"
                p0.remove(dels[1])
                p0.insert(del1_idx, del1_run)
                p0.remove(inss[1])
                with zipfile.ZipFile(after_review, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                    for item in zin.infolist():
                        if item.filename == "word/document.xml":
                            zout.writestr(item, etree.tostring(doc_xml, encoding="UTF-8", xml_declaration=True, standalone=True))
                        else:
                            zout.writestr(item, zin.read(item.filename))

            post = udr.run_unified_review(after_review, mode="decision-audit", review_manifest=manifest)
            self.assertTrue(post["submission_ready"])
            self.assertEqual(post["pending_revisions_count"], 0)
            self.assertEqual(len(post["accepted_finding_ids"]), 1)
            self.assertEqual(len(post["rejected_finding_ids"]), 1)

    def test_cli_mcp_parity_for_track_and_comments_and_decision_audit(self):
        from docx import Document

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "cli_src.docx"
            out = root / "cli_hybrid.docx"
            manifest = root / "cli_manifest.json"
            d = Document()
            d.add_paragraph("تم إستخدام البيانات الموثقة في عام 2024.")
            d.save(src)

            payload = {
                "source_path": str(src),
                "mode": "track-and-comments",
                "target_path": str(out),
                "categories": ["spelling"],
                "author_by_category": True,
                "review_manifest_path": str(manifest),
                "write_approved": True,
                "allow_temp": True,
            }
            proc = subprocess.run(
                ["node", str(ROOT / "scripts" / "sirag_cli.mjs"), "sirag_review_manuscript", "--raw", "--json", json.dumps(payload)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
            res = json.loads(proc.stdout)
            self.assertEqual(res["mode"], "track-and-comments")
            self.assertEqual(res["tracked_count"], 1)
            self.assertTrue(out.is_file())
            self.assertTrue(manifest.is_file())

            # Run decision-audit through sirag_cli.mjs
            audit_payload = {
                "source_path": str(out),
                "mode": "decision-audit",
                "review_manifest_path": str(manifest),
                "allow_temp": True,
            }
            proc2 = subprocess.run(
                ["node", str(ROOT / "scripts" / "sirag_cli.mjs"), "sirag_review_manuscript", "--raw", "--json", json.dumps(audit_payload)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc2.returncode, 0, msg=proc2.stderr or proc2.stdout)
            res2 = json.loads(proc2.stdout)
            self.assertEqual(res2["mode"], "decision-audit")
            self.assertFalse(res2["submission_ready"])
            self.assertGreaterEqual(res2["pending_revisions_count"], 2)

    def test_word_prooferr_in_table_cell_and_word_actionability_guidance(self):
        from docx import Document
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        import unified_docx_review as udr

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "word_saved_table.docx"
            out_track = root / "word_saved_table_track.docx"
            out_rc = root / "word_saved_table_rc.docx"

            d = Document()
            tbl = d.add_table(rows=2, cols=1)
            # Cell 0: table cell with Microsoft Word w:proofErr spell squiggle markers (like real Word-saved files)
            p0 = tbl.cell(0, 0).paragraphs[0]
            pe_s = OxmlElement("w:proofErr")
            pe_s.set(qn("w:type"), "spellStart")
            pe_e = OxmlElement("w:proofErr")
            pe_e.set(qn("w:type"), "spellEnd")
            r_pre = p0.add_run("يجب ")
            p0._p.append(pe_s)
            r_err = p0.add_run("إستخدام")
            p0._p.append(pe_e)
            p0.add_run(" المنهج المعتمد.")
            # Cell 1: ordinal spelling fix passed as contextual finding (mirrors live table scenario)
            tbl.cell(1, 0).text = "ثانيا: الدراسات السابقة"
            d.save(src)

            extra = [
                {
                    "finding_id": "ORD-01",
                    "location": {"paragraph_index": 1, "start": 0, "end": len("ثانيا:")},
                    "original": "ثانيا:",
                    "suggestion": "ثانيًا:",
                    "category": "spelling",
                    "classification": "CONFIRMED_ERROR",
                    "confidence": "confirmed",
                    "rationale": "تنوين الفتح في الترتيب «ثانيًا:».",
                    "detector": "ai-contextual",
                }
            ]

            res = udr.run_unified_review(
                src,
                mode="track-and-comments",
                target=out_track,
                categories=["spelling"],
                extra_findings=extra,
                author_by_category=True,
                color_by_category=True,
            )
            self.assertEqual(res["tracked_count"], 2)
            with zipfile.ZipFile(out_track) as z:
                doc_xml = etree.fromstring(z.read("word/document.xml"))
                c_raw = z.read("word/comments.xml").decode("utf-8")
                settings_raw = z.read("word/settings.xml").decode("utf-8")
                doc_text = "".join(doc_xml.xpath(".//w:body//w:t/text()", namespaces=NS))
                # proofErr stripped cleanly on touched paragraph and tracked revisions emitted in both cells
                self.assertEqual(doc_xml.xpath(".//w:proofErr", namespaces=NS), [])
                self.assertEqual(doc_xml.xpath(".//w:tbl//w:del//w:delText/text()", namespaces=NS), ["إستخدام", "ثانيا:"])
                self.assertEqual(doc_xml.xpath(".//w:tbl//w:ins//w:t/text()", namespaces=NS), ["استخدام", "ثانيًا:"])
                # Category color applied on w:del (#C00000 spelling) while accepted w:ins stays clean body color
                del_colors = doc_xml.xpath(".//w:del//w:rPr/w:color/@w:val", namespaces=NS)
                ins_colors = doc_xml.xpath(".//w:ins//w:rPr/w:color/@w:val", namespaces=NS)
                self.assertIn("C00000", del_colors)
                self.assertEqual(ins_colors, [])
                # One-time Word usage note sits beneath the top RTL color-legend table, NOT repeated inside individual comments
                self.assertIn("[مفتاح الألوان وملخص الفئات — SIRAG]", doc_text)
                self.assertIn("طريقة التعامل مع التعديلات في Microsoft Word:", doc_text)
                self.assertIn("Accept / Reject", doc_text)
                self.assertNotIn("Reply/Resolve", c_raw)
                self.assertNotIn("Accept/Reject", c_raw)
                self.assertIn("revisionView", settings_raw)
                self.assertNotIn("CONFIRMED_ERROR", c_raw)

            # Passive red-comments discloses non-actionability in Microsoft Word
            res_rc = udr.run_unified_review(src, mode="red-comments", target=out_rc, categories=["spelling"])
            self.assertIn("track-and-comments", res_rc.get("word_actionability_note", ""))

    def test_track_and_comments_colors_all_categories_normalizes_red_citations_and_keeps_decision_audit_aligned(self):
        from docx import Document
        from docx.shared import RGBColor
        import unified_docx_review as udr

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "citations_and_colors.docx"
            out = root / "citations_and_colors_reviewed.docx"
            manifest = root / "review_manifest.json"

            d = Document()
            # P0: spelling error + RED in-text citation violating international academic standard
            p0 = d.add_paragraph()
            p0.add_run("اعتمدت الدراسة على إستخدام البيانات الميدانية ")
            r_cit = p0.add_run("(أحمد، 2023، ص 45)")
            r_cit.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
            p0.add_run(".")
            # P1: scientific alert (Pink #DB2777)
            p1_txt = "تثبت النتائج قطعًا أن جميع الآبار متماثلة."
            d.add_paragraph(p1_txt)
            d.save(src)

            extra = [
                {
                    "finding_id": "SCI-PINK-01",
                    "location": {"paragraph_index": 1, "start": 0, "end": len(p1_txt)},
                    "original": p1_txt,
                    "suggestion": "تشير النتائج الأولية إلى تقارب خصائص الآبار المفحوصة.",
                    "category": "scientific",
                    "classification": "SCIENTIFIC_REVIEW",
                    "confidence": "context_required",
                    "rationale": "تعميم قطعي يحتاج إلى تقييد بحدود العينة.",
                    "detector": "ai-contextual",
                }
            ]

            res = udr.run_unified_review(
                src,
                mode="track-and-comments",
                target=out,
                categories=["spelling", "scientific"],
                extra_findings=extra,
                author_by_category=True,
                color_by_category=True,
                review_manifest=manifest,
            )
            self.assertEqual(res["tracked_count"], 1)
            self.assertEqual(res["comment_only_count"], 1)
            self.assertEqual(res["citations_normalized_to_black_count"], 1)

            with zipfile.ZipFile(out) as z:
                doc_xml = etree.fromstring(z.read("word/document.xml"))
                # Red in-text citation normalized to academic black #000000 with w:rPrChange
                cit_runs = [
                    r for r in doc_xml.xpath(".//w:body//w:p/w:r", namespaces=NS)
                    if "(أحمد، 2023، ص 45)" in "".join(r.xpath("./w:t/text()", namespaces=NS))
                ]
                self.assertEqual(len(cit_runs), 1)
                self.assertEqual(cit_runs[0].xpath("./w:rPr/w:color/@w:val", namespaces=NS), ["000000"])
                self.assertTrue(cit_runs[0].xpath("./w:rPr/w:rPrChange", namespaces=NS))
                # Scientific alert colored Pink #DB2777
                sci_colors = doc_xml.xpath(".//w:body//w:p/w:r[contains(w:t, 'تثبت النتائج')]/w:rPr/w:color/@w:val", namespaces=NS)
                self.assertIn("DB2777", sci_colors)

            # Round-trip decision-audit MUST stay aligned even with the top RTL legend + usage guide prepended!
            aud = udr.run_unified_review(out, mode="decision-audit", review_manifest=manifest)
            self.assertFalse(aud["submission_ready"])
            self.assertEqual(len(aud["pending_finding_ids"]), 1)
            self.assertEqual(len(aud["open_comment_finding_ids"]), 1)

    def test_stage1_diagnostic_red_comments_clean_rtl_page_break_and_cross_run_arabic_indic_citations(self):
        from docx import Document
        from docx.shared import RGBColor
        import unified_docx_review as udr
        import academic_docx

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "stage1_citations.docx"
            out_stage1 = root / "stage1_diagnostic.docx"
            out_stage2_clean = root / "stage2_clean.docx"
            out_fmt = root / "stage2_formatted.docx"

            d = Document()
            # P0: spelling error + split cross-run red Arabic-Indic citation + yearless green institutional citation
            p0 = d.add_paragraph()
            p0.add_run("اعتمدت الدراسة على إستخدام الإشعاع الشمسي ")
            # Split across 3 runs with red color
            for chunk in ("(حسن، ", "٢٠٢١، ", "ص١٣)"):
                rc = p0.add_run(chunk)
                rc.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
            p0.add_run(" وفق بيانات ")
            r_inst = p0.add_run("(الهيئة العامة للاستعلامات)")
            r_inst.font.color.rgb = RGBColor(0x00, 0x80, 0x00)
            p0.add_run(" وبيانات ")
            r_cab = p0.add_run("(الصفحة الرسمية لرئاسة مجلس الوزراء)")
            r_cab.font.color.rgb = RGBColor(0xFF, 0x00, 0x00)
            p0.add_run(".")
            # P1: scientific alert + intentional red non-citation word that MUST NOT be touched by citation normalizer
            p1 = d.add_paragraph()
            p1.add_run("تثبت النتائج قطعًا أن جميع المحطات متماثلة ")
            r_noncit = p1.add_run("(تنبيه تحريري)")
            r_noncit.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
            d.save(src)

            extra = [
                {
                    "finding_id": "SCI-STG1-01",
                    "location": {"paragraph_index": 1, "start": 0, "end": len("تثبت النتائج قطعًا")},
                    "original": "تثبت النتائج قطعًا",
                    "suggestion": "تشير النتائج الأولية إلى",
                    "category": "scientific",
                    "classification": "SCIENTIFIC_REVIEW",
                    "confidence": "context_required",
                    "rationale": "تعميم قطعي يحتاج إلى تقييد بحدود العينة.",
                    "detector": "ai-contextual",
                }
            ]

            # Stage 1: Clean diagnostic copy (original text untouched, exact category colors, clean Arabic RTL comments, cover page break)
            r1 = udr.run_unified_review(
                src,
                mode="red-comments",
                target=out_stage1,
                categories=["spelling", "scientific", "citation"],
                extra_findings=extra,
                color_by_category=True,
                author_by_category=True,
            )
            self.assertEqual(r1["status"], "PARTIAL")
            self.assertTrue(r1["original_text_preserved"])
            self.assertGreaterEqual(r1["marked_count"], 5)  # spelling + scientific + 3 colored citations

            with zipfile.ZipFile(out_stage1) as z:
                doc_xml = etree.fromstring(z.read("word/document.xml"))
                c_raw = z.read("word/comments.xml").decode("utf-8")
                settings_raw = z.read("word/settings.xml").decode("utf-8")
                doc_text = "".join(doc_xml.xpath(".//w:body//w:t/text()", namespaces=NS))
                # Zero Track Changes mutations in Stage 1 (original wording 100% untouched)
                self.assertEqual(doc_xml.xpath(".//w:del", namespaces=NS), [])
                self.assertEqual(doc_xml.xpath(".//w:ins", namespaces=NS), [])
                # The bilingual key is the first section and has its own page.
                self.assertTrue(doc_xml.xpath(".//w:body/w:p/w:pPr/w:sectPr/w:type[@w:val='nextPage']", namespaces=NS))
                self.assertIn("مفتاح ألوان المراجعة", doc_text)
                self.assertIn("Review Color Key", doc_text)
                self.assertIn("تنبيه توثيق ومراجع", doc_text)
                # Exact category colors preserved in Stage 1
                sp_colors = doc_xml.xpath(".//w:body//w:p/w:r[contains(w:t, 'إستخدام')]/w:rPr/w:color/@w:val", namespaces=NS)
                sci_colors = doc_xml.xpath(".//w:body//w:p/w:r[contains(w:t, 'تثبت النتائج قطعًا')]/w:rPr/w:color/@w:val", namespaces=NS)
                self.assertIn("C00000", sp_colors)
                self.assertIn("DB2777", sci_colors)
                # Clean Arabic RTL comments + categorized authors + Modern Comments (zero raw codes / zero 'Reviewer')
                self.assertIn("الأصل ← المقترح:", c_raw)
                self.assertIn("SIRAG - إملاء وترقيم", c_raw)
                self.assertIn("SIRAG - منهج وأدلة", c_raw)
                self.assertNotIn("Reviewer", c_raw)
                self.assertNotIn("CONFIRMED_ERROR", c_raw)
                self.assertNotIn("SCIENTIFIC_REVIEW", c_raw)
                self.assertIn("word/commentsExtended.xml", z.namelist())
                with zipfile.ZipFile(src) as original_package:
                    self.assertEqual(settings_raw, original_package.read("word/settings.xml").decode("utf-8"))
                # Stage 1 uses the same orange font on the exact citation and the comment label.
                self.assertIn("التوثيق داخل المتن مكتوب بلون غير الأسود القياسي", c_raw)
                inst_colors_s1 = doc_xml.xpath(".//w:body//w:p/w:r[contains(w:t, 'الهيئة العامة للاستعلامات')]/w:rPr/w:color/@w:val", namespaces=NS)
                self.assertIn("A84300", inst_colors_s1)
                self.assertIn('w:val="A84300"', c_raw)
                self.assertNotEqual("A84300", udr.CATEGORY_PALETTE["methodology"]["color"])
                self.assertNotEqual("A84300", udr.CATEGORY_PALETTE["scientific_hedging"]["color"])

            # Stage 2 Option A: clean-revised-copy normalizes ALL 3 colored citations (cross-run, Arabic-Indic, institutional) to #000000
            r2 = udr.run_unified_review(
                src,
                mode="clean-revised-copy",
                target=out_stage2_clean,
                categories=["spelling", "citation"],
                approved=True,
            )
            self.assertEqual(r2["citations_normalized_to_black_count"], 3)
            with zipfile.ZipFile(out_stage2_clean) as z:
                doc_xml = etree.fromstring(z.read("word/document.xml"))
                for needle in ("٢٠٢١", "الهيئة العامة للاستعلامات", "الصفحة الرسمية لرئاسة مجلس الوزراء"):
                    cols = doc_xml.xpath(f".//w:body//w:p/w:r[contains(w:t, '{needle}')]/w:rPr/w:color/@w:val", namespaces=NS)
                    self.assertEqual(cols, ["000000"], f"Expected #000000 for {needle}, got {cols}")
                # Non-citation red parenthesis stays untouched
                noncit_cols = doc_xml.xpath(".//w:body//w:p/w:r[contains(w:t, 'تنبيه تحريري')]/w:rPr/w:color/@w:val", namespaces=NS)
                self.assertEqual(noncit_cols, ["C00000"])

            # academic_docx.format_document also normalizes all 3 cross-run / institutional colored citations to #000000
            profile = json.loads((ROOT / "templates/academic-documents/profiles.json").read_text(encoding="utf-8"))["fallback_ar"]
            fmt_res = academic_docx.format_document(
                src,
                out_fmt,
                {
                    "formatting_approved": True,
                    "scope": "format-only",
                    "source_sha256": academic_docx.digest(src),
                    "profile": profile,
                    "paragraphs": [],
                },
            )
            self.assertEqual(fmt_res["citations_normalized_to_black"], 3)
            with zipfile.ZipFile(out_fmt) as z:
                doc_xml = etree.fromstring(z.read("word/document.xml"))
                for needle in ("٢٠٢١", "الهيئة العامة للاستعلامات", "الصفحة الرسمية لرئاسة مجلس الوزراء"):
                    cols = doc_xml.xpath(f".//w:body//w:p/w:r[contains(w:t, '{needle}')]/w:rPr/w:color/@w:val", namespaces=NS)
                    self.assertEqual(cols, ["000000"], f"Expected #000000 in formatted docx for {needle}, got {cols}")

    def test_bracketed_numeric_and_english_colored_citations_normalized_to_black(self):
        from docx import Document
        from docx.shared import RGBColor
        import unified_docx_review as udr

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "intl_citations.docx"
            out_stage1 = root / "intl_stage1.docx"
            out_stage2 = root / "intl_stage2.docx"

            d = Document()
            p0 = d.add_paragraph()
            p0.add_run("Solar irradiance increased significantly ")
            r_en = p0.add_run("(Smith et al., 2024, p. 12)")
            r_en.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
            p0.add_run(" and confirmed by IEEE measurements ")
            r_ieee = p0.add_run("[1]")
            r_ieee.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
            p0.add_run(" وكذلك إحصاءات الطاقة ")
            r_ar_brk = p0.add_run("[١٢-١٥]")
            r_ar_brk.font.color.rgb = RGBColor(0x00, 0x80, 0x00)
            p0.add_run(" مع إستخدام نموذج محلي ")
            r_keep = p0.add_run("(editorial highlight)")
            r_keep.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
            d.save(src)

            # Stage 1 flags and recolors all three international/bracketed citation spans on the copy.
            r1 = udr.run_unified_review(
                src,
                mode="red-comments",
                target=out_stage1,
                categories=["spelling", "citation"],
                color_by_category=True,
                author_by_category=True,
            )
            self.assertGreaterEqual(r1["marked_count"], 4)  # 1 spelling + 3 colored citations

            # Stage 2 clean-revised-copy normalizes all 3 colored citations to #000000 while keeping non-citation red text
            r2 = udr.run_unified_review(
                src,
                mode="clean-revised-copy",
                target=out_stage2,
                categories=["spelling", "citation"],
                approved=True,
            )
            self.assertEqual(r2["citations_normalized_to_black_count"], 3)
            with zipfile.ZipFile(out_stage2) as z:
                doc_xml = etree.fromstring(z.read("word/document.xml"))
                for needle in ("Smith et al., 2024", "[1]", "[١٢-١٥]"):
                    cols = doc_xml.xpath(f".//w:body//w:p/w:r[contains(w:t, '{needle}')]/w:rPr/w:color/@w:val", namespaces=NS)
                    self.assertEqual(cols, ["000000"], f"Expected #000000 for {needle}, got {cols}")
                keep_cols = doc_xml.xpath(".//w:body//w:p/w:r[contains(w:t, 'editorial highlight')]/w:rPr/w:color/@w:val", namespaces=NS)
                self.assertEqual(keep_cols, ["C00000"])


if __name__ == "__main__":
    unittest.main()

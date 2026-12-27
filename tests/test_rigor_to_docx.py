import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
HAS_DOCX = all(importlib.util.find_spec(module) for module in ("docx", "lxml"))
if HAS_DOCX:
    import rigor_to_docx as rtd  # noqa: E402


@unittest.skipUnless(HAS_DOCX, "Optional Word libraries unavailable")
class RigorToDocxTests(unittest.TestCase):
    def test_author_name_and_approved_outline_are_bound_to_output(self):
        from docx import Document

        heading = "الفصل الأول"
        spec = {
            "creation_approved": True, "content_approved": True, "genre": "book-chapter", "language": "ar",
            "title": "فصل تجريبي", "author": "الباحث التجريبي", "toc": False,
            "approved_outline": [{"id": "chapter", "title": heading, "level": 1}],
            "sections": [{"id": "chapter", "heading": heading, "body": "نص تجريبي للتحقق من ترتيب الوثيقة."}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            named = root / "named.docx"
            rtd.convert_to_docx(spec, named)
            document = Document(named)
            self.assertEqual(document.core_properties.author, "الباحث التجريبي")
            self.assertEqual(document.core_properties.last_modified_by, "")
            self.assertTrue(any(paragraph.text == heading for paragraph in document.paragraphs))
            self.assertTrue(any(paragraph.text == spec["author"] for paragraph in document.paragraphs))
            del spec["author"]
            anonymous = root / "anonymous.docx"
            rtd.convert_to_docx(spec, anonymous)
            self.assertEqual(Document(anonymous).core_properties.author, "")
            spec["sections"][0]["heading"] = "عنوان غير معتمد"
            with self.assertRaisesRegex(ValueError, "approved outline"):
                rtd.convert_to_docx(spec, root / "rejected.docx")

    def test_phase3_fixture_generates_rtl_docx_and_checks_budget(self):
        spec = json.loads((ROOT / "examples" / "phase3-institute-paper-fixture.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            out_docx = Path(tmp) / "phase3_report.docx"
            res = rtd.convert_to_docx(spec, out_docx)
            self.assertEqual(res["status"], "PARTIAL")
            self.assertFalse(res["all_declared_sections_complete"])
            self.assertEqual(res["delivery_mode"], "draft")
            self.assertEqual(res["evidence_gate"]["status"], "NOT_RUN")
            self.assertEqual(res["native_rendering"], "NOT_RUN")
            self.assertTrue(out_docx.is_file())
            self.assertTrue(res["budget_check"]["within_prose_budget"])
            self.assertFalse(res["budget_check"]["actual_rendered_pages_verified"])
            self.assertEqual(res["font_availability_notice"]["status"], "NOT_VERIFIED_ON_HOST")
            with zipfile.ZipFile(out_docx) as z:
                doc_xml = z.read("word/document.xml").decode("utf-8")
                self.assertIn("إزالة التكرار", doc_xml)
                self.assertIn("METADATA_ONLY", doc_xml)
                self.assertIn("bidi", doc_xml)

    def test_e10_e11_multiple_profiles_adobe_notice_and_english_ltr(self):
        spec = json.loads((ROOT / "examples" / "phase3-institute-paper-fixture.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            # E10: Traditional Arabic 16pt profile
            trad_docx = Path(tmp) / "trad.docx"
            r_trad = rtd.convert_to_docx(spec, trad_docx, profile_id="egyptian-thesis-traditional")
            self.assertEqual(r_trad["font_availability_notice"]["requested_arabic_font"], "Traditional Arabic")
            with zipfile.ZipFile(trad_docx) as z:
                xml = z.read("word/document.xml").decode("utf-8")
                self.assertIn("Traditional Arabic", xml)
                self.assertIn('w:szCs w:val="32"', xml)

            # E11: Adobe Arabic notice without bundling binary or claiming installation
            adobe_docx = Path(tmp) / "adobe.docx"
            r_adobe = rtd.convert_to_docx(spec, adobe_docx, profile_id="arabic-adobe-academic")
            self.assertEqual(r_adobe["font_availability_notice"]["requested_arabic_font"], "Adobe Arabic")
            self.assertFalse(r_adobe["font_availability_notice"]["system_checked"])

            # Custom overrides + English LTR APA typography
            en_spec = {
                "creation_approved": True,
                "content_approved": True,
                "genre": "research-paper",
                "language": "en",
                "profile_id": "english-academic-apa",
                "font_overrides": {"body_pt": 11},
                "title": "Synthetic English Test Paper",
                "source_ids": ["S1"],
                "sections": [
                    {"id": "s1", "heading": "1. Introduction", "level": 1, "body": "Synthetic LTR test text."}
                ],
                "references": ["[S1] Synthetic Reference (2026)."],
            }
            en_docx = Path(tmp) / "en_apa.docx"
            r_en = rtd.convert_to_docx(en_spec, en_docx)
            self.assertEqual(r_en["font_availability_notice"]["body_pt"], 11)
            with zipfile.ZipFile(en_docx) as z:
                en_xml = z.read("word/document.xml").decode("utf-8")
                self.assertIn("Times New Roman", en_xml)
                self.assertIn("References", en_xml)

    def test_result_artifact_is_bound_to_run_hash_and_observed_locator(self):
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as folder:
            artifact = Path(folder) / "run.json"
            artifact.write_text('{"run_id":"r1","values":{"mean":4.5,"missing":null}}', encoding="utf-8")
            digest = sha256(artifact.read_bytes()).hexdigest()
            spec = {"result_artifacts": [{"run_id":"r1","path":str(artifact),"sha256":digest}]}
            claim = {"kind":"own-result","run_id":"r1","result_locator":"/values/mean"}
            self.assertEqual(rtd.bind_result_artifacts(spec,[claim]), [{"run_id":"r1","sha256":digest}])
            for locator in ("/values/missing","/values/nonexistent","values/mean"):
                with self.assertRaises(ValueError):
                    rtd.bind_result_artifacts(spec,[{**claim,"result_locator":locator}])
            artifact.write_text('{"run_id":"r1","values":{"mean":9}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                rtd.bind_result_artifacts(spec,[claim])

    def test_refuses_unapproved_or_existing_overwrite(self):
        spec = json.loads((ROOT / "examples" / "phase3-institute-paper-fixture.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            out_docx = Path(tmp) / "existing.docx"
            out_docx.write_bytes(b"original")
            with self.assertRaises(ValueError):
                rtd.convert_to_docx(spec, out_docx)
            bad = dict(spec)
            bad["creation_approved"] = False
            with self.assertRaises(ValueError):
                rtd.convert_to_docx(bad, Path(tmp) / "new.docx")

    def test_bilingual_formatting_keeps_one_numbering_sequence_and_page_start(self):
        from docx import Document
        from docx.oxml.ns import qn

        spec = {
            "creation_approved": True, "content_approved": True, "title": "بحث تجريبي",
            "language": "ar-EG", "title_page": True,
            "target_editor": "cross-editor", "lists": ["contents"],
            "font_overrides": {"locale": "ar-SA"},
            "numbering": {"headings": True, "continuous_pages": {"start": 7, "cover": "hidden_counted"}},
            "sections": [
                {"id": "a", "heading": "المنهج", "content_reviewed": True, "paragraphs": [
                    "English paragraph in an Arabic section.",
                    {"text": "نطاق 2020–2024 مع (GIS).", "direction": "rtl"},
                ]},
                {"id": "b", "heading": "Abstract", "section_break": True, "content_reviewed": True,
                 "body": "فقرة عربية داخل قسم إنجليزي.", "tables": [
                     {"caption": "Comparison by year", "source": "Fixture source", "rows": [
                         ["Category", "Period"], ["الفترة المرجعية", "2020–2024"],
                     ]},
                 ]},
                {"id": "c", "heading": "الملحق", "content_reviewed": True,
                 "blocks": [{"kind": "paragraph", "text": "Appendix prose in English."}]},
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "bilingual.docx"
            receipt = rtd.convert_to_docx(spec, target)
            self.assertEqual(receipt["index_layout"], {"contents": "table"})
            document = Document(target)
            paragraphs = {p.text: p for p in document.paragraphs}
            for text, rtl, alignment in (
                ("English paragraph in an Arabic section.", "0", "left"),
                ("Appendix prose in English.", "0", "left"),
                ("فقرة عربية داخل قسم إنجليزي.", "1", "both"),
            ):
                properties = paragraphs[text]._p.pPr
                self.assertEqual(properties.find(qn("w:bidi")).get(qn("w:val")), rtl)
                self.assertEqual(properties.find(qn("w:jc")).get(qn("w:val")), alignment)
            rtl_paragraph = paragraphs["نطاق 2020–2024 مع (GIS)."]
            self.assertEqual(rtl_paragraph._p.xpath('.//w:r[w:t="2020–2024"]/w:rPr/w:rtl/@w:val'), ["0"])
            self.assertIn("ar-SA", rtl_paragraph._p.xpath("./w:r/w:rPr/w:lang/@w:bidi"))
            caption = paragraphs["Table (): Comparison by year"]
            self.assertEqual(caption._p.xpath("./w:pPr/w:bidi/@w:val"), ["0"])
            self.assertIn("Source: Fixture source", paragraphs)
            self.assertEqual(document.tables[-1].cell(1, 1).paragraphs[0]._p.xpath("./w:pPr/w:jc/@w:val"), ["right"])
            ids = [paragraphs[text]._p.pPr.numPr.numId.val for text in ("المنهج", "Abstract", "الملحق")]
            self.assertEqual(len(set(ids)), 1)
            self.assertEqual([section._sectPr.xpath("./w:pgNumType/@w:start") for section in document.sections], [["7"], [], []])
            self.assertEqual([bool(s.different_first_page_header_footer) for s in document.sections], [True, False, False])

    @unittest.skipUnless(shutil.which("node"), "Node.js required for evidence-gated assembly")
    def test_final_references_are_bound_to_the_rendered_entries(self):
        from docx import Document

        prose = "The proposal follows the fixture protocol (Example, 2024)."
        reference = "Example (2024). Fixture protocol."
        outline = [{"id": "m", "title": "Methods", "level": 1},
                   {"id": "references", "title": "References", "level": 1}]
        spec = {
            "creation_approved": True, "content_approved": True, "title": "Fixture",
            "genre": "research-proposal", "language": "en", "delivery_mode": "final",
            "source_ids": ["S1"], "approved_outline": outline,
            "sections": [{"id": "m", "heading": "Methods", "body": prose}],
            "references": [{"source_id": "S1", "text": reference}],
            "evidence": {
                "document_type": "research-proposal", "outline": outline,
                "sections": [
                    {**outline[0], "content_reviewed": True, "objective_ids": ["o"], "paragraphs": [
                        {"id": "p", "text": prose, "claim_ids": ["c"], "citation_ids": ["S1"],
                         "claim_inventory_reviewed": True},
                    ]},
                    {**outline[1], "content_reviewed": True, "paragraphs": []},
                ],
                "sources": [{"id": "S1", "title": "Fixture protocol", "creator": "Example", "year": "2024",
                             "publisher": "Fixture", "local_source_id": "local:" + "a" * 64,
                             "metadata_verified": True, "publication_status": "NOT_APPLICABLE_REVIEWED",
                             "reference_text": reference}],
                "claims": [{"id": "c", "section_id": "m", "paragraph_id": "p", "kind": "method", "text": prose,
                            "evidence": [{"source_id": "S1", "locator": "Fixture §1", "reviewed": True,
                                          "access": "USER_PROVIDED", "support": "SUPPORTS", "support_summary": "Test"}]}],
                "objectives": [{"id": "o", "text": "Check the layout", "method_section_ids": ["m"]}],
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "approved.docx"
            result = rtd.convert_to_docx(spec, output)
            self.assertEqual(result["evidence_gate"]["status"], "DECLARATIONS_CONSISTENT")
            self.assertIn(reference, [p.text for p in Document(output).paragraphs])
            spec["references"][0]["text"] += " Changed."
            with self.assertRaisesRegex(ValueError, "exact reviewed reference text"):
                rtd.convert_to_docx(spec, root / "wrong.docx")
            self.assertFalse((root / "wrong.docx").exists())

    @unittest.skipUnless(shutil.which("node"), "Node.js required for evidence-gated assembly")
    def test_final_delivery_binds_prose_and_embeds_approved_figure(self):
        from PIL import Image
        from hashlib import sha256

        body = "A question for the planned analysis."
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            image = directory / "figure.png"
            Image.new("RGB", (12, 12), "white").save(image)
            spec = {
                "creation_approved": True, "content_approved": True,
                "genre": "research-proposal", "language": "en", "title": "Synthetic fixture",
                "delivery_mode": "final", "lists": ["contents", "figures"],
                "approved_assets": [{"id": "image", "path": str(image), "sha256": sha256(image.read_bytes()).hexdigest()}],
                "sections": [{"id": "s", "heading": "Method", "blocks": [
                    {"kind": "paragraph", "text": body, "direction": "ltr"},
                    {"kind": "cross_reference", "target": "fig", "mode": "number", "direction": "ltr"},
                    {"kind": "figure", "id": "fig", "asset_id": "image", "caption": "Approved diagram",
                     "source": "Synthetic fixture", "width_cm": 4}
                ]}],
            }
            target = directory / "result.docx"
            with self.assertRaisesRegex(ValueError, "linked evidence"):
                rtd.convert_to_docx(spec, target)
            self.assertFalse(target.exists())
            spec["evidence"] = {
                "document_type": "research-proposal", "outline": [{"id": "s", "title": "Method", "level": 1}],
                "sections": [{"id": "s", "title": "Method", "level": 1, "content_reviewed": True,
                              "objective_ids": ["o"], "paragraphs": [{"id": "p", "text": body, "claim_ids": ["c"],
                              "citation_ids": [], "claim_inventory_reviewed": True}]}],
                "sources": [],
                "objectives": [{"id": "o", "text": "Plan the analysis", "method_section_ids": ["s"]}],
                "claims": [{"id": "c", "section_id": "s", "paragraph_id": "p", "text": body, "kind": "own-result"}],
            }
            self.assertEqual(rtd.convert_to_docx(spec, target)["status"], "BLOCKED")
            self.assertFalse(target.exists())
            spec["evidence"]["claims"][0]["kind"] = "research-question"
            result = rtd.convert_to_docx(spec, target)
            self.assertEqual(result["evidence_gate"]["status"], "DECLARATIONS_CONSISTENT")
            self.assertEqual(result["native_rendering"], "NOT_RUN")
            with zipfile.ZipFile(target) as doc:
                self.assertTrue(any(name.startswith("word/media/") for name in doc.namelist()))
                xml = doc.read("word/document.xml").decode("utf-8")
                for token in ("Approved diagram", "SEQ Figure", "REF SIRAG_", 'TOC \\c "Figure"'):
                    self.assertIn(token, xml)
            spec["sections"][0]["blocks"][0]["text"] += " Changed."
            with self.assertRaisesRegex(ValueError, "exact ordered paragraphs"):
                rtd.convert_to_docx(spec, directory / "stale.docx")


if __name__ == "__main__":
    unittest.main()

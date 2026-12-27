"""Tests for SIRAG Reviewer 3-File Pipeline, per-paragraph RTL/LTR bidi, fixed bilingual legend,
non-overlapping drawing normalization, repeating table headers, and Was->Now margin comments."""
from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from docx_review import NS, digest, load_main, tag  # noqa: E402
from unified_docx_review import CATEGORY_PALETTE, run_unified_review  # noqa: E402


CONTENT_TYPES = b"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

RELS = b"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

DOC_RELS = b"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>"""


def _write_docx(path: Path, body_xml: str) -> None:
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
        f"<w:body>{body_xml}<w:sectPr/></w:body></w:document>"
    ).encode("utf-8")
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("word/_rels/document.xml.rels", DOC_RELS)
        z.writestr("word/document.xml", doc_xml)


class TestReviewerThreeFilePipelineAndBidi(unittest.TestCase):
    def test_diagnostic_color_matches_comment_label_and_exact_anchor(self):
        from docx import Document
        from lxml import etree

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, diagnostic = root / "source.docx", root / "diagnostic.docx"
            text = "ومن الجدير بالذكر أن التحليل يهدف الى وصف البيانات."
            document = Document()
            document.add_paragraph(text)
            document.save(source)
            report = run_unified_review(source, mode="red-comments", target=diagnostic,
                                        color_by_category=True, categories=["spelling", "padding"])
            self.assertEqual(report["marked_count"], 2)
            with zipfile.ZipFile(diagnostic) as package:
                body = load_main(package).find(tag("body"))
                para = body.findall(tag("p"))[-1]
                self.assertEqual("".join(para.xpath(".//w:t/text()", namespaces=NS)), text)
                comments = etree.fromstring(package.read("word/comments.xml"))
                spans = []
                for start in para.findall(tag("commentRangeStart")):
                    cid = start.get(tag("id"))
                    runs = []
                    for sibling in start.itersiblings():
                        if sibling.tag == tag("commentRangeEnd") and sibling.get(tag("id")) == cid:
                            break
                        if sibling.tag == tag("r"):
                            runs.append(sibling)
                    note_color = comments.xpath("./w:comment[@w:id=$cid]/w:p[1]/w:r[1]/w:rPr/w:color/@w:val",
                                               namespaces=NS, cid=cid)
                    self.assertEqual(len(note_color), 1)
                    for run in runs:
                        self.assertEqual(run.find("w:rPr/w:color", NS).get(tag("val")), note_color[0])
                    anchor = "".join(run.findtext(tag("t"), "") for run in runs)
                    spans.append((anchor, note_color[0], all(run.find("w:rPr/w:strike", NS) is not None for run in runs)))
                self.assertCountEqual(spans, [("الى", "C00000", False), ("ومن الجدير بالذكر أن ", "7C3AED", True)])
            applied = root / "applied.docx"
            run_unified_review(source, mode="applied-formatted-comments", target=applied,
                               approved=True, categories=["spelling", "padding"])
            with zipfile.ZipFile(applied) as package:
                body = load_main(package).find(tag("body"))
                para = body.findall(tag("p"))[0]
                comments = etree.fromstring(package.read("word/comments.xml"))
                deletion = next(c for c in comments if "حُذف" in "".join(c.xpath(".//w:t/text()", namespaces=NS)))
                start = next(el for el in para.findall(tag("commentRangeStart")) if el.get(tag("id")) == deletion.get(tag("id")))
                self.assertEqual(start.getnext().findtext(tag("t")), "التحليل")

    def test_three_file_pipeline_bilingual_abstracts_tables_drawings_and_was_now_comments(self):
        body_xml = (
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>الملخص</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>تهدف الدراسة الى تحليل الغطاء الارضي في منطقة EPSG:32636 وفق بيانات 2024 </w:t></w:r>'
            '<w:r><w:rPr><w:color w:val="1D4ED8"/></w:rPr><w:t>(الأحمد، 2023)</w:t></w:r><w:r><w:t>.</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Abstract</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>This study analyzes land-cover dynamics in the Nile Delta using Sentinel-2 imagery.</w:t></w:r></w:p>'
            '<w:p><w:r><w:drawing><wp:anchor behindDoc="1" allowOverlap="1"><wp:wrapNone/></wp:anchor></w:drawing></w:r></w:p>'
            '<w:tbl>'
            '  <w:tr><w:tc><w:p><w:r><w:t>السنة</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>المساحة</w:t></w:r></w:p></w:tc></w:tr>'
            '  <w:tr><w:tc><w:p><w:r><w:t>2024</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>125 كم²</w:t></w:r></w:p></w:tc></w:tr>'
            '</w:tbl>'
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src = tmp_dir / "thesis.docx"
            _write_docx(src, body_xml)
            src_sha = digest(src)

            # FILE 1: Diagnostic color-coded + comments + Arabic RTL legend with samples, original text untouched
            f1 = tmp_dir / "file1_colored_comments.docx"
            r1 = run_unified_review(
                src,
                mode="red-comments",
                target=f1,
                categories=["spelling", "grammar", "punctuation"],
                color_by_category=True,
                author_by_category=True,
            )
            self.assertEqual(r1["original_text_preserved"], True)
            self.assertGreaterEqual(r1["marked_count"], 1)
            with zipfile.ZipFile(f1) as z1:
                root1 = load_main(z1)
                doc1_txt = "".join(root1.xpath(".//w:t/text()", namespaces=NS))
                self.assertIn("مفتاح ألوان المراجعة", doc1_txt)
                self.assertIn("مثال بالعربية", doc1_txt)
                self.assertIn("الى", doc1_txt)  # Original wording untouched
                self.assertIn("word/comments.xml", z1.namelist())
                # File 1 MUST NOT modify original drawing wrap (layout untouched)
                anchors1 = root1.xpath(".//*[local-name()='anchor']")
                self.assertEqual(anchors1[0].get("behindDoc"), "1")

            # FILE 2: Applied + Academically Formatted + 'كان ← أصبح' comments, NO inline colors, NO legend
            f2 = tmp_dir / "file2_applied_formatted_comments.docx"
            r2 = run_unified_review(
                src,
                mode="applied-formatted-comments",
                target=f2,
                categories=["spelling", "grammar", "punctuation"],
                approved=True,
                author_by_category=True,
            )
            self.assertEqual(r2["workflow_stage"], "file_2_applied_formatted_comments")
            self.assertEqual(r2["inline_colors_present"], False)
            self.assertEqual(r2["comments_format"], "was_to_now")
            self.assertGreaterEqual(r2["applied_count"], 1)
            self.assertGreaterEqual(r2["citations_normalized_to_black_count"], 1)
            self.assertEqual(r2["academic_formatting"]["tables_formatted"], 1)
            self.assertGreaterEqual(r2["academic_formatting"]["drawings_normalized"], 1)

            with zipfile.ZipFile(f2) as z2:
                root2 = load_main(z2)
                doc2_txt = "".join(root2.xpath(".//w:t/text()", namespaces=NS))
                self.assertNotIn("مفتاح ألوان المراجعة", doc2_txt)
                self.assertIn("إلى", doc2_txt)
                self.assertNotIn("الى", doc2_txt)
                # Classic word/comments.xml contains 'كان ← أصبح'
                self.assertIn("word/comments.xml", z2.namelist())
                c2_xml = z2.read("word/comments.xml").decode("utf-8")
                self.assertIn("كان ← أصبح", c2_xml)
                # Per-paragraph RTL/LTR check: Arabic abstract is RTL (1), English Abstract & body are LTR (0)
                body_ps = root2.find(tag("body")).findall(tag("p"))
                self.assertEqual(body_ps[0].find("w:pPr/w:bidi", NS).get(tag("val")), "1")
                self.assertEqual(body_ps[1].find("w:pPr/w:bidi", NS).get(tag("val")), "1")
                self.assertEqual(body_ps[2].find("w:pPr/w:bidi", NS).get(tag("val")), "0")
                self.assertEqual(body_ps[3].find("w:pPr/w:bidi", NS).get(tag("val")), "0")
                # Drawing normalized to non-overlapping wrapTopAndBottom with keepNext
                anchors2 = root2.xpath(".//*[local-name()='anchor']")
                self.assertEqual(anchors2[0].get("behindDoc"), "0")
                self.assertEqual(anchors2[0].get("allowOverlap"), "0")
                self.assertTrue(anchors2[0].xpath(".//*[local-name()='wrapTopAndBottom']"))
                self.assertIsNotNone(body_ps[4].find("w:pPr/w:keepNext", NS))
                # Table has bidiVisual, tblHeader on row 0, cantSplit on row 1
                tbl2 = root2.find(tag("body")).findall(tag("tbl"))[0]
                self.assertIsNotNone(tbl2.find("w:tblPr/w:bidiVisual", NS))
                rows2 = tbl2.findall(tag("tr"))
                self.assertIsNotNone(rows2[0].find("w:trPr/w:tblHeader", NS))
                self.assertIsNotNone(rows2[1].find("w:trPr/w:cantSplit", NS))

            # FILE 3: Clean final formatted copy (NO comments, NO colors, full formatting preserved)
            f3 = tmp_dir / "file3_clean_final.docx"
            r3 = run_unified_review(
                src,
                mode="clean-revised-copy",
                target=f3,
                categories=["spelling", "grammar", "punctuation"],
                approved=True,
                format_academically=True,
            )
            self.assertEqual(r3["deliverable_profile"], "clean-revised-copy")
            self.assertGreaterEqual(r3["applied_count"], 1)
            self.assertEqual(r3["academic_formatting"]["tables_formatted"], 1)
            with zipfile.ZipFile(f3) as z3:
                self.assertNotIn("word/comments.xml", z3.namelist())
                root3 = load_main(z3)
                body_ps3 = root3.find(tag("body")).findall(tag("p"))
                self.assertEqual(body_ps3[0].find("w:pPr/w:bidi", NS).get(tag("val")), "1")
                self.assertEqual(body_ps3[2].find("w:pPr/w:bidi", NS).get(tag("val")), "0")
                self.assertEqual(body_ps3[3].find("w:pPr/w:bidi", NS).get(tag("val")), "0")

            # Original file untouched
            self.assertEqual(digest(src), src_sha)

    def test_english_manuscript_gets_the_same_bilingual_first_page(self):
        body_xml = (
            '<w:p><w:r><w:t>This paper evaluates coastal erosion using satellite imagery.</w:t></w:r></w:p>'
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src = tmp_dir / "paper_en.docx"
            _write_docx(src, body_xml)
            f1 = tmp_dir / "paper_en_file1.docx"
            extra = [
                {
                    "finding_id": "P000-F001",
                    "category": "spelling",
                    "classification": "CONFIRMED_ERROR",
                    "rule_id": "EN-SP-01",
                    "original": "evaluates",
                    "suggestion": "assesses",
                    "rationale": "Preferred disciplinary verb.",
                    "location": {"paragraph_index": 0, "start": 11, "end": 20},
                }
            ]
            result = run_unified_review(
                src,
                mode="red-comments",
                target=f1,
                categories=["spelling"],
                extra_findings=extra,
                author_by_category=True,
                legend_language="en",
            )
            self.assertEqual(result["legend_language"], "ar-en")
            self.assertEqual(result["legend_categories"], list(CATEGORY_PALETTE))
            with zipfile.ZipFile(f1) as z1:
                root1 = load_main(z1)
                doc_txt = "".join(root1.xpath(".//w:t/text()", namespaces=NS))
                self.assertIn("Review Color Key", doc_txt)
                self.assertIn("مفتاح ألوان المراجعة", doc_txt)
                self.assertIn("English example", doc_txt)
                self.assertIn("مثال بالعربية", doc_txt)
                body = root1.find(tag("body"))
                legend_tbl = body.find(tag("tbl"))
                rows = legend_tbl.findall(tag("tr"))
                self.assertEqual(len(rows), len(CATEGORY_PALETTE) + 1)
                for row, info in zip(rows[1:], CATEGORY_PALETTE.values()):
                    english, swatch, arabic = row.findall(tag("tc"))
                    self.assertEqual(english.xpath("string(w:p/w:pPr/w:bidi/@w:val)", namespaces=NS), "0")
                    self.assertEqual(arabic.xpath("string(w:p/w:pPr/w:bidi/@w:val)", namespaces=NS), "1")
                    self.assertEqual(english.xpath("string(w:p/w:r/w:t)", namespaces=NS), info["label_en"])
                    self.assertEqual(arabic.xpath("string(w:p/w:r/w:t)", namespaces=NS), info["label_ar"])
                    self.assertEqual(swatch.xpath("string(.//w:color/@w:val)", namespaces=NS), info["color"])
                cover_end = body.xpath("./w:p[w:pPr/w:sectPr]", namespaces=NS)[0]
                self.assertEqual(cover_end.xpath("string(./w:pPr/w:sectPr/w:type/@w:val)", namespaces=NS), "nextPage")
                self.assertEqual(cover_end.getnext().xpath("string(./w:r[1]/w:t)", namespaces=NS), "This paper ")
                anchors = cover_end.getnext().xpath("./w:r[w:t='evaluates']/w:rPr/w:color/@w:val", namespaces=NS)
                self.assertEqual(anchors, ["C00000"])
                comments = z1.read("word/comments.xml").decode("utf-8")
                self.assertIn("Original → Suggestion", comments)
                self.assertIn("Preferred disciplinary verb.", comments)

    def test_finalizes_exact_file_two_and_removes_comment_stories(self):
        from docx import Document
        from lxml import etree

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.docx"
            diagnostic, applied, clean = (root / f"stage{i}.docx" for i in range(1, 4))
            document = Document()
            document.add_paragraph("تهدف الدراسة الى التحليل وفق بيانات 2024.")
            claim = "تثبت النتائج وجود علاقة سببية في منطقة الدراسة."
            document.add_paragraph(claim)
            header = document.sections[0].header.paragraphs[0]
            header.style = "Header"
            header_run = header.add_run("Header text preserved")
            document.add_comment(header_run, "Earlier reviewer note in a separate story.", author="Supervisor")
            document.save(original)
            original_hash = digest(original)
            arguments = {
                "categories": ["spelling", "methodology"],
                "extra_findings": [{
                    "location": {"paragraph_index": 1, "start": 0, "end": len(claim)},
                    "category": "methodology", "classification": "SCIENTIFIC_REVIEW", "original": claim,
                    "suggestion": "ارتبط المتغيران في المنطقة المدروسة.", "rationale": "راجع سند الاستدلال السببي.",
                    "rule_id": "FIXTURE-METHOD", "detector": "fixture",
                }],
            }
            run_unified_review(original, mode="red-comments", target=diagnostic, color_by_category=True, **arguments)
            result = run_unified_review(original, mode="applied-formatted-comments", target=applied, approved=True, **arguments)
            self.assertEqual(result["applied_count"], 1)
            self.assertEqual(result["deferred_count"], 1)
            applied_hash = digest(applied)
            with self.assertRaisesRegex(ValueError, "SHA-256 differs"):
                run_unified_review(applied, mode="clean-revised-copy", target=clean, approved=True,
                                   expected_sha256=original_hash, finalize_applied=True)
            with self.assertRaisesRegex(ValueError, "File 2"):
                run_unified_review(diagnostic, mode="clean-revised-copy", target=clean, approved=True,
                                   expected_sha256=digest(diagnostic), finalize_applied=True)
            result = run_unified_review(applied, mode="clean-revised-copy", target=clean, approved=True,
                                        expected_sha256=applied_hash, finalize_applied=True)
            self.assertGreaterEqual(result["review_comment_markers_removed"], 9)
            with zipfile.ZipFile(applied) as source, zipfile.ZipFile(clean) as target:
                comments = source.read("word/comments.xml").decode("utf-8")
                self.assertEqual(comments.count("كان ← أصبح"), 1)
                self.assertIn("راجع سند الاستدلال السببي", comments)
                self.assertFalse(any("comments" in name.lower() for name in target.namelist()))
                for name in ("word/document.xml", "word/header1.xml"):
                    markup = etree.fromstring(target.read(name))
                    self.assertFalse(markup.xpath(".//w:commentReference|.//w:commentRangeStart|.//w:commentRangeEnd", namespaces=NS))
                    self.assertEqual(markup.xpath(".//w:t/text()", namespaces=NS),
                                     etree.fromstring(source.read(name)).xpath(".//w:t/text()", namespaces=NS))
                self.assertEqual(target.read("word/styles.xml"), source.read("word/styles.xml"))
            self.assertEqual([p.text for p in Document(clean).paragraphs], ["تهدف الدراسة إلى التحليل وفق بيانات 2024.", claim])
            self.assertEqual(digest(original), original_hash)
            self.assertEqual(digest(applied), applied_hash)

    def test_pending_native_revisions_block_finalization_and_empty_review_stays_valid(self):
        from docx import Document

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.docx"
            document = Document()
            document.add_paragraph("تهدف الدراسة الى التحليل.")
            document.save(original)
            interactive = root / "tracked.docx"
            receipt = run_unified_review(original, mode="track-and-comments", target=interactive, categories=["spelling"])
            final = root / "submission.docx"
            with self.assertRaisesRegex(ValueError, "Resolve existing tracked revisions"):
                run_unified_review(interactive, mode="clean-revised-copy", target=final, approved=True,
                                   expected_sha256=receipt["output_sha256"], finalize_applied=True)
            self.assertFalse(final.exists())
            no_findings = root / "no-findings.docx"
            result = run_unified_review(original, mode="red-comments", target=no_findings,
                                        categories=["methodology"], color_by_category=True)
            self.assertEqual(result["marked_count"], 0)
            with zipfile.ZipFile(no_findings) as package:
                self.assertFalse(any("comments" in name.lower() for name in package.namelist()))
                self.assertNotIn(b"comments", package.read("word/_rels/document.xml.rels"))
                output = load_main(package)
                cover_end = output.xpath("./w:body/w:p[w:pPr/w:sectPr]", namespaces=NS)[0]
                self.assertEqual(len(output.xpath("./w:body/w:tbl[1]/w:tr", namespaces=NS)), len(CATEGORY_PALETTE) + 1)
                self.assertEqual("".join(cover_end.getnext().xpath("./w:r/w:t/text()", namespaces=NS)), "تهدف الدراسة الى التحليل.")


if __name__ == "__main__":
    unittest.main()

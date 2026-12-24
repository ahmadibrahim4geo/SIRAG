"""Tests for bilingual Word styles, BiDi alignment (Word 16 Phase 0), and reference sorting."""
import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
HAS_DOCX = all(importlib.util.find_spec(x) for x in ("docx", "lxml", "PIL"))


@unittest.skipUnless(HAS_DOCX, "Optional Word libraries unavailable")
class AcademicStylesRtlTests(unittest.TestCase):
    def _base_spec(self):
        return {
            "creation_approved": True,
            "content_approved": True,
            "genre": "research-paper",
            "language": "ar",
            "profile_id": "fallback_ar",
            "title": "دراسة تجريبية ثنائية اللغة",
            "lists": ["contents", "tables"],
            "sections": [
                {
                    "id": "abs-ar",
                    "role": "abstract_ar",
                    "heading": "الملخص",
                    "level": 1,
                    "body": "يتناول هذا الملخص نظم المعلومات الجغرافية (GIS) مع التحقق من المحاذاة العربية https://doi.org/10.1234/test.2026.",
                },
                {
                    "id": "abs-en",
                    "role": "abstract_en",
                    "direction": "ltr",
                    "heading": "Abstract",
                    "level": 1,
                    "body": "This English abstract must remain strictly LTR inside an Arabic research paper.",
                },
                {
                    "id": "intro",
                    "heading": "المقدمة",
                    "level": 1,
                    "body": "فقرة عربية تحتوي على مصطلح GIS ونسبة 12.5%.",
                    "tables": [
                        {
                            "caption": "جدول اختباري",
                            "source": "بيانات اختبارية",
                            "rows": [["البند", "القيمة"], ["أ", "10"], ["ب", "20"]],
                        }
                    ],
                },
            ],
        }

    def test_styles_xml_and_bilingual_abstract_alignment(self):
        import rigor_to_docx as rtd
        from docx_review import NS
        from lxml import etree

        spec = self._base_spec()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "bilingual.docx"
            res = rtd.convert_to_docx(spec, out)
            self.assertEqual(res["status"], "PARTIAL")
            with zipfile.ZipFile(out) as z:
                styles = etree.fromstring(z.read("word/styles.xml"))
                doc = etree.fromstring(z.read("word/document.xml"))
                settings = etree.fromstring(z.read("word/settings.xml"))

                style_ids = {el.get(f"{{{NS['w']}}}styleId") for el in styles.findall("w:style", NS)}
                for expected in (
                    "Normal",
                    "SIRAGBodyEN",
                    "Title",
                    "SIRAGTitleEN",
                    "SIRAGFrontHeading",
                    "Heading1",
                    "SIRAGHeadingEN1",
                    "SIRAGAbstractHeadingAR",
                    "SIRAGAbstractHeadingEN",
                    "Caption",
                    "SIRAGCaptionTable",
                    "SIRAGCaptionFigure",
                    "SIRAGCaptionMap",
                    "SIRAGCaptionPhoto",
                    "SIRAGCaptionSatellite",
                    "SIRAGVisualSource",
                    "SIRAGReferenceAR",
                    "SIRAGReferenceEN",
                ):
                    self.assertIn(expected, style_ids)

                # No theme overrides left on docDefaults, SIRAG/managed styles, or document.xml
                managed_ids = (
                    "Normal", "Title", "Caption",
                    "Heading1", "Heading2", "Heading3", "Heading4", "Heading5", "Heading6", "Heading7", "Heading8", "Heading9",
                    "SIRAGBodyEN", "SIRAGTitleEN", "SIRAGFrontHeading",
                    "SIRAGHeadingEN1", "SIRAGHeadingEN2", "SIRAGHeadingEN3",
                    "SIRAGAbstractHeadingAR", "SIRAGAbstractHeadingEN",
                    "SIRAGCaptionTable", "SIRAGCaptionFigure", "SIRAGCaptionMap", "SIRAGCaptionPhoto",
                    "SIRAGCaptionChart", "SIRAGCaptionPlate", "SIRAGCaptionEquation", "SIRAGCaptionAppendix", "SIRAGCaptionSatellite",
                    "SIRAGVisualSource", "SIRAGReferenceAR", "SIRAGReferenceEN",
                    "SIRAGReferenceSectionAR", "SIRAGReferenceSectionEN",
                )
                for attr in ("asciiTheme", "hAnsiTheme", "csTheme", "cstheme", "eastAsiaTheme"):
                    self.assertEqual(styles.xpath(f"count(./w:docDefaults//w:rFonts[@w:{attr}])", namespaces=NS), 0, f"docDefaults.{attr}")
                    for sid in managed_ids:
                        self.assertEqual(styles.xpath(f'count(./w:style[@w:styleId="{sid}"]//w:rFonts[@w:{attr}])', namespaces=NS), 0, f"{sid}.{attr}")
                    self.assertEqual(doc.xpath(f"count(.//w:rFonts[@w:{attr}])", namespaces=NS), 0, f"doc.{attr}")

                # compatibilityMode=15 set explicitly
                modes = settings.xpath('.//w:compatSetting[@w:name="compatibilityMode"]/@w:val', namespaces=NS)
                self.assertEqual(modes, ["15"])

                # Word 16 Phase 0 invariant: NO w:jc="right" on any w:bidi="1" paragraph
                bad_jc = doc.xpath('.//w:pPr[w:bidi/@w:val="1" and w:jc/@w:val="right"]', namespaces=NS)
                self.assertEqual(bad_jc, [])

                # Check Abstract EN heading is LTR/left and Arabic Abstract heading is RTL/start
                ar_abs = doc.xpath('.//w:p[w:pPr/w:pStyle/@w:val="SIRAGAbstractHeadingAR"]', namespaces=NS)
                en_abs = doc.xpath('.//w:p[w:pPr/w:pStyle/@w:val="SIRAGAbstractHeadingEN"]', namespaces=NS)
                self.assertEqual(len(ar_abs), 1)
                self.assertEqual(len(en_abs), 1)
                self.assertEqual(ar_abs[0].xpath("./w:pPr/w:bidi/@w:val", namespaces=NS), ["1"])
                self.assertEqual(ar_abs[0].xpath("./w:pPr/w:jc/@w:val", namespaces=NS), ["start"])
                self.assertEqual(en_abs[0].xpath("./w:pPr/w:bidi/@w:val", namespaces=NS), ["0"])
                self.assertEqual(en_abs[0].xpath("./w:pPr/w:jc/@w:val", namespaces=NS), ["left"])

                # Table header has tblHeader, body rows have cantSplit
                self.assertEqual(len(doc.xpath(".//w:tbl/w:tr[1]/w:trPr/w:tblHeader", namespaces=NS)), 1)
                self.assertEqual(len(doc.xpath(".//w:tbl/w:tr[position()>1]/w:trPr/w:cantSplit", namespaces=NS)), 2)

                # URL inside Arabic abstract is placed in an isolated w:rtl="0" run
                url_rtl = doc.xpath('.//w:r[contains(w:t, "https://doi.org")]/w:rPr/w:rtl/@w:val', namespaces=NS)
                self.assertEqual(url_rtl, ["0"])

    def test_abstract_en_excluded_from_toc_sets_outline_lvl_9(self):
        import rigor_to_docx as rtd
        from docx_review import NS
        from lxml import etree

        spec = self._base_spec()
        spec["abstract_en_in_toc"] = False
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "no_en_abs_toc.docx"
            rtd.convert_to_docx(spec, out)
            with zipfile.ZipFile(out) as z:
                styles = etree.fromstring(z.read("word/styles.xml"))
                en_style = styles.xpath('./w:style[@w:styleId="SIRAGAbstractHeadingEN"]', namespaces=NS)[0]
                self.assertEqual(en_style.xpath("./w:basedOn/@w:val", namespaces=NS), ["Normal"])
                self.assertEqual(en_style.xpath("./w:pPr/w:outlineLvl/@w:val", namespaces=NS), ["9"])

    def test_reference_sorting_grouping_and_audit(self):
        from academic_docx_styles import sort_and_group_references

        refs = [
            {"type": "book", "lang": "ar", "author": "الزهراء، محمد", "year": "2020", "title": "الجيومورفولوجيا"},
            {"type": "book", "lang": "ar", "author": "أحمد، علي", "year": "2021", "title": "مناخ مصر"},
            {"type": "book", "lang": "ar", "author": "أحمد، علي", "year": "2021", "title": "البيئة الصحراوية"},
            {"type": "article", "lang": "ar", "author": "بدر، سالم", "year": "2019", "title": "تحليل مكاني", "journal": "المجلة الجغرافية"},
            {"type": "article", "lang": "en", "author": "Smith, J.", "year": "2022", "title": "Urban heat", "journal": "GIS Journal"},
            {"type": "website", "lang": "en", "author": "NASA", "title": "Earthdata", "url": "https://earthdata.nasa.gov"},
            {"type": "book", "lang": "ar", "author": "أحمد، علي", "year": "2021", "title": "مناخ مصر"},  # duplicate
        ]
        res = sort_and_group_references(refs, layout="arabic_then_foreign", grouping="by_type", ignore_al=True)
        self.assertEqual(len(res["audit"]["duplicates"]), 1)
        # Missing year flagged for NASA website without inventing it
        self.assertTrue(any("year" in m["missing"] for m in res["audit"]["missing_fields"]))
        # Arabic appears before foreign, foreign before websites
        langs_order = [s["lang"] if s["group"] != "websites" else "url" for s in res["sections"]]
        self.assertEqual(langs_order, ["ar", "ar", "en", "url"])
        # Same author + same year gets Arabic suffixes
        ar_books = [s for s in res["sections"] if s["lang"] == "ar" and s["group"] == "books"][0]["entries"]
        self.assertTrue(ar_books[0]["text"].startswith("أحمد، علي."))
        self.assertEqual(ar_books[0]["year_suffix"], "2021أ")
        self.assertEqual(ar_books[1]["year_suffix"], "2021ب")
        # ignore_al sorts "الزهراء" after "أحمد" properly
        self.assertTrue(ar_books[-1]["text"].startswith("الزهراء"))
        # year_suffix injected directly into rendered bibliography text
        self.assertIn("(2021أ)", ar_books[0]["text"])
        self.assertIn("(2021ب)", ar_books[1]["text"])

    def test_specialized_reference_types_numbering_emphasis_and_crosscheck(self):
        import rigor_to_docx as rtd
        from academic_docx_styles import audit_in_text_vs_references, sort_and_group_references
        from docx_review import NS
        from lxml import etree

        refs = [
            {"type": "newspaper", "lang": "ar", "title": "أزمة المياه في الدلتا", "newspaper": "الأهرام", "date": "2024-05-10"},
            {"type": "satellite", "lang": "en", "satellite": "Landsat 9", "sensor": "OLI-2", "capture_date": "2025-03-01", "resolution": "30m", "provider": "USGS"},
            {"type": "map", "lang": "ar", "agency": "الهيئة المصرية العامة للمساحة", "year": "2020", "title": "خريطة أسوان", "scale": "1:50000", "sheet": "NG36"},
            {"type": "chapter", "lang": "en", "author": "Ali, M.", "year": "2022", "title": "Urban sprawl", "editor": "Hassan, A.", "book_title": "Nile Cities", "pages": "45-68"},
            {"type": "report", "lang": "ar", "agency": "الجهاز المركزي للتعبئة العامة", "year": "2023", "title": "التقرير السنوي"},
            {"type": "conference", "lang": "en", "author": "Nour, K.", "year": "2024", "title": "Flood mapping", "conference": "GIS Conf"},
            {"type": "book", "lang": "ar", "author": "خالد، عمر", "year": "2021", "title": "أسس الخرائط"},
            {"type": "book", "lang": "ar", "author": "خالد، عمر", "year": "2021", "title": "الجغرافيا الطبيعية"},
            {"type": "map", "lang": "ar", "agency": "جهة"},  # missing year, title, scale
        ]
        res = sort_and_group_references(refs, layout="arabic_then_foreign", grouping="by_type")
        self.assertTrue(any("scale" in m["missing"] and "title" in m["missing"] for m in res["audit"]["missing_fields"]))
        all_txt = " ".join(e["text"] for s in res["sections"] for e in s["entries"])
        self.assertIn("الأهرام", all_txt)
        self.assertIn("OLI-2", all_txt)
        self.assertIn("1:50000", all_txt)
        self.assertIn("Nile Cities", all_txt)
        self.assertIn("(2021أ)", all_txt)
        self.assertIn("(2021ب)", all_txt)

        # In-text cross-check catches missing bibliography & uncited reference
        xref = audit_in_text_vs_references(
            ["أشارت دراسة (خالد، 2021أ) وكذلك (سمير، 2018) إلى الظاهرة [SRC-MISSING]."],
            res["sections"],
        )
        self.assertIn("[SRC-MISSING]", xref["missing_in_bibliography"])
        self.assertTrue(any("سمير" in x for x in xref["missing_in_bibliography"]))
        self.assertTrue(len(xref["uncited_references"]) >= 1)

        # Full preset geography_thesis emits real Word auto-numbering "%1-" restarting per group + bold title
        spec = {
            "creation_approved": True,
            "content_approved": True,
            "genre": "thesis",
            "language": "ar",
            "preset": "geography_thesis",
            "reference_title_emphasis": "bold",
            "title": "اختبار قالب الرسالة",
            "sections": [
                {"id": "s1", "heading": "المقدمة", "level": 1, "body": "إحالة إلى (خالد، 2021أ)."},
            ],
            "references": refs[:-1],
        }
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "thesis_refs.docx"
            r = rtd.convert_to_docx(spec, out)
            self.assertIn("uncited_references", r["font_availability_notice"]["reference_audit"])
            with zipfile.ZipFile(out) as z:
                doc = etree.fromstring(z.read("word/document.xml"))
                num = etree.fromstring(z.read("word/numbering.xml"))
                lvl_texts = num.xpath(".//w:lvlText/@w:val", namespaces=NS)
                self.assertIn("%1-", lvl_texts)
                # Multiple distinct numIds => restart from 1 per group
                ref_num_ids = set(doc.xpath('.//w:p[w:pPr/w:pStyle/@w:val="SIRAGReferenceAR" or w:pPr/w:pStyle/@w:val="SIRAGReferenceEN"]/w:pPr/w:numPr/w:numId/@w:val', namespaces=NS))
                self.assertGreaterEqual(len(ref_num_ids), 3)
                # Bold title run applied
                bold_titles = doc.xpath('.//w:p[w:pPr/w:pStyle/@w:val="SIRAGReferenceAR"]/w:r[w:rPr/w:bCs]/w:t/text()', namespaces=NS)
                self.assertTrue(any("أسس الخرائط" in t for t in bold_titles))

    def test_footnotes_section_break_transliteration_qa_and_diff_manifest(self):
        import rigor_to_docx as rtd
        from academic_docx import audit, format_document
        from academic_docx_styles import suggest_transliteration
        from docx import Document
        from docx_review import NS
        from lxml import etree

        tr = suggest_transliteration("أحمد محمد الجغرافي")
        self.assertEqual(tr["status"], "SUGGESTION_REQUIRES_REVIEW")
        self.assertFalse(tr["auto_applied"])
        self.assertIn("al-", tr["suggested"])

        spec = {
            "creation_approved": True,
            "content_approved": True,
            "genre": "thesis",
            "language": "ar",
            "workflow_mode": "guide_format",
            "conflicts_with_template": "Researcher requested single reference list",
            "proofread_headings_and_sources": True,
            "include_transliteration_suggestions": True,
            "title": "اختبار الميزات المتقدمة",
            "sections": [
                {
                    "id": "s1",
                    "heading": "المقدمة",
                    "level": 1,
                    "blocks": [
                        {
                            "kind": "paragraph",
                            "direction": "rtl",
                            "text": "نص عربي مع هامش سفلي حقيقي.",
                            "footnotes": [{"text": "هامش تفسيري تجريبي مع رابط https://example.org", "direction": "rtl"}],
                        }
                    ],
                },
                {
                    "id": "app-en",
                    "heading": "Appendix A: English Data Notes",
                    "level": 1,
                    "direction": "ltr",
                    "section_break": True,
                    "body": "Standalone LTR section inside an Arabic thesis.",
                },
                {
                    "id": "s2",
                    "heading": "إعتمادًا على بيانات قديمه",
                    "level": 1,
                    "body": "عودة إلى الاتجاه العربي.",
                },
            ],
            "references": [
                {"type": "book", "lang": "ar", "author": "الزهراء، محمد", "year": "2020", "title": "مبادئ الجيومورفولوجيا"},
            ],
        }
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "advanced.docx"
            res = rtd.convert_to_docx(spec, out)
            self.assertEqual(res["workflow_mode"], "guide_format")
            self.assertIn("precedence_warning", res["font_availability_notice"])
            self.assertIn("transliteration_suggestions", res["font_availability_notice"]["reference_audit"])
            self.assertIn("linguistic_audit", res)
            self.assertEqual(res["linguistic_audit"]["mode"], "report_only_no_auto_edit")
            self.assertGreaterEqual(res["linguistic_audit"]["flagged_items"], 1)

            with zipfile.ZipFile(out) as z:
                self.assertIn("word/footnotes.xml", z.namelist())
                fns = etree.fromstring(z.read("word/footnotes.xml"))
                self.assertEqual(fns.xpath('.//w:footnote[@w:id="1"]/@w:id', namespaces=NS), ["1"])
                doc = etree.fromstring(z.read("word/document.xml"))
                self.assertEqual(doc.xpath('.//w:footnoteReference/@w:id', namespaces=NS), ["1"])
                # Verify 3 sectPrs: RTL doc, LTR standalone appendix (no bidi=1), RTL return
                sect_prs = doc.xpath(".//w:sectPr", namespaces=NS)
                self.assertEqual(len(sect_prs), 3)
                self.assertEqual(sect_prs[0].xpath("./w:bidi/@w:val", namespaces=NS), ["1"])
                self.assertEqual(sect_prs[1].xpath("./w:bidi/@w:val", namespaces=NS), [])
                self.assertEqual(sect_prs[2].xpath("./w:bidi/@w:val", namespaces=NS), ["1"])

            # Verify formatting_diff_manifest on academic_docx.format_document
            src = Path(d) / "src.docx"
            dst = Path(d) / "dst.docx"
            dd = Document()
            dd.add_paragraph("عنوان")
            dd.save(src)
            profile = json.loads((ROOT / "templates/academic-documents/profiles.json").read_text(encoding="utf-8"))["fallback_ar"]
            fres = format_document(src, dst, {
                "scope": "format-only",
                "formatting_approved": True,
                "apply_semantic_styles": True,
                "source_sha256": audit(src)["source_sha256"],
                "profile": profile,
                "paragraphs": [{"index": 0, "original": "عنوان", "role": "heading", "level": 1, "direction": "rtl"}],
            })
            manifest = fres["formatting_diff_manifest"]
            self.assertEqual(manifest["track_changes_type"], "FORMAT_DIFF_REPORT_NOT_W_PPRCHANGE")
            self.assertTrue(manifest["styles_merged"])
            self.assertEqual(manifest["formatted_paragraph_indices"], [0])

    def test_xref_exact_match_and_first_section_break_no_blank_page(self):
        import rigor_to_docx as rtd
        from academic_docx_styles import audit_in_text_vs_references, sort_and_group_references
        from docx_review import NS
        from lxml import etree

        # Regression: trailing period on author head must NOT cause false-positive uncited=100%
        refs = [
            {"type": "book", "lang": "ar" if i % 2 == 0 else "en",
             "author": f"المؤلف{i}" if i % 2 == 0 else f"Author{i}",
             "year": str(2000 + i), "title": f"عنوان {i}" if i % 2 == 0 else f"Title {i}"}
            for i in range(40)
        ]
        body = [
            f"(المؤلف{i}، {2000 + i})" if i % 2 == 0 else f"(Author{i}, {2000 + i})"
            for i in range(40)
        ]
        res = sort_and_group_references(refs)
        xr = audit_in_text_vs_references(body, res["sections"])
        self.assertEqual(xr["uncited_references"], [])
        self.assertEqual(xr["missing_in_bibliography"], [])

        # Regression: section_break=True on first section without title/cover/lists stays 1 section
        spec = {
            "creation_approved": True, "content_approved": True,
            "genre": "research-paper", "language": "ar",
            "title": "Single LTR First Section", "show_document_title": False,
            "title_page": False, "toc": False, "lists": [],
            "sections": [{"id": "s0", "heading": "English Start", "level": 1, "direction": "ltr", "section_break": True, "body": "Hello LTR."}],
        }
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "single_ltr.docx"
            rtd.convert_to_docx(spec, out)
            with zipfile.ZipFile(out) as z:
                doc = etree.fromstring(z.read("word/document.xml"))
                sect_prs = doc.xpath(".//w:sectPr", namespaces=NS)
                self.assertEqual(len(sect_prs), 1)
                self.assertEqual(sect_prs[0].xpath("./w:bidi/@w:val", namespaces=NS), [])

    def test_v41_gap_closures_sorting_title_en_appendix_approved_outline_and_modern_comments(self):
        import rigor_to_docx as rtd
        from academic_docx import audit, format_document
        from academic_docx_styles import audit_in_text_vs_references, sort_and_group_references
        from docx import Document
        from docx_review import NS
        from lxml import etree

        # 1) Arabic ignore_al must NOT mangle "إلهام" / "ألمانيا" / "عبد الله", while stripping definite "ال"
        refs = [
            {"type": "book", "lang": "ar", "author": "الزهراء، محمد", "year": "2021", "title": "الجيومورفولوجيا"},
            {"type": "book", "lang": "ar", "author": "إلهام محمود", "year": "2020", "title": "المناخ"},
            {"type": "book", "lang": "ar", "author": "عبد الله سالم", "year": "2019", "title": "المياه"},
            {"type": "book", "lang": "ar", "author": "خالد، علي", "year": "2021", "title": "الكتاب الأول"},
            {"type": "article", "lang": "ar", "author": "خالد، علي", "year": "2021", "title": "المقال الثاني", "journal": "المجلة"},
            {"type": "book", "lang": "en", "author": "John Smith", "year": "2022", "title": "Spatial Analysis"},
            {"type": "book", "lang": "en", "author": "Alice Adams", "year": "2021", "title": "Cartography"},
        ]
        # Cross-group same-author/same-year (book + article) must get 2021أ / 2021ب!
        grouped = sort_and_group_references(refs, layout="arabic_then_foreign", grouping="by_type", ignore_al=True)
        ar_texts = [e["text"] for s in grouped["sections"] if s["lang"] == "ar" for e in s["entries"]]
        self.assertTrue(any("(2021أ)" in t for t in ar_texts) and any("(2021ب)" in t for t in ar_texts), ar_texts)
        # Foreign surname sorting: Adams before Smith
        en_texts = [e["text"] for s in grouped["sections"] if s["lang"] == "en" for e in s["entries"]]
        self.assertTrue(en_texts[0].startswith("Alice Adams") and en_texts[1].startswith("John Smith"), en_texts)
        # Ambiguous year suffix in-text check
        xr = audit_in_text_vs_references(["كما أشار (خالد، 2021) إلى ذلك."], grouped["sections"])
        self.assertTrue(len(xr["ambiguous_year_suffix"]) >= 1)

        # Verify "إلهام" sorts under أ/ا (before "الزهراء" -> ز and "عبد الله" -> ع)
        flat_ar = sort_and_group_references(refs[:3], layout="arabic_then_foreign", grouping="none", ignore_al=True)
        order_ar = [e["text"] for e in flat_ar["sections"][0]["entries"]]
        self.assertTrue(order_ar[0].startswith("إلهام"), f"إلهام must sort under ا, got {order_ar}")

        # 2) Breaking-bug fix: approved_outline works cleanly with auto-detected LTR Abstract + title_en + appendix-caption-above + omit_empty_lists
        spec = {
            "creation_approved": True, "content_approved": True,
            "genre": "research-paper", "preset": "research_paper",
            "title": "العنوان العربي",
            "title_en": "English Subtitle",
            "lists": ["contents", "tables", "appendices"],
            "approved_outline": [
                {"id": "s1", "title": "الملخص", "level": 1},
                {"id": "s2", "title": "Abstract", "level": 1},
                {"id": "s3", "title": "الملاحق", "level": 1},
            ],
            "sections": [
                {"id": "s1", "heading": "الملخص", "role": "abstract_ar", "level": 1, "paragraphs": ["فقرة عربية."]},
                {"id": "s2", "heading": "Abstract", "role": "abstract_en", "direction": "ltr", "level": 1, "paragraphs": ["English summary."]},
                {
                    "id": "s3", "heading": "الملاحق", "level": 1,
                    "blocks": [
                        {"kind": "appendix", "id": "ap1", "direction": "rtl", "caption": "استمارة الميدان", "source": "إعداد الباحث", "text": "محتوى الملحق."},
                    ],
                },
            ],
            "proofread_headings_and_sources": True,
        }
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "v41_closures.docx"
            res = rtd.convert_to_docx(spec, out)
            self.assertTrue(res["embed_fonts_flag_set"])
            self.assertGreaterEqual(res["linguistic_audit"]["checked_items"], 4)
            with zipfile.ZipFile(out) as z:
                doc = etree.fromstring(z.read("word/document.xml"))
                all_p = ["".join(p.xpath(".//w:t/text()", namespaces=NS)) for p in doc.xpath(".//w:body/w:p", namespaces=NS)]
                # SIRAGTitleEN applied
                self.assertTrue(any(p == "SIRAGTitleEN" for p in doc.xpath(".//w:pStyle/@w:val", namespaces=NS)))
                # Empty tables list omitted by preset omit_empty_lists=True
                self.assertFalse(any("قائمة الجداول" in t for t in all_p))
                self.assertTrue(any("قائمة الملاحق" in t for t in all_p))
                # Appendix caption appears ABOVE appendix text and source appears BELOW
                idx_cap = next(i for i, t in enumerate(all_p) if "استمارة الميدان" in t)
                idx_body = next(i for i, t in enumerate(all_p) if "محتوى الملحق" in t)
                idx_src = next(i for i, t in enumerate(all_p) if "إعداد الباحث" in t)
                self.assertLess(idx_cap, idx_body)
                self.assertLess(idx_body, idx_src)

            # 3) apply_semantic_styles + apply_page_layout sets sectPr/w:bidi and preserves existing supervisor comments
            src = Path(d) / "with_comment.docx"
            dst = Path(d) / "with_comment_styled.docx"
            dd = Document()
            dd.add_paragraph("فقرة عادية")
            dd.save(src)
            import unified_docx_review as udr
            commented = Path(d) / "commented.docx"
            udr.run_unified_review(
                str(src), mode="track-and-comments", target=str(commented), approved=True,
                categories=["scientific"],
                extra_findings=[{"finding_id": "SUP-1", "category": "scientific", "classification": "SCIENTIFIC_REVIEW",
                  "location": {"paragraph_index": 0, "start": 0, "end": 4}, "original": "فقرة",
                  "suggestion": None, "rationale": "ملاحظة المشرف الأصلية"}],
                author="المشرف",
            )
            profile = json.loads((ROOT / "templates/academic-documents/profiles.json").read_text(encoding="utf-8"))["fallback_ar"]
            format_document(commented, dst, {
                "scope": "format-only", "formatting_approved": True,
                "apply_semantic_styles": True, "apply_page_layout": True,
                "source_sha256": audit(commented)["source_sha256"],
                "profile": profile, "paragraphs": [],
            })
            with zipfile.ZipFile(dst) as z:
                self.assertIn("word/comments.xml", z.namelist())
                self.assertIn("ملاحظة المشرف الأصلية", z.read("word/comments.xml").decode("utf-8"))
                doc2 = etree.fromstring(z.read("word/document.xml"))
                self.assertEqual(doc2.xpath(".//w:sectPr/w:bidi/@w:val", namespaces=NS), ["1"])


if __name__ == "__main__":
    unittest.main()

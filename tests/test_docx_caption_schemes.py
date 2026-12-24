"""Tests for modern_unified, thesis_separated, satellite kind, and caption placement."""
import importlib.util
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
HAS_DOCX = all(importlib.util.find_spec(x) for x in ("docx", "lxml", "PIL"))


@unittest.skipUnless(HAS_DOCX, "Optional Word libraries unavailable")
class DocxCaptionSchemeTests(unittest.TestCase):
    def _make_images(self, root: Path):
        from PIL import Image
        from research_io import digest

        assets = []
        for name in ("map.png", "chart.png", "photo.png", "sat.png"):
            p = root / name
            Image.new("RGB", (200, 100), "white").save(p)
            assets.append({"id": name.split(".")[0], "path": str(p), "sha256": digest(p)})
        return assets

    def test_modern_unified_merges_map_and_chart_under_figure(self):
        import rigor_to_docx as rtd
        from docx_review import NS, load_main

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            assets = self._make_images(root)
            spec = {
                "creation_approved": True,
                "content_approved": True,
                "genre": "research-paper",
                "language": "ar",
                "title": "اختبار التسمية الموحدة",
                "caption_scheme": "modern_unified",
                "caption_placement": "modern_default",
                "lists": ["contents", "figures", "photos"],
                "approved_assets": assets,
                "sections": [
                    {
                        "id": "s1",
                        "heading": "النتائج",
                        "level": 1,
                        "figures": [
                            {"id": "m1", "kind": "map", "asset_id": "map", "width_cm": 8, "caption": "خريطة الموقع", "source": "S1"},
                            {"id": "c1", "kind": "chart", "asset_id": "chart", "width_cm": 8, "caption": "رسم بياني", "source": "S1"},
                            {"id": "p1", "kind": "photo", "asset_id": "photo", "width_cm": 8, "caption": "صورة ميدانية", "source": "S1"},
                        ],
                    }
                ],
            }
            out = root / "modern.docx"
            rtd.convert_to_docx(spec, out)
            with zipfile.ZipFile(out) as z:
                doc = load_main(z)
                instr = doc.xpath(".//w:instrText/text()", namespaces=NS)
                self.assertEqual(sum("SEQ Figure" in s for s in instr), 2)
                self.assertEqual(sum("SEQ Photo" in s for s in instr), 1)
                self.assertFalse(any("SEQ Map" in s or "SEQ Chart" in s for s in instr))
                # No Unicode LRE/PDF controls in captions
                all_text = "".join(doc.xpath(".//w:t/text()", namespaces=NS))
                self.assertNotIn("\u202a", all_text)
                self.assertNotIn("\u202c", all_text)

    def test_thesis_separated_supports_satellite_sequence(self):
        import rigor_to_docx as rtd
        from docx_review import NS, load_main

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            assets = self._make_images(root)
            spec = {
                "creation_approved": True,
                "content_approved": True,
                "genre": "thesis",
                "language": "ar",
                "title": "اختبار رسالة مفصولة",
                "caption_scheme": "thesis_separated",
                "lists": ["contents", "figures", "satellites", "photos"],
                "approved_assets": assets,
                "sections": [
                    {
                        "id": "s1",
                        "heading": "البيانات",
                        "level": 1,
                        "figures": [
                            {"id": "m1", "kind": "map", "asset_id": "map", "width_cm": 8, "caption": "خريطة", "source": "S1"},
                            {"id": "sat1", "kind": "satellite", "asset_id": "sat", "width_cm": 8, "caption": "مرئية لاندسات", "source": "USGS"},
                            {"id": "p1", "kind": "photo", "asset_id": "photo", "width_cm": 8, "caption": "صورة", "source": "S1"},
                        ],
                    }
                ],
            }
            out = root / "thesis.docx"
            rtd.convert_to_docx(spec, out)
            with zipfile.ZipFile(out) as z:
                doc = load_main(z)
                instr = doc.xpath(".//w:instrText/text()", namespaces=NS)
                self.assertTrue(any("SEQ Satellite" in s for s in instr))
                self.assertTrue(any('TOC \\c "Satellite"' in s for s in instr))
                self.assertIn("قائمة المرئيات الفضائية", "".join(doc.xpath(".//w:t/text()", namespaces=NS)))

    def test_apa7_profile_auto_selects_top_caption_placement(self):
        import rigor_to_docx as rtd
        from docx_review import NS, load_main

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            assets = self._make_images(root)[:1]
            spec = {
                "creation_approved": True,
                "content_approved": True,
                "genre": "research-paper",
                "language": "en",
                "profile_id": "english-academic-apa",
                "title": "APA 7 Test",
                "approved_assets": assets,
                "sections": [
                    {
                        "id": "s1",
                        "heading": "Results",
                        "level": 1,
                        "figures": [{"id": "f1", "kind": "figure", "asset_id": "map", "width_cm": 6, "caption": "Top Caption", "source": "Synthetic"}],
                    }
                ],
            }
            out = root / "apa.docx"
            rtd.convert_to_docx(spec, out)
            with zipfile.ZipFile(out) as z:
                doc = load_main(z)
                body_ps = doc.xpath("./w:body/w:p", namespaces=NS)
                cap_idx = next(i for i, p in enumerate(body_ps) if p.xpath('./w:pPr/w:pStyle[@w:val="SIRAGCaptionFigure"]', namespaces=NS))
                img_idx = next(i for i, p in enumerate(body_ps) if p.xpath(".//w:drawing", namespaces=NS))
                src_idx = next(i for i, p in enumerate(body_ps) if p.xpath('./w:pPr/w:pStyle[@w:val="SIRAGVisualSource"]', namespaces=NS))
                self.assertLess(cap_idx, img_idx)
                self.assertLess(img_idx, src_idx)

    def test_repair_recognizes_satellite_and_extended_arabic_labels(self):
        from academic_document_repair import inventory
        from docx import Document

        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "labels.docx"
            doc = Document()
            doc.add_paragraph("مرئية (1): مرئية فضائية")
            doc.add_paragraph("شكل بياني (2): التغير السنوي")
            doc.add_paragraph("صورة فوتوغرافية (3): موقع الدراسة")
            doc.save(p)
            rep = inventory(p)
            hits = [c for c in rep["candidates"] if "manual_caption_candidate" in c["hints"]]
            self.assertEqual(len(hits), 3)

    def test_table_index_layout_global_and_mixed(self):
        import rigor_to_docx as rtd
        from docx_review import NS, load_main

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            assets = self._make_images(root)
            spec = {
                "creation_approved": True,
                "content_approved": True,
                "genre": "thesis",
                "language": "ar",
                "title": "اختبار الفهارس الجدولية",
                "caption_scheme": "thesis_separated",
                "index_layout": {"contents": "classic_toc", "tables": "table", "figures": "table", "satellites": "table"},
                "lists": ["contents", "tables", "figures", "satellites"],
                "approved_assets": assets[:2],
                "sections": [
                    {
                        "id": "s1",
                        "heading": "الفصل الأول",
                        "level": 1,
                        "tables": [
                            {"caption": "جدول اختباري دون معرف يدوي", "source": "S1", "rows": [["بند", "قيمة"], ["أ", "10"]]},
                        ],
                        "figures": [
                            {"id": "m1", "kind": "map", "asset_id": "map", "width_cm": 8, "caption": "خريطة الموقع", "source": "S1"},
                            {"id": "sat1", "kind": "satellite", "asset_id": "chart", "width_cm": 8, "caption": "مرئية لاندسات", "source": "USGS"},
                        ],
                    }
                ],
            }
            out_mixed = root / "mixed_idx.docx"
            res = rtd.convert_to_docx(spec, out_mixed)
            self.assertEqual(res["field_refresh"], "REQUIRED_IN_WORD")
            with zipfile.ZipFile(out_mixed) as z:
                doc = load_main(z)
                instr = doc.xpath(".//w:instrText/text()", namespaces=NS)
                # Contents stayed classic TOC
                self.assertTrue(any('TOC \\o "1-9"' in s for s in instr))
                # Tables/figures/satellites used live REF + PAGEREF table indexes
                self.assertFalse(any('TOC \\c "Table"' in s for s in instr))
                self.assertTrue(any("REF SIRAG_" in s for s in instr))
                self.assertTrue(any("PAGEREF SIRAG_" in s for s in instr))
                # 3 index tables + 1 content table = 4 tables total
                tables = doc.xpath(".//w:tbl", namespaces=NS)
                self.assertEqual(len(tables), 4)
                # Every table has tblHeader
                self.assertEqual(len(doc.xpath(".//w:tbl/w:tr[1]/w:trPr/w:tblHeader", namespaces=NS)), 4)

            # Global table mode (including contents table)
            spec["index_layout"] = "table"
            out_global = root / "all_table_idx.docx"
            rtd.convert_to_docx(spec, out_global)
            with zipfile.ZipFile(out_global) as z:
                doc = load_main(z)
                instr = doc.xpath(".//w:instrText/text()", namespaces=NS)
                self.assertFalse(any("TOC \\" in s for s in instr))
                self.assertEqual(len(doc.xpath(".//w:tbl", namespaces=NS)), 5)

    def test_academic_docx_opt_in_apply_semantic_styles(self):
        from academic_docx import audit, format_document
        from docx import Document
        from docx_review import NS, digest
        from lxml import etree
        import json

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            src = root / "src.docx"
            dst = root / "styled.docx"
            doc = Document()
            from docx.enum.style import WD_STYLE_TYPE
            custom_style = doc.styles.add_style("UniversityCustomStyle", WD_STYLE_TYPE.PARAGRAPH)
            custom_style.font.name = "Courier New"
            doc.add_paragraph("الملخص")
            doc.add_paragraph("Abstract")
            doc.add_paragraph("فقرة عربية تجريبية.")
            doc.save(src)
            before = digest(src)
            profile = json.loads((ROOT / "templates/academic-documents/profiles.json").read_text(encoding="utf-8"))["fallback_ar"]
            cfg = {
                "scope": "format-only",
                "formatting_approved": True,
                "apply_semantic_styles": True,
                "source_sha256": audit(src)["source_sha256"],
                "profile": profile,
                "paragraphs": [
                    {"index": 0, "original": "الملخص", "role": "heading", "level": 1, "direction": "rtl"},
                    {"index": 1, "original": "Abstract", "role": "heading", "level": 1, "direction": "ltr"},
                    {"index": 2, "original": "فقرة عربية تجريبية.", "role": "body", "direction": "rtl"},
                ],
            }
            format_document(src, dst, cfg)
            self.assertEqual(digest(src), before)
            with zipfile.ZipFile(dst) as z:
                styles = etree.fromstring(z.read("word/styles.xml"))
                main = etree.fromstring(z.read("word/document.xml"))
                style_ids = {el.get(f"{{{NS['w']}}}styleId") for el in styles.findall("w:style", NS)}
                self.assertIn("SIRAGAbstractHeadingAR", style_ids)
                self.assertIn("SIRAGAbstractHeadingEN", style_ids)
                # Existing custom university style MUST be preserved by XML merge
                self.assertIn("UniversityCustomStyle", style_ids)
                pstyles = main.xpath(".//w:body/w:p/w:pPr/w:pStyle/@w:val", namespaces=NS)
                self.assertEqual(pstyles, ["SIRAGAbstractHeadingAR", "SIRAGAbstractHeadingEN", "Normal"])

    def test_repair_lvl_jc_uses_start_for_rtl_and_left_for_ltr(self):
        from academic_document_repair import new_numbering
        from docx_review import NS, tag
        from lxml import etree

        nr_rtl = etree.Element(tag("numbering"), nsmap=NS)
        new_numbering(nr_rtl, direction="rtl")
        self.assertEqual(set(nr_rtl.xpath(".//w:lvlJc/@w:val", namespaces=NS)), {"start"})

        nr_ltr = etree.Element(tag("numbering"), nsmap=NS)
        new_numbering(nr_ltr, direction="ltr")
        self.assertEqual(set(nr_ltr.xpath(".//w:lvlJc/@w:val", namespaces=NS)), {"left"})


if __name__ == "__main__":
    unittest.main()

import importlib.util
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))

@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ("docx","lxml","PIL")),"Optional document libraries unavailable")
class ExistingRepairTests(unittest.TestCase):
    def fixture(self,path):
        from docx import Document
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from PIL import Image
        d=Document()
        for value in ("فهرس المحتويات","المقدمة .... 99","النتائج .... 88","2. المقدمة","4. النتائج","جدول (9): النتائج","كما يوضح جدول (9).","المصدر: بيانات أصلية 2024"):
            d.add_paragraph(value)
        tab=d.add_table(rows=2,cols=2)
        tab.cell(0,0).text="بيان";tab.cell(1,1).text="12500"
        image=path.parent/"map.png";Image.new("RGB",(20,20),"red").save(image)
        d.add_picture(str(image))
        q=d.add_paragraph("مرجع محمي")
        r=q.add_run()._r
        fld=OxmlElement("w:fldSimple");fld.set(qn("w:instr"),"ADDIN ZOTERO_ITEM fixture");r.addnext(fld)
        d.save(path)

    def plan(self,source):
        from academic_document_repair import inventory
        return {"scope":"numbering-repair","approved":True,"source_sha256":inventory(source)["source_sha256"],
                "headings":[{"index":3,"original":"2. المقدمة","prefix":"2. ","level":1,"id":"intro"},{"index":4,"original":"4. النتائج","prefix":"4. ","level":1,"id":"results"}],
                "captions":[{"index":5,"original":"جدول (9): النتائج","label":"جدول (","prefix":"9","kind":"table","id":"table-a"}],
                "indexes":[{"kind":"contents","rows":[{"index":1,"original":"المقدمة .... 99"},{"index":2,"original":"النتائج .... 88"}]}],
                "references":[{"index":6,"original":"كما يوضح جدول (9).","old":"9","target":"table-a","mode":"number"}]}

    def test_repair_and_preservation(self):
        from academic_document_repair import inventory,repair
        from docx_review import NS,load_main,digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);s=root/"bad.docx";t=root/"fixed.docx";self.fixture(s)
            before=digest(s);report=inventory(s)
            self.assertTrue(any("manual_index_row_candidate" in c["hints"] for c in report["candidates"]))
            self.assertTrue(any("manual_caption_candidate" in c["hints"] for c in report["candidates"]))
            plan=self.plan(s);result=repair(s,t,plan)
            self.assertEqual(result["status"],"PARTIAL")
            self.assertEqual(digest(s),before)
            with zipfile.ZipFile(s) as a,zipfile.ZipFile(t) as b:
                self.assertTrue(all(a.read(n)==b.read(n) for n in a.namelist() if n not in result["changed_parts"]))
                rootxml=load_main(b);fields=rootxml.xpath(".//w:instrText/text()",namespaces=NS)
                for token in ("TOC","SEQ Table","REF SIRAG_"):
                    self.assertTrue(any(token in f for f in fields),token)
                self.assertEqual(len(rootxml.xpath(".//w:pPr/w:numPr",namespaces=NS)),2)
                self.assertEqual(len(rootxml.xpath(".//w:bookmarkStart",namespaces=NS)),3)
                self.assertIn("12500",rootxml.xpath(".//w:tbl//w:t/text()",namespaces=NS))
                self.assertIn("ADDIN ZOTERO_ITEM fixture",rootxml.xpath(".//w:fldSimple/@w:instr",namespaces=NS))
                self.assertIn("المصدر: بيانات أصلية 2024",rootxml.xpath(".//w:t/text()",namespaces=NS))
                self.assertNotIn("المقدمة .... 99",rootxml.xpath(".//w:t/text()",namespaces=NS))
            with self.assertRaises(ValueError):repair(t,Path(d)/"again.docx",plan)

    def test_rejects_stale_and_ambiguous_edits(self):
        from academic_document_repair import repair
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);s=root/"bad.docx";self.fixture(s)
            plan=self.plan(s);plan["headings"][0]["prefix"]="2. المقد"
            with self.assertRaises(ValueError):repair(s,root/"wrong.docx",plan)
            plan=self.plan(s);plan["references"][0]["target"]="missing"
            with self.assertRaises(ValueError):repair(s,root/"wrong2.docx",plan)
            plan=self.plan(s);plan["indexes"][0]["rows"][1]["index"]=3
            with self.assertRaises(ValueError):repair(s,root/"wrong3.docx",plan)
            self.assertFalse(any(root.glob("wrong*.docx")))

    def test_existing_section_and_live_index_collision(self):
        from docx import Document
        from docx.enum.section import WD_SECTION_START
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from academic_document_repair import inventory,repair
        from docx_review import load_main,NS
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);s=root/"sections.docx";t=root/"fixed.docx"
            doc=Document();doc.add_paragraph("المقدمة .... 99")
            p=doc.sections[0].footer.paragraphs[0]
            fld=OxmlElement("w:fldSimple");fld.set(qn("w:instr"),"PAGE");p._p.append(fld)
            doc.add_section(WD_SECTION_START.NEW_PAGE);doc.add_paragraph("Main text")
            doc.save(s)
            report=inventory(s)
            plan={"scope":"numbering-repair","approved":True,"source_sha256":report["source_sha256"],
                  "sections":[{"index":1,"original_format":None,"original_start":None,"format":"decimal","start":1}]}
            repair(s,t,plan)
            with zipfile.ZipFile(t) as z:
                self.assertEqual(load_main(z).xpath(".//w:pgNumType/@w:start",namespaces=NS),["1"])
            p=doc.add_paragraph()
            fld=OxmlElement("w:fldSimple");fld.set(qn("w:instr"),'TOC \\o "1-3"');p._p.append(fld)
            other=root/"existing.docx";doc.save(other)
            plan={"scope":"numbering-repair","approved":True,"source_sha256":inventory(other)["source_sha256"],
                  "indexes":[{"kind":"contents","rows":[{"index":0,"original":"المقدمة .... 99"}]}]}
            with self.assertRaisesRegex(ValueError,"Existing native index"):repair(other,root/"duplicate.docx",plan)

if __name__=="__main__":unittest.main()

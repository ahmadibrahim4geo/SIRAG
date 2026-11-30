import sys,unittest,importlib.util,tempfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ("docx","lxml")),"Optional document libraries unavailable")
class FooterRepair(unittest.TestCase):
    def test_missing_footer_and_preservation(self):
        from docx import Document
        from docx_review import digest
        from academic_footer_repair import repair_footer
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.docx";o=Path(d)/"b.docx";doc=Document();doc.add_paragraph("نص علمي 12500");doc.sections[0].header.paragraphs[0].text="عنوان ثابت";doc.save(p);before=digest(p)
            c={"approved":True,"scope":"missing-page-footer","source_sha256":before,"position":"center","format":"decimal","start":1,"original_state":{"format":None,"start":None}}
            r=repair_footer(p,o,c);self.assertEqual(Document(o).paragraphs[0].text,"نص علمي 12500");self.assertEqual(Document(o).sections[0].header.paragraphs[0].text,"عنوان ثابت")
            with zipfile.ZipFile(o) as z:self.assertTrue(any(b'PAGE' in z.read(n) for n in z.namelist() if n.startswith("word/footer")))
            self.assertEqual(digest(p),before);c["source_sha256"]=digest(o)
            with self.assertRaises(ValueError):repair_footer(o,Path(d)/"again.docx",c)
    def test_refuse_complex_sections(self):
        from docx import Document
        from docx_review import digest
        from academic_footer_repair import repair_footer
        from docx.enum.section import WD_SECTION_START
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.docx";o=Path(d)/"b.docx";doc=Document();doc.add_section(WD_SECTION_START.NEW_PAGE);doc.save(p)
            c={"approved":True,"scope":"missing-page-footer","source_sha256":digest(p),"position":"center","format":"decimal","start":1,"original_state":{"format":None,"start":None}}
            with self.assertRaises(ValueError):repair_footer(p,o,c)
            self.assertFalse(o.exists())
if __name__=="__main__":unittest.main()

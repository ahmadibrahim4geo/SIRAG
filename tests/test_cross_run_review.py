import sys,unittest,importlib.util,tempfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ("docx","lxml")),"Optional document libraries unavailable")
class CrossRun(unittest.TestCase):
    def fixture(self,p,different=False):
        from docx import Document
        d=Document();q=d.add_paragraph();q.add_run("تم إستخ");r=q.add_run("دام GIS في 2020.");r.bold=True if different else None
        d.add_paragraph("مرجع ثابت");d.save(p)
    def plan(self,p):
        from docx_review import digest
        return {"approved":True,"source_sha256":digest(p),"category":"spelling","mode":"red-underline","edits":[{"id":"x","paragraph_index":0,"start":3,"end":10,"original":"إستخدام","replacement":"استخدام","rationale":"همزة وصل","meaning_reviewed":True}]}
    def test_equivalent_runs_exact_span(self):
        from docx import Document
        from cross_run_review import apply_spans
        from docx_review import load_main,NS,digest
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.docx";o=Path(d)/"b.docx";self.fixture(p);c=self.plan(p);before=digest(p)
            apply_spans(p,o,c);self.assertEqual(Document(o).paragraphs[0].text,"تم استخدام GIS في 2020.")
            with zipfile.ZipFile(o) as z:
                x=load_main(z);self.assertEqual(x.xpath('.//w:r[w:rPr/w:color[@w:val="C00000"]]/w:t/text()',namespaces=NS),["استخدام"])
            self.assertEqual(digest(p),before)
    def test_different_format_and_numeric_refusal(self):
        from cross_run_review import apply_spans
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.docx";o=Path(d)/"b.docx";self.fixture(p,True)
            with self.assertRaises(ValueError):apply_spans(p,o,self.plan(p))
            self.assertFalse(o.exists())
            self.fixture(p);c=self.plan(p);c["edits"][0].update(start=18,end=22,original="2020",replacement="2021")
            with self.assertRaises((ValueError,RuntimeError)):apply_spans(p,o,c)
            self.assertFalse(o.exists())
    def test_advisory_bridge(self):
        from docx import Document
        from advisory_apply import apply
        from docx_review import digest
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.docx";o=Path(d)/"b.docx";self.fixture(p)
            r={"id":"x","category":"spelling","locator":"paragraph:0:3:10","original":"إستخدام","replacement":"استخدام","proposal_revision":1,"source_sha256":digest(p)}
            result=apply(p,o,[r],"clean",True);self.assertEqual(result["applied_ids"],["x"]);self.assertEqual(Document(o).paragraphs[0].text,"تم استخدام GIS في 2020.")
if __name__=="__main__":unittest.main()

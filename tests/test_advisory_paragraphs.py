import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from advisory_paragraphs import prepare,as_html,as_docx

class AdvisoryParagraphsTests(unittest.TestCase):
    def row(self):
        return {"id":"L1","category":"spelling","order":1,"direction":"rtl","original":"تتسم المنطقة بإرتفاع الحرارة 20 درجة.","replacement":"تتسم المنطقة بارتفاع الحرارة 20 درجة."}
    def test_only_changed_word(self):
        r=prepare([self.row()])
        self.assertEqual([x["text"] for x in r[0]["spans"] if x["changed"]],["بارتفاع"])
        self.assertEqual("".join(x["text"] for x in r[0]["spans"]),self.row()["replacement"])
        self.assertIn('<span style="color:#C00000">بارتفاع</span>',as_html(r))
        self.assertIn('dir="rtl"',as_html(r))
    def test_preserve_numbers_and_escape(self):
        row=self.row();row["replacement"]="تتسم المنطقة بارتفاع الحرارة 25 درجة."
        with self.assertRaises(ValueError):prepare([row])
        row=self.row();row["replacement"]+=" <script>"
        self.assertNotIn("<script>",as_html(prepare([row])))
    @unittest.skipUnless(importlib.util.find_spec("docx"),"Optional DOCX library unavailable")
    def test_docx_changed_run_only(self):
        from docx import Document
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"corrected.docx";as_docx(prepare([self.row()]),p)
            q=Document(p).paragraphs[0]
            self.assertEqual(q.text,self.row()["replacement"])
            self.assertEqual([r.text for r in q.runs if str(r.font.color.rgb)=="C00000"],["بارتفاع"])
if __name__=="__main__":unittest.main()

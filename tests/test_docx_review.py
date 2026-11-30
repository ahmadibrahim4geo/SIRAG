import importlib.util, tempfile, unittest, sys, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
@unittest.skipUnless(importlib.util.find_spec("lxml"),"optional lxml unavailable")
class DocxTests(unittest.TestCase):
    def test_package_and_scope(self):
        from docx_review import report,edit,digest
        with tempfile.TemporaryDirectory() as folder:
            s=Path(folder)/"source.docx"; t=Path(folder)/"copy.docx"
            with zipfile.ZipFile(s,"w") as z:
                z.writestr("[Content_Types].xml","<Types/>")
                z.writestr("word/document.xml",'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>بإرتفاع</w:t></w:r><w:r><w:t>20</w:t></w:r></w:p></w:body></w:document>')
                z.writestr("word/footnotes.xml","fixture-preserved")
            h=digest(s); self.assertEqual(report(s)["runs"][0]["text"],"بإرتفاع")
            result=edit(s,t,[{"index":0,"original":"بإرتفاع","replacement":"بارتفاع","category":"spelling"}],"spelling","red-underline")
            self.assertEqual(digest(s),h); self.assertEqual(result["edited_runs"],1)
            with zipfile.ZipFile(t) as z:
                text=z.read("word/document.xml").decode()
                self.assertIn("C00000",text); self.assertIn("بارتفاع",text); self.assertIn("20",text)
                self.assertEqual(z.read("word/footnotes.xml"),b"fixture-preserved")
            with self.assertRaises(ValueError): edit(s,s,[],"spelling")
            with self.assertRaises(ValueError): edit(s,Path(folder)/"bad.docx",[{"index":1,"original":"20","replacement":"30","category":"spelling"}],"spelling")
if __name__=="__main__": unittest.main()

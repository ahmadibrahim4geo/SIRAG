import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from academic_pdf_index_evidence import extract


@unittest.skipUnless(importlib.util.find_spec("pymupdf"),"Optional PDF library unavailable")
class PdfIndexEvidenceTests(unittest.TestCase):
    def make_pdf(self,path,label="1",destination=2):
        import pymupdf
        with pymupdf.open() as d:
            for i in range(3):
                d.new_page(width=300,height=400)
            p=d[0]
            p.insert_text((20,50),"Chapter One",fontsize=12)
            p.insert_text((250,50),label,fontsize=12)
            p.insert_link({"kind":pymupdf.LINK_GOTO,"from":pymupdf.Rect(15,35,280,60),"page":destination,"to":pymupdf.Point(20,30)})
            p=d[2]
            p.insert_text((20,50),"Chapter One",fontsize=12)
            p.insert_text((145,380),"1",fontsize=12)
            d.save(path)

    def locators(self):
        return {"targets":[{"id":"ch1","physical_page":3,"anchor_text":"Chapter One","anchor_rect":[15,30,150,60],"printed_page_rect":[135,360,170,390]}],
                "expected":[{"index":"contents","id":"ch1"}],
                "rows":[{"index":"contents","id":"ch1","index_page":1,"row_rect":[15,30,285,65],"printed_page_rect":[240,30,280,60]}]}

    def test_real_pdf_and_wrong_label_or_link(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);docx=root/"source.docx";docx.write_bytes(b"synthetic hash fixture")
            for i,(label,destination,code) in enumerate([("1",2,None),("3",2,"PRINTED_PAGE_MISMATCH"),("1",1,"PHYSICAL_PAGE_MISMATCH")]):
                p=root/(str(i)+".pdf");self.make_pdf(p,label,destination)
                ledger,result=extract(p,docx,self.locators())
                self.assertEqual(ledger["targets"][0]["physical_page"],3)
                self.assertEqual(ledger["targets"][0]["printed_page"],"1")
                if code is None:
                    self.assertEqual(result["status"],"PASS_SUPPLIED_EVIDENCE_ONLY")
                else:
                    self.assertIn(code,{x["code"] for x in result["issues"]})


if __name__=="__main__":
    unittest.main()

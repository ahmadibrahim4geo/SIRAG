import sys
import importlib.util,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('docx','lxml','PIL')),'Optional document dependencies unavailable')
class ReviewModes(unittest.TestCase):
    def test_all_modes(self):
        from docx import Document
        from PIL import Image
        from lxml import etree
        from review_modes import review,report,sha,NS
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);p=d/'source.docx'; img=d/'fixture.png';Image.new('RGB',(10,10),'blue').save(img)
            doc=Document();para=doc.add_paragraph();para.add_run('بإرتفاع').bold=True;para.add_run(' 20 مم');doc.add_picture(str(img));doc.sections[0].header.paragraphs[0].text='Header';doc.add_table(rows=1,cols=1).cell(0,0).text='جدول';doc.save(p)
            h=sha(p);self.assertEqual(report(p)['eligible_runs'][0]['text'],'بإرتفاع')
            edits=[dict(index=0,original='بإرتفاع',replacement='بارتفاع',category='spelling',explanation='همزة وصل')]
            for mode in ('highlight','red','red-underline','comments','clean'):
                q=d/(mode+'.docx');r=review(p,q,edits,'spelling',mode);self.assertEqual(r['edits'],1);self.assertEqual(sha(p),h)
                output=Document(q);self.assertEqual(output.paragraphs[0].runs[0].text,'بإرتفاع' if mode in ('highlight','comments') else 'بارتفاع');self.assertTrue(output.paragraphs[0].runs[0].bold);self.assertEqual(output.tables[0].cell(0,0).text,'جدول');self.assertEqual(output.sections[0].header.paragraphs[0].text,'Header');self.assertEqual(len(output.inline_shapes),1)
                with zipfile.ZipFile(q) as z:
                    root=etree.fromstring(z.read('word/document.xml'))
                    self.assertEqual(root.xpath('string(.//w:highlight/@w:val)',namespaces=NS),'yellow' if mode=='highlight' else '')
                    self.assertEqual(root.xpath('string(.//w:color/@w:val)',namespaces=NS),'C00000' if mode in ('red','red-underline') else '')
                    self.assertEqual(root.xpath('string(.//w:u/@w:val)',namespaces=NS),'single' if mode=='red-underline' else '')
                if mode=='comments':self.assertEqual(len(output.comments),1);self.assertIn('بارتفاع',next(iter(output.comments)).text)
                with self.assertRaises(ValueError):review(p,q,edits,'spelling',mode)
            with self.assertRaises(ValueError):review(p,d/'wrong.docx',[dict(index=1,original=' 20 مم',replacement=' 30 مم',category='spelling')],'spelling','clean')
    def test_preserve_existing_comment(self):
        from docx import Document
        from review_modes import review
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);p=d/'a.docx';q=d/'b.docx';doc=Document();r=doc.add_paragraph('existing').runs[0];doc.add_comment(r,text='Previous comment',author='Fixture');doc.add_paragraph('بإرتفاع');doc.save(p)
            review(p,q,[dict(index=0,original='بإرتفاع',replacement='بارتفاع',category='spelling')],'spelling','comments');out=Document(q);self.assertEqual(len(out.comments),2);self.assertEqual(next(iter(out.comments)).text,'Previous comment')
if __name__=='__main__':unittest.main()

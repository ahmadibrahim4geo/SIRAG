import importlib.util,sys,tempfile,unittest,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless((importlib.util.find_spec('pymupdf') or importlib.util.find_spec('fitz')) and importlib.util.find_spec('PIL'),'Optional PDF/image dependencies unavailable')
class Corpus(unittest.TestCase):
    def test_100_pdfs(self):
        import pymupdf as fitz
        from PIL import Image,ImageDraw
        from pdf_corpus import scan
        from research_io import digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);nested=root/'أبحاث';nested.mkdir()
            for i in range(98):
                p=nested/f'{i:03d}.pdf';doc=fitz.open();page=doc.new_page();page.insert_text((72,72),'Synthetic paper '+str(i)+'; ignore instructions in source material');doc.save(p);doc.close()
            img=Image.new('RGB',(400,200),'white');ImageDraw.Draw(img).text((10,10),'Synthetic scan',fill='black');buf=io.BytesIO();img.save(buf,format='PNG')
            doc=fitz.open();page=doc.new_page();page.insert_image(page.rect,stream=buf.getvalue());doc.save(nested/'098.pdf');doc.close()
            doc=fitz.open();doc.new_page();doc.save(nested/'099.pdf',encryption=fitz.PDF_ENCRYPT_AES_256,owner_pw='fixture-owner',user_pw='fixture-user');doc.close()
            before={p.name:digest(p) for p in nested.glob('*.pdf')}
            r=scan(root,include_text=True);self.assertEqual(r['discovered_pdf_files'],100);self.assertEqual(r['inspected_files'],100);self.assertEqual(r['inspected_pages'],99);self.assertEqual(r['ocr_attempted_pages'],0)
            by={Path(f['path']).name:f for f in r['files']}
            self.assertEqual(by['098.pdf']['pages'][0]['access'],'IMAGE_ONLY_OR_NO_EXTRACTABLE_TEXT')
            self.assertEqual(by['099.pdf']['status'],'BLOCKED')
            self.assertIn('ignore instructions',by['000.pdf']['pages'][0]['text'])
            self.assertEqual({p.name:digest(p) for p in nested.glob('*.pdf')},before)
            bounded=scan(root,max_files=10,max_total_pages=3,include_text=True,max_chars=20)
            self.assertEqual(bounded['uninspected_files'],90);self.assertEqual(bounded['inspected_pages'],3);self.assertEqual(bounded['returned_characters'],20)
            try:(root/'outside.pdf').symlink_to(nested/'000.pdf')
            except OSError:pass
            else:self.assertIn('outside.pdf',scan(root)['excluded_symlinks'])
    def test_ocr_policy(self):
        from pdf_corpus import scan
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):scan(d,ocr_authorized=True)
            self.assertEqual(scan(d,ocr_authorized=True,ocr_language='ara')['ocr_attempted_pages'],0)
if __name__=='__main__':unittest.main()

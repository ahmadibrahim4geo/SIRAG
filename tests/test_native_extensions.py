import sys, tempfile, unittest, zipfile, importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from research_io import extract, digest, bounded_zip
class NativeExtensions(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('pymupdf') or importlib.util.find_spec('fitz'),'Optional dependencies unavailable')
    def test_pdf_coverage(self):
        import pymupdf as fitz
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'source.pdf'; doc=fitz.open(); doc.new_page().insert_text((30,30),'Measured rainfall 20 mm'); doc.new_page(); doc.save(p); doc.close()
            h=digest(p); r=extract(p,max_pages=1); self.assertEqual(r['coverage']['total_pages'],2); self.assertEqual(r['coverage']['inspected_pages'],1); self.assertIn('20 mm',r['blocks'][0]['text']); self.assertEqual(digest(p),h)
            self.assertEqual(extract(p)['blocks'][1]['access'],'OCR_REQUIRED_OR_BLANK')
    @unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('openpyxl',)),'Optional dependencies unavailable')
    def test_excel_formula(self):
        from openpyxl import Workbook
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.xlsx'; w=Workbook(); w.active.title='مناخ'; w.active.append(['rainfall','=1+2']); w.save(p); h=digest(p)
            r=extract(p); self.assertIn('=1+2',r['blocks'][0]['text']); self.assertEqual(digest(p),h)
    @unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('docx', 'lxml')),'Optional dependencies unavailable')
    def test_docx_real_package_and_track(self):
        from docx import Document
        from lxml import etree
        from word_revisions import track, report, NS
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'source.docx'; q=Path(d)/'revised.docx'; doc=Document(); para=doc.add_paragraph(); para.add_run('بإرتفاع').bold=True; para.add_run(' 20 مم'); table=doc.add_table(rows=1,cols=1); table.cell(0,0).text='جدول'; doc.save(p)
            h=digest(p); self.assertEqual(report(p)['eligible_runs'][0]['text'],'بإرتفاع'); self.assertTrue(any('جدول' in b['text'] for b in extract(p)['blocks']))
            result=track(p,q,[dict(index=0,original='بإرتفاع',replacement='بارتفاع',category='spelling')],'spelling'); self.assertEqual(result['edits'],1); self.assertEqual(digest(p),h)
            with zipfile.ZipFile(q) as z:
                root=etree.fromstring(z.read('word/document.xml')); self.assertEqual(root.xpath('string(.//w:del/w:r/w:delText)',namespaces=NS),'بإرتفاع'); self.assertEqual(root.xpath('string(.//w:ins/w:r/w:t)',namespaces=NS),'بارتفاع'); self.assertEqual(len(root.xpath('.//w:ins/w:r/w:rPr/w:b',namespaces=NS)),1)
            self.assertEqual(Document(q).tables[0].cell(0,0).text,'جدول')
            with self.assertRaises(ValueError): track(p,Path(d)/'bad.docx',[dict(index=1,original=' 20 مم',replacement=' 30 مم',category='spelling')],'spelling')
    def test_archive_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.zip'
            with zipfile.ZipFile(p,'w') as z:z.writestr('../outside','x')
            with self.assertRaises(ValueError): bounded_zip(p)
    @unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('numpy', 'rasterio', 'pyproj')),'Optional dependencies unavailable')
    def test_terrain_raster(self):
        import numpy as np, rasterio
        from rasterio.transform import from_origin
        from terrain_native import process
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); src=d/'dem.tif'; q=d/'slope.tif'; f=d/'flow.tif'; overlay=d/'overlay.tif'
            data=np.tile(np.array([3,2,1],dtype='float64'),(3,1)); profile=dict(driver='GTiff',height=3,width=3,count=1,dtype='float64',crs='EPSG:32636',transform=from_origin(0,3,1,1),nodata=-9999)
            with rasterio.open(src,'w',**profile) as ds:ds.write(data,1)
            h=digest(src); process('slope',[src],q,vertical_metres=True); process('flow',[src],f,vertical_metres=True); process('overlay',[src,src],overlay,[.5,.5]); self.assertEqual(digest(src),h)
            with rasterio.open(q) as ds: self.assertAlmostEqual(ds.read(1)[1,1],45); self.assertTrue(np.isnan(ds.read(1)[0,0]))
            with rasterio.open(f) as ds: self.assertTrue(np.array_equal(ds.read(1),np.tile([1,2,3],(3,1))))
            with rasterio.open(overlay) as ds: self.assertTrue(np.array_equal(ds.read(1),data))
            with self.assertRaises(ValueError): process('overlay',[src,src],d/'bad.tif',[.1,.2])
            with self.assertRaises(ValueError): process('slope',[src],d/'no-units.tif')
if __name__=='__main__': unittest.main()

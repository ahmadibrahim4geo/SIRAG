import sys,unittest,importlib.util,tempfile,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('docx','lxml')),'Optional Word libraries unavailable')
class AcademicDocx(unittest.TestCase):
    def fixture(self,root):
        from docx import Document
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        d=Document();d.add_paragraph('مقدمة');d.add_paragraph('بلغت المساحة 12500 كم² وفق GIS.');d.add_paragraph('النتائج');d.add_paragraph('نتيجة ٢٠٪')
        p=d.add_paragraph();r=p.add_run('مرجع حي');field=OxmlElement('w:fldChar');field.set(qn('w:fldCharType'),'begin');r._r.append(field)
        table=d.add_table(rows=2,cols=2);table.cell(0,0).text='البيان';table.cell(0,1).text='القيمة';table.cell(1,0).text='مصر';table.cell(1,1).text='12500'
        d.sections[0].header.paragraphs[0].text='رأس ثابت'
        p=root/'بحث أصلي.docx';d.save(p);return p
    def config(self,p):
        from academic_docx import audit
        return {'scope':'format-only','formatting_approved':True,'source_sha256':audit(p)['source_sha256'],'profile':json.loads((ROOT/'templates/academic-documents/profiles.json').read_text(encoding='utf-8'))['fallback_ar'],'paragraphs':[{'index':0,'original':'مقدمة','role':'heading','level':1,'direction':'rtl'},{'index':1,'original':'بلغت المساحة 12500 كم² وفق GIS.','role':'body','direction':'rtl'},{'index':2,'original':'النتائج','role':'heading','level':1,'direction':'rtl'},{'index':3,'original':'نتيجة ٢٠٪','role':'body','direction':'rtl'},{'index':4,'original':'مرجع حي','role':'body','direction':'rtl'}],'expected_outline':[{'title':'مقدمة','level':1},{'title':'النتائج','level':1},{'title':'المراجع','level':1}],'rtl_table_indices':[0],'apply_page_layout':True,'insert_toc_before':0}
    def test_format_and_preservation(self):
        from academic_docx import format_document,audit
        from docx import Document
        from docx_review import NS,load_main,digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=self.fixture(root);o=root/'بحث منسق.docx';c=self.config(p);before=digest(p)
            result=format_document(p,o,c);self.assertEqual(result['formatted_body_paragraphs'],4);self.assertEqual(result['protected_paragraphs_skipped'],[4]);self.assertEqual(result['toc_refresh'],'REQUIRED_IN_WORD');self.assertEqual(result['after']['outline_comparison']['missing'],[{'title':'المراجع','level':1}]);self.assertEqual(digest(p),before)
            self.assertEqual(Document(o).tables[0].cell(1,1).text,'12500');self.assertEqual(Document(o).sections[0].header.paragraphs[0].text,'رأس ثابت')
            with zipfile.ZipFile(p) as a,zipfile.ZipFile(o) as b:
                self.assertTrue(all(a.read(n)==b.read(n) for n in a.namelist() if n!='word/document.xml'));q=load_main(b)
                self.assertEqual(q.xpath('count(.//w:outlineLvl[@w:val="0"])',namespaces=NS),2)
                self.assertEqual(q.xpath('count(.//w:tblPr/w:bidiVisual[@w:val="1"])',namespaces=NS),1)
                self.assertIn('TOC',q.xpath('.//w:instrText/text()',namespaces=NS)[0])
                self.assertEqual(q.xpath('.//w:t/text()',namespaces=NS),load_main(a).xpath('.//w:t/text()',namespaces=NS))
                self.assertTrue(q.xpath('.//w:rFonts[@w:cs="Arial"]',namespaces=NS))
            self.assertTrue(audit(o)['toc_field_present'])
            with self.assertRaises(ValueError):format_document(p,o,c)
            with self.assertRaises(ValueError):format_document(o,root/'duplicate.docx',{**c,'source_sha256':digest(o),'paragraphs':[]})
    def test_stale_or_unapproved_refusal(self):
        from academic_docx import format_document,audit
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=self.fixture(root);o=root/'new.docx';c=self.config(p)
            c['formatting_approved']=False
            with self.assertRaises(ValueError):format_document(p,o,c)
            c['formatting_approved']=True;c['paragraphs'][0]['original']='عنوان غير مطابق'
            with self.assertRaises(ValueError):format_document(p,o,c)
            self.assertFalse(o.exists());self.assertEqual(audit(p)['headings'],[])
    def test_outline_order_and_duplicates(self):
        from academic_docx import expected_outline
        h=[{'title':'النتائج','level':1},{'title':'مقدمة','level':1},{'title':'مقدمة','level':1}]
        r=expected_outline(h,[{'title':'مقدمة','level':1},{'title':'النتائج','level':1}]);self.assertFalse(r['matches_exactly']);self.assertEqual(r['duplicate_actual'][0]['count'],2);self.assertTrue(r['order_or_level_mismatch'])
if __name__=='__main__':unittest.main()

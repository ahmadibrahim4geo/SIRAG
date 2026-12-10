import sys,unittest,importlib.util,tempfile,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('docx','lxml','PIL')),'Optional Word creation libraries unavailable')
class CreateAcademicDocx(unittest.TestCase):
    def config(self):
        return {'creation_approved':True,'content_approved':True,'document_type':'scientific-report','title':'تقرير علمي تجريبي','profile':json.loads((ROOT/'templates/academic-documents/profiles.json').read_text(encoding='utf-8'))['fallback_ar'],'expected_outline':[{'id':'a','title':'المقدمة','level':1},{'id':'b','title':'النتائج','level':1},{'id':'c','title':'المراجع','level':1}],'source_ids':['S1'],'sections':[{'id':'a','status':'COMPLETE','content_reviewed':True,'source_ids':['S1'],'blocks':[{'kind':'paragraph','text':'نص تجريبي موثق. GIS 12500 كم²','direction':'rtl'}]},{'id':'b','status':'COMPLETE','content_reviewed':True,'source_ids':['S1'],'blocks':[{'kind':'table','caption':'نتائج تجريبية','source':'S1','rtl':True,'rows':[['البيان','القيمة'],['أ','12500']]}]},{'id':'c','status':'COMPLETE','content_reviewed':True,'source_ids':['S1'],'blocks':[{'kind':'paragraph','text':'Synthetic fixture reference.','direction':'ltr'}]}],'lists':['contents','tables'],'page_number_footer':True,'title_page':True}
    def test_assemble_document(self):
        from create_academic_docx import create_document
        from docx import Document
        from docx_review import NS,load_main
        from PIL import Image
        from research_io import digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'بحث.docx';asset=root/'map.png';Image.new('RGB',(200,100),'white').save(asset)
            c=self.config();c['approved_assets']=[{'id':'m','path':str(asset),'sha256':digest(asset)}];c['sections'][1]['blocks'].append({'kind':'map','asset_id':'m','width_cm':8,'caption':'خريطة تجريبية','source':'S1'});c['lists'].append('maps')
            r=create_document(p,c);self.assertTrue(r['all_declared_sections_complete']);self.assertTrue(r['outline']['outline_comparison']['matches_exactly']);self.assertEqual(r['field_refresh'],'REQUIRED_IN_WORD');self.assertEqual(r['native_rendering'],'NOT_RUN')
            q=Document(p);self.assertEqual(q.tables[0].cell(1,1).text,'12500');self.assertEqual(len(q.inline_shapes),1)
            with zipfile.ZipFile(p) as z:
                x=load_main(z);i=x.xpath('.//w:instrText/text()',namespaces=NS);self.assertTrue(any('SEQ Map' in a for a in i));self.assertTrue(any('SEQ Table' in a for a in i));self.assertTrue(any('TOC' in a for a in i));self.assertTrue(any(b'PAGE' in z.read(n) for n in z.namelist() if n.startswith('word/footer') and n.endswith('.xml')))
            with self.assertRaises(ValueError):create_document(p,c)
    def test_numbering_sections_bookmarks_and_references(self):
        from create_academic_docx import create_document
        from docx import Document
        from docx_review import NS,load_main
        from PIL import Image
        from research_io import digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'numbered.docx';asset=root/'chart.png';Image.new('RGB',(200,100),'white').save(asset)
            c=self.config()
            c['numbering']={'headings':True,'captions':'chapter','page_sections':{'preliminary_format':'lowerRoman','main_start':1}}
            c['sections'][1]['blocks'][0]['id']='table-a'
            c['sections'][0]['blocks'].append({'kind':'cross_reference','target':'table-a','mode':'page','prefix':'صفحة الجدول: ','direction':'rtl'})
            c['sections'][1]['blocks'].append({'kind':'cross_reference','target':'table-a','mode':'number','prefix':'جدول ','direction':'rtl'})
            c['expected_outline'].insert(2,{'id':'sub','title':'تحليل النتائج','level':2})
            c['sections'].insert(2,{'id':'sub','status':'COMPLETE','content_reviewed':True,'source_ids':['S1'],'blocks':[{'kind':'paragraph','text':'Detailed analysis','direction':'ltr'}]})
            c['approved_assets']=[{'id':'chart','path':str(asset),'sha256':digest(asset)}]
            c['sections'][2]['blocks'].append({'kind':'chart','asset_id':'chart','width_cm':6,'caption':'رسم تجريبي','source':'S1','id':'chart-a'})
            c['lists'].append('charts')
            result=create_document(p,c)
            self.assertEqual(result['field_refresh'],'REQUIRED_IN_WORD')
            self.assertEqual(len(Document(p).sections),3)
            with zipfile.ZipFile(p) as z:
                x=load_main(z);instructions=x.xpath('.//w:instrText/text()',namespaces=NS)
                self.assertEqual(x.xpath('.//w:pgNumType/@w:fmt',namespaces=NS),['lowerRoman','decimal'])
                self.assertEqual(x.xpath('.//w:pgNumType/@w:start',namespaces=NS),['1','1'])
                self.assertEqual(len(x.xpath('.//w:pPr/w:numPr',namespaces=NS)),4)
                self.assertEqual(len(x.xpath('.//w:bookmarkStart',namespaces=NS)),6)
                for token in ('STYLEREF 1','SEQ Table','SEQ Chart','PAGEREF SIRAG_','REF SIRAG_','TOC \\c "Chart"'):
                    self.assertTrue(any(token in a for a in instructions),token)
            c['sections'][0]['blocks'][-1]['target']='missing'
            with self.assertRaises(ValueError):create_document(root/'invalid.docx',c)
    def test_researcher_pagination_options(self):
        from create_academic_docx import create_document
        from docx import Document
        from docx_review import NS,load_main
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for i,(profile,formats,starts,count,hidden) in enumerate([
                ({"continuous_pages":{"start":0,"cover":"visible"}},["decimal"],["0"],1,False),
                ({"continuous_pages":{"start":1,"cover":"hidden_counted"}},["decimal"],["1"],1,True),
                ({"continuous_pages":{"start":1,"cover":"excluded"}},["decimal"],["1"],2,False),
                ({"page_sections":{"preliminary_format":"arabicAbjad","main_start":1}},["arabicAbjad","decimal"],["1","1"],3,False),
                ({"page_sections":{"preliminary_format":"arabicAlpha","main_start":0}},["arabicAlpha","decimal"],["1","0"],3,False)
            ]):
                c=self.config();c["numbering"]=profile;p=root/(str(i)+".docx")
                result=create_document(p,c);self.assertEqual(result["native_rendering"],"NOT_RUN")
                doc=Document(p);self.assertEqual(len(doc.sections),count)
                self.assertEqual(doc.sections[0].different_first_page_header_footer,hidden)
                with zipfile.ZipFile(p) as z:
                    x=load_main(z)
                    self.assertEqual(x.xpath(".//w:pgNumType/@w:fmt",namespaces=NS),formats)
                    self.assertEqual(x.xpath(".//w:pgNumType/@w:start",namespaces=NS),starts)
    def test_incomplete_and_heading_only(self):
        from create_academic_docx import create_document
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'out.docx';c=self.config();c['sections'].pop()
            r=create_document(p,c);self.assertEqual(r['status'],'BLOCKED');self.assertFalse(p.exists());self.assertEqual(r['missing_or_partial'],['c'])
            c['allow_partial']=True;r=create_document(p,c);self.assertEqual(r['status'],'PARTIAL');self.assertFalse(r['all_declared_sections_complete'])
            c=self.config();c['sections'][0]['blocks']=[]
            with self.assertRaisesRegex(ValueError,'Heading-only'):create_document(Path(d)/'empty.docx',c)
    def test_equation_appendix_sequences(self):
        from create_academic_docx import create_document
        from docx_review import NS,load_main
        with tempfile.TemporaryDirectory() as d:
            c=self.config();c['lists']=['contents','equations','appendices'];c['sections'][1]['blocks'].extend([
                {'kind':'equation','id':'eq1','caption':'معادلة تجريبية','text':'A = B + C','direction':'ltr','source':'S1'},
                {'kind':'appendix','id':'app1','caption':'ملحق تجريبي','text':'بيانات اختبار','direction':'rtl','source':'S1'}])
            p=Path(d)/'out.docx';create_document(p,c)
            with zipfile.ZipFile(p) as z:
                x=load_main(z);codes=x.xpath('.//w:instrText/text()',namespaces=NS)
                for s in ['SEQ Equation','SEQ Appendix','TOC '+chr(92)+'c "Equation"','TOC '+chr(92)+'c "Appendix"']:
                    self.assertTrue(any(s in a for a in codes),s)
                self.assertIn('A = B + C',x.xpath('.//w:t/text()',namespaces=NS))
if __name__=='__main__':unittest.main()

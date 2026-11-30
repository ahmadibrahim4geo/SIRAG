import sys,unittest,tempfile,importlib.util,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('docx','lxml')),'Optional document libraries unavailable')
class ArabicProofread(unittest.TestCase):
    def test_categories_and_protection(self):
        from arabic_proofread import detect,read_rules
        self.assertGreaterEqual(len(read_rules()),60)
        x='تم إستخدام نظم المعلومات الجغرافيه. «إستخدام» (إستخدام، 2020) https://example.org/إستخدام تمهيدًا إلى النتائج.'
        r=detect(x,['spelling']);self.assertEqual([z['original'] for z in r['issues']],['إستخدام','الجغرافيه'])
        self.assertEqual(detect(x,['spelling'],protected_terms=['إستخدام'])['category_counts']['spelling'],1)
        self.assertEqual(detect('يتراوح بين 10 إلى 20 مم',['spelling'])['issues'],[])
        self.assertEqual(detect('يتراوح بين 10 إلى 20 مم',['grammar'])['issues'][0]['suggestion'],None)
        self.assertEqual(detect('المساحة ، كبيرة',['punctuation'])['issues'][0]['suggestion'],'')
        self.assertEqual(detect('مساحة الدراسة الدراسة',['style'])['issues'][0]['confidence'],'CONTEXT_REVIEW')
    def test_exact_span_and_cross_run(self):
        from docx import Document
        from arabic_proofread import scan_docx,apply_docx
        from docx_review import digest,NS,load_main
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'original.docx';o=root/'review.docx';doc=Document();doc.add_paragraph('تم إستخدام GIS في 2020.');q=doc.add_paragraph();q.add_run('الجغرا');q.add_run('فيه');doc.sections[0].header.paragraphs[0].text='إستخدام';doc.save(p);before=digest(p)
            a=scan_docx(p,['spelling']);self.assertEqual(len(a['issues']),2);self.assertFalse(a['issues'][1]['editable_single_run']);self.assertIn('word/header1.xml',a['unreviewed_parts'])
            c={'edits_approved':True,'source_sha256':before,'category':'spelling','mode':'red-underline','approved_issue_ids':[a['issues'][0]['issue_id']]}
            apply_docx(p,o,c);self.assertEqual(Document(o).paragraphs[0].text,'تم استخدام GIS في 2020.')
            with zipfile.ZipFile(o) as z:
                x=load_main(z);self.assertEqual(x.xpath('.//w:r[w:rPr/w:color[@w:val="C00000"]]/w:t/text()',namespaces=NS),['استخدام'])
            self.assertEqual(digest(p),before)
            c['approved_issue_ids']=[a['issues'][1]['issue_id']]
            with self.assertRaises(ValueError):apply_docx(p,root/'bad.docx',c)
    def test_report_only_and_highlight(self):
        from docx import Document
        from arabic_proofread import scan_docx,apply_docx
        from docx_review import digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'a.docx';o=root/'b.docx';doc=Document();doc.add_paragraph('إرتفاع وإحصاء');doc.save(p);before=digest(p);a=scan_docx(p,['spelling'])
            c={'edits_approved':True,'source_sha256':before,'category':'spelling','mode':'highlight','approved_issue_ids':[a['issues'][0]['issue_id']]}
            apply_docx(p,o,c);self.assertEqual(Document(o).paragraphs[0].text,'إرتفاع وإحصاء');self.assertEqual(digest(p),before)
            c['edits_approved']=False
            with self.assertRaises(ValueError):apply_docx(p,root/'no.docx',c)
    def test_stable_ids_and_contextual_grammar(self):
        from docx import Document
        from arabic_proofread import detect,scan_docx,apply_docx
        from docx_review import digest
        txt='الدراسة الدراسة إستخدام'
        self.assertEqual(detect(txt,['spelling'])['issues'][0]['issue_id'],next(x['issue_id'] for x in detect(txt,['style','spelling'])['issues'] if x['category']=='spelling'))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'original.docx';o=root/'review.docx';doc=Document();v='يتراوح بين 10 إلى 20 مم';doc.add_paragraph(v);doc.save(p)
            a=v.index('إلى');c={'edits_approved':True,'source_sha256':digest(p),'category':'grammar','mode':'clean','approved_custom_edits':[{'paragraph_index':0,'start':a,'end':a+3,'original':'إلى','replacement':'و','category':'grammar','rationale':'إصلاح تركيب بين مع الحفاظ على القيم','meaning_reviewed':True}]}
            apply_docx(p,o,c);self.assertEqual(Document(o).paragraphs[0].text,'يتراوح بين 10 و 20 مم')
            c['approved_custom_edits'][0].update(start=v.index('10'),end=v.index('10')+2,original='10',replacement='11')
            with self.assertRaises(RuntimeError):apply_docx(p,root/'blocked.docx',c)
            self.assertFalse((root/'blocked.docx').exists())
if __name__=='__main__':unittest.main()

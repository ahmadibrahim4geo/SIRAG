import json,sys,tempfile,unittest
from pathlib import Path
from xml.etree import ElementTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from research_project import build,sha,FOLDERS
class ProjectTest(unittest.TestCase):
    def test_full_descriptive_fixture_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);s=p/'بيانات أمطار.csv';s.write_text('value\n200\n125\n60\n15\n""\n',encoding='utf-8');h=sha(s)
            config=dict(mode='full-project',authorized=True,network_policy='DENY',data_policy='LOCAL_ONLY',contains_personal_data=False,question='Describe synthetic rainfall',source_id='synthetic-fixture',producer='Test fixture',period='synthetic year',geography='synthetic region',units='mm',value_field='value',source_description='Artificial numbers for unit tests')
            target=p/'مشروع بحث';r=build(config,s,target);self.assertEqual(r['results']['range'],185);self.assertEqual(r['results']['mean'],100);self.assertEqual(r['results']['missing'],1);self.assertEqual(sha(s),h)
            self.assertEqual(set(x.name for x in target.iterdir()),set(FOLDERS));self.assertFalse(any((target/'02_Raw_Data').iterdir()))
            m=json.loads((target/'16_Final_Delivery/DELIVERY_MANIFEST.json').read_text(encoding='utf-8'));self.assertEqual(len(m['artifacts']),11);self.assertTrue(all(sha(target/x['path'])==x['checksum'] for x in m['artifacts']));ElementTree.parse(target/'08_Charts/descriptive.svg');self.assertFalse(m['publication_allowed'])
            with self.assertRaises(ValueError):build(config,s,target)
            with self.assertRaises(ValueError):build({**config,'contains_personal_data':True},s,p/'private')
            self.assertFalse((p/'private').exists())
            with self.assertRaises(ValueError):build({**config,'unexpected':'not allowed'},s,p/'unexpected')
            self.assertTrue(all(x['artifact_id'] and x['status']=='PARTIAL' for x in m['artifacts']))
if __name__=='__main__':unittest.main()

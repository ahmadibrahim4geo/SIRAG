import copy,importlib.util,json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
@unittest.skipUnless(importlib.util.find_spec('jsonschema'),'Optional JSON Schema dependency unavailable')
class Contracts(unittest.TestCase):
    def test_schema_and_examples(self):
        from jsonschema import Draft202012Validator
        examples={
          'core/scope-contracts/task-contract.schema.json':json.loads((ROOT/'examples/task-contract.local-only.json').read_text()),
          'core/contracts/source-record.schema.json':{'source_id':'S1','title':'Synthetic metadata','access_level':'METADATA_ONLY','verification_status':'PARTIAL'},
          'core/evidence-contracts/claim-evidence.schema.json':{'claim_id':'C1','exact_claim':'Fixture assertion','access_level':'METADATA_ONLY','support_status':'UNVERIFIED'},
          'core/contracts/dataset-record.schema.json':{'dataset_id':'D1','title':'Unknown source','producer':None,'source_type':None,'license':None,'readiness':'UNKNOWN'},
          'core/contracts/method-card.schema.json':{'method_id':'M1','definition':'Draft method','assumptions':['Check design'],'data_requirements':['Data'],'validation':['Known fixture']},
          'core/contracts/analysis-run.schema.json':{'run_id':'R1','method_id':'M1','status':'NOT_RUN','input_checksums':{},'parameters':{}},
          'core/contracts/map-spec.schema.json':{'theme':'Synthetic','target_crs':None,'map_type':'point','legend_units':None,'validation_checks':['Verify CRS before rendering']},
          'core/contracts/review-issue.schema.json':{'issue_id':'I1','severity':'MAJOR','category':'contradiction','locator':'page 1','status':'PARTIAL'},
          'core/contracts/delivery-manifest.schema.json':{'artifacts':[{'artifact_id':'A1','path':'fixture.csv','status':'PARTIAL'}]},
          'core/contracts/research-project-memory.schema.json':{'project_id':'P1','consent':True,'decisions':[]}}
        for path,example in examples.items():
            with self.subTest(path=path):
                schema=json.loads((ROOT/path).read_text(encoding='utf-8'));Draft202012Validator.check_schema(schema);v=Draft202012Validator(schema);v.validate(example)
                for name in schema['required']:
                    bad=copy.deepcopy(example);bad.pop(name);self.assertFalse(v.is_valid(bad))
    def test_method_index_draft_structure(self):
        from jsonschema import Draft202012Validator
        v=Draft202012Validator(json.loads((ROOT/'core/contracts/method-card.schema.json').read_text(encoding='utf-8')))
        rows=json.loads((ROOT/'knowledge/methodologies/plan-method-index.json').read_text(encoding='utf-8'));self.assertEqual(len(rows),101);self.assertEqual(len({r['method_id'] for r in rows}),101)
        for row in rows:
            with self.subTest(method=row['method_id']):v.validate(row)
if __name__=='__main__':unittest.main()

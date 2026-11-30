import importlib.util,sys,tempfile,unittest,json,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('geopandas','pyogrio','shapely','networkx','jsonschema')),'Optional GIS dependencies unavailable')
class SchoolProject(unittest.TestCase):
    def test_school_project(self):
        import geopandas as gpd
        from shapely.geometry import Point,LineString
        from school_project import project,digest
        from xml.etree import ElementTree as ET
        crs='EPSG:32636';p={'v':(500000,0),'a':(500001,0),'b':(500010,0),'c':(499990,0),'bridge':(500000,100),'isolated':(500100,100)}
        pairs=[('v','bridge','both'),('bridge','a','both'),('v','b','forward'),('v','c','forward')]
        def points(ids,col,other=None):
            data={col:ids}
            if other:data['node_id']=other
            return gpd.GeoDataFrame(data,geometry=[Point(p[x]) for x in other or ids],crs=crs)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);s=root/'network.gpkg';out=root/'مخرجات البحث'
            layers={'nodes':points(list(p),'node_id'),'edges':gpd.GeoDataFrame({'from_id':[x[0] for x in pairs],'to_id':[x[1] for x in pairs],'direction':[x[2] for x in pairs]},geometry=[LineString([p[a],p[b]]) for a,b,_ in pairs],crs=crs),'villages':points(['V','I'],'id',['v','isolated']),'schools':points(['A','B','C'],'id',['a','b','c'])}
            for name,g in layers.items():g.to_file(s,layer=name,driver='GPKG')
            before=digest(s);conf=dict(authorized=True,network_policy='DENY',data_policy='LOCAL_ONLY',contains_personal_data=False,source_id='SYNTHETIC',source_description='Known answer bridge fixture',synthetic=True)
            with self.assertRaises(ValueError):project({**conf,'authorized':False},s,out)
            m=project(conf,s,out);self.assertEqual(digest(s),before);self.assertEqual(len(m['artifacts']),5)
            from jsonschema import Draft202012Validator
            schemas=Path(__file__).resolve().parents[1]/'core'/'contracts'
            Draft202012Validator(json.loads((schemas/'delivery-manifest.schema.json').read_text())).validate(m)
            Draft202012Validator(json.loads((schemas/'analysis-run.schema.json').read_text())).validate(json.loads((out/'method.json').read_text()))
            for a in m['artifacts']:self.assertEqual(digest(out/a['path']),a['sha256'])
            result=json.loads((out/'results.json').read_text());self.assertEqual(result['travel_time_status'],'NOT_RUN')
            rows=result['comparison'];self.assertEqual([x['school_id'] for x in rows],['B','C',None]);self.assertEqual([x['distance_m'] for x in rows],[10,10,None]);self.assertEqual(rows[0]['direct_school_ids'],'A')
            routes=gpd.read_file(out/'accessibility.gpkg',layer='routes');self.assertEqual(list(routes.geometry.length),[10,10])
            with (out/'accessibility.csv').open() as f:self.assertEqual(len(list(csv.DictReader(f))),3)
            svg=ET.parse(out/'map.svg');self.assertIn('Synthetic test data',(out/'map.svg').read_text())
            with self.assertRaises(ValueError):project(conf,s,out)
            second=root/'repeat';m2=project(conf,s,second)
            self.assertEqual((out/'results.json').read_bytes(),(second/'results.json').read_bytes())
            self.assertEqual((out/'map.svg').read_bytes(),(second/'map.svg').read_bytes())
if __name__=='__main__':unittest.main()

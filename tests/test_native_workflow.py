import importlib.util,sys,tempfile,unittest,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('numpy','scipy','rasterio','pyproj','geopandas','shapely','pyogrio','PIL','fontTools','jsonschema')),'Optional native workflow dependencies unavailable')
class NativeWorkflow(unittest.TestCase):
    def config(self,paths,steps):
        return {'id':'fixture','question':'General authorized synthetic analysis','contract':{'task_id':'fixture','intent':'local synthetic files','data_policy':'LOCAL_ONLY','network_policy':'DENY','contains_personal_data':False,'allowed_actions':['read','analyze','create_output'],'forbidden_actions':['publish','upload','overwrite'],'output_authorized':True,'input_paths':[str(p) for p in paths.values()]},'inputs':{k:{'path':str(p),'source_id':'SYN-'+k,'description':'Synthetic fixture'} for k,p in paths.items()},'steps':[{'id':id,'operation':op,'method_id':op,'purpose':'Known answer fixture','inputs':args,'parameters':params} for id,op,args,params in steps]}
    def check(self,m,out):
        from research_io import digest
        from jsonschema import Draft202012Validator
        schema=Path(__file__).resolve().parents[1]/'core'/'contracts'/'delivery-manifest.schema.json'
        Draft202012Validator(json.loads(schema.read_text())).validate(m)
        self.assertEqual(m['status'],'PARTIAL');self.assertEqual(m['scientific_acceptance'],'NOT_RUN')
        for a in m['artifacts']:self.assertEqual(digest(out/a['path']),a['checksum'])
    def test_terrain_and_landcover(self):
        import numpy as np,rasterio
        from rasterio.transform import from_origin
        from native_workflow import execute
        from research_io import digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);paths={}
            arrays={'dem':np.array([[0,1,2],[0,1,2],[0,1,2]],dtype='float64'),'before':np.array([[1,1,2],[1,2,2],[1,2,255]],dtype='uint8'),'after':np.array([[1,2,2],[1,2,1],[1,2,1]],dtype='uint8')}
            for k,a in arrays.items():
                p=root/(k+'.tif');paths[k]=p
                with rasterio.open(p,'w',driver='GTiff',width=3,height=3,count=1,dtype=str(a.dtype),crs='EPSG:6933',transform=from_origin(0,3,1,1),nodata=255 if k!='dem' else -9999) as f:f.write(a,1)
            hashes={k:digest(v) for k,v in paths.items()}
            s=self.config(paths,[('slope','slope',['dem'],{'vertical_metres':True}),('change','raster-change',['before','after'],{'harmonized_classes_confirmed':True}),('distance','proximity',['change'],{'source_code':1})]);out=root/'out'
            m=execute(s,out);self.check(m,out);self.assertEqual(m['steps'][1]['result']['changed_cells'],2);self.assertEqual(m['steps'][1]['result']['missing_cells'],1)
            with rasterio.open(out/'slope.tif') as f:self.assertAlmostEqual(f.read(1)[1,1],45)
            with rasterio.open(out/'distance.tif') as f:self.assertEqual(f.read(1)[0,1],0)
            self.assertEqual({k:digest(v) for k,v in paths.items()},hashes)
            with self.assertRaises(ValueError):execute(s,out)
    def test_vector_and_map(self):
        import geopandas as gpd
        from shapely.geometry import box
        from native_workflow import execute
        from PIL import Image
        font=Path(os.environ.get('SIRAG_TEST_ARABIC_FONT','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
        if not font.is_file():self.skipTest('Local font fixture unavailable')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'areas.gpkg';b=root/'mask.gpkg'
            gpd.GeoDataFrame({'density':[10.,30.]},geometry=[box(0,0,100,100),box(100,0,200,100)],crs='EPSG:32636').to_file(a,layer='areas',driver='GPKG')
            gpd.GeoDataFrame({'mask':[1]},geometry=[box(0,0,200,50)],crs='EPSG:32636').to_file(b,layer='mask',driver='GPKG')
            spec={'title':'Synthetic density map','source':'Synthetic fixture','units':'persons per km2','normalization':'population / area (supplied rate)','field':'density','value_kind':'density','language':'en','breaks':[0,20,50],'colors':['#C6DBEF','#2171B5']}
            s=self.config({'areas':a,'mask':b,'font':font},[('clip','clip',['areas','mask'],{'layer':'areas','mask_layer':'mask'}),('map','choropleth',['clip','font'],{'layer':'result','spec':spec})]);out=root/'outputs'
            m=execute(s,out);self.check(m,out);self.assertEqual(m['steps'][1]['result']['class_counts'],[1,1]);self.assertEqual(gpd.read_file(out/'clip.gpkg').geometry.area.sum(),10000)
            with Image.open(out/'map.png') as image:self.assertEqual(image.size,(1600,1200))
            s['contract']['input_paths']=[str(a),str(b)]
            with self.assertRaises(ValueError):execute(s,root/'unauthorized')
            self.assertFalse((root/'unauthorized').exists())
    def test_pipeline_rejects_unknown_and_failed_steps(self):
        import numpy as np,rasterio
        from rasterio.transform import from_origin
        from native_workflow import execute
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'a.tif'
            with rasterio.open(p,'w',driver='GTiff',width=2,height=2,count=1,dtype='uint8',crs='EPSG:32636',transform=from_origin(0,2,1,1)) as f:f.write(np.ones((2,2),dtype='uint8'),1)
            s=self.config({'a':p},[('first','proximity',['a'],{'source_code':9}),('second','proximity',['first'],{'source_code':0})])
            m=execute(s,root/'failed');self.assertEqual([x['status'] for x in m['steps']],['FAIL','NOT_RUN']);self.assertFalse((root/'failed'/'second.tif').exists())
            s['steps'][0]['operation']='arbitrary-shell'
            with self.assertRaises(ValueError):execute(s,root/'blocked')
            self.assertFalse((root/'blocked').exists())
if __name__=='__main__':unittest.main()

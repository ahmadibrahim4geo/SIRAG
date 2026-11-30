import sys,unittest,importlib.util,tempfile,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('numpy','rasterio','pyproj')),'Optional raster science dependencies unavailable')
class RasterScience(unittest.TestCase):
    def write(self,p,a):
        import numpy as np,rasterio
        from rasterio.transform import from_origin
        a=np.array(a,dtype=float)
        with rasterio.open(p,'w',driver='GTiff',count=1,height=a.shape[0],width=a.shape[1],dtype='float64',crs='EPSG:32636',transform=from_origin(0,100,1,1),nodata=float('nan')) as d:d.write(a,1)
        return p
    def grid(self,p):
        import rasterio
        with rasterio.open(p) as d:return d.read(1)
    def test_terrain(self):
        import numpy as np
        from raster_science import terrain_product
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=self.write(root/'dem.tif',[[0,1,2],[0,1,2],[0,1,2]])
            for op,expected in [('aspect',270),('tpi',0),('tri',math.sqrt(6)),('hillshade',255),('laplacian',0),('profile-curvature',0),('plan-curvature',0)]:
                o=root/(op+'.tif');terrain_product(a,o,op,True,270,45);g=self.grid(o);self.assertAlmostEqual(g[1,1],expected);self.assertTrue(np.isnan(g[0,0]))
            b=self.write(root/'flat.tif',[[1]*3]*3);terrain_product(b,root/'flat-aspect.tif','aspect',True);self.assertTrue(np.isnan(self.grid(root/'flat-aspect.tif')).all())
    def test_spectral(self):
        import numpy as np
        from raster_science import spectral_product
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);nir=self.write(root/'nir.tif',[[.6,np.nan]]);red=self.write(root/'red.tif',[[.2,.2]]);sw=self.write(root/'swir.tif',[[.3,.1]]);blue=self.write(root/'blue.tif',[[.1,.1]])
            for idx,roles,paths,exp in [('NDVI',['nir','red'],[nir,red],.5),('NDMI',['nir','swir1'],[nir,sw],1/3),('SAVI',['nir','red'],[nir,red],.6/1.3),('EVI',['nir','red','blue'],[nir,red,blue],1/2.05),('NDBI',['swir1','nir'],[sw,nir],-1/3)]:
                o=root/(idx+'.tif');spectral_product(paths,o,idx,roles,True,.5 if idx=='SAVI' else None);g=self.grid(o);self.assertAlmostEqual(g[0,0],exp);self.assertTrue(np.isnan(g[0,1]))
            with self.assertRaises(ValueError):spectral_product([nir,red],root/'bad.tif','NDVI',['red','nir'],True)
    def test_cost_barrier(self):
        import numpy as np
        from raster_science import cost_distance
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=self.write(root/'cost.tif',[[1,1,1],[1,np.nan,1],[1,1,1]]);s=self.write(root/'source.tif',[[1,0,0],[0,0,0],[0,0,0]])
            o=root/'distance.tif';cost_distance(a,s,o,1,'s/m',8,True);g=self.grid(o);self.assertEqual(g[2,2],4);self.assertTrue(np.isnan(g[1,1]));self.assertEqual(g[0,0],0)
            a=self.write(root/'blocked.tif',[[1,np.nan],[np.nan,1]]);s=self.write(root/'source2.tif',[[1,0],[0,0]])
            r=cost_distance(a,s,root/'blocked-out.tif',1,'s/m',8,True);self.assertEqual(r['unreachable_cells'],1)
    def test_drainage_flat_and_catchment(self):
        import numpy as np
        from raster_science import drainage_product
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=self.write(root/'dem.tif',[[3,3,3,1]])
            for policy,expected in [('strict',[1,1,1,2]),('route_to_lower',[1,2,3,4])]:
                o=root/(policy+'.tif');drainage_product(a,o,'accumulation',True,policy);np.testing.assert_array_equal(self.grid(o)[0],expected)
            for op,params,exp in [('direction',{},[1,1,1,0]),('watershed',{'outlets':[[0,3]]},[1,1,1,1]),('streams',{'stream_threshold_cells':3},[0,0,1,1])]:
                o=root/(op+'.tif');drainage_product(a,o,op,True,'route_to_lower',**params);np.testing.assert_array_equal(self.grid(o)[0],exp)
    def test_native_composition(self):
        from native_workflow import execute
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=self.write(root/'dem.tif',[[3,3,3,1]])
            cfg={'id':'drainage','question':'Synthetic drainage','contract':{'data_policy':'LOCAL_ONLY','network_policy':'DENY','contains_personal_data':False,'allowed_actions':['read','analyze','create_output'],'forbidden_actions':[],'output_authorized':True,'input_paths':[str(p)]},'inputs':{'dem':{'path':str(p),'source_id':'S1','description':'Synthetic DEM'}},'steps':[{'id':'stream','operation':'drainage-product','method_id':'stream-extraction','purpose':'Known answer','inputs':['dem'],'parameters':{'operation':'streams','vertical_metres':True,'flat_policy':'route_to_lower','stream_threshold_cells':3}},{'id':'distance','operation':'proximity','method_id':'proximity','purpose':'Distance to stream','inputs':['stream'],'parameters':{'source_code':1}}]}
            result=execute(cfg,root/'out');self.assertEqual(result['status'],'PARTIAL',result);self.assertEqual(len(result['artifacts']),2);self.assertEqual(self.grid(root/'out'/'distance.tif')[0,0],2)
if __name__=='__main__':unittest.main()

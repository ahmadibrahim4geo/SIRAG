import importlib.util,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('numpy','scipy','rasterio','pyproj')),'Optional raster dependencies unavailable')
class HydrologyRaster(unittest.TestCase):
    def test_proximity_and_fill(self):
        import rasterio,numpy as np
        from rasterio.transform import from_origin
        from raster_operations import run
        from research_io import digest
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.tif';q=Path(d)/'dist.tif';f=Path(d)/'fill.tif';a=np.array([[5,5,5],[5,1,5],[5,5,5]],dtype=float)
            with rasterio.open(p,'w',driver='GTiff',width=3,height=3,count=1,dtype='float64',crs='EPSG:32636',transform=from_origin(0,6,2,2),nodata=-9999) as out:out.write(a,1)
            with self.assertRaises(ValueError):run('proximity',p,q)
            h=digest(p);r=run('proximity',p,q,source_code=1);self.assertEqual(r['source_cells'],1)
            with rasterio.open(q) as out:self.assertTrue(np.allclose(out.read(1),[[2*2**.5,2,2*2**.5],[2,0,2],[2*2**.5,2,2*2**.5]]))
            with self.assertRaises(ValueError):run('fill',p,f,vertical_metres=True)
            r=run('fill',p,f,vertical_metres=True,artificial_sinks_confirmed=True);self.assertEqual(r['changed_cells'],1);self.assertEqual(r['max_fill_m'],4);self.assertEqual(digest(p),h)
            with rasterio.open(f) as out:self.assertTrue(np.all(out.read(1)==5))
    def test_nodata_barrier(self):
        import numpy as np
        from raster_operations import fill_depressions
        a=np.array([[5,5,5,5,5],[5,np.nan,np.nan,np.nan,5],[5,np.nan,1,np.nan,5],[5,np.nan,np.nan,np.nan,5],[5,5,5,5,5]])
        with self.assertRaises(ValueError):fill_depressions(a,8,True)
if __name__=='__main__':unittest.main()

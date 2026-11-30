import importlib.util,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ("rasterio","numpy")),"optional raster libraries unavailable")
class RasterTest(unittest.TestCase):
    def test_ndvi_fixture(self):
        import numpy as np, rasterio
        from rasterio.transform import from_origin
        from native_gis import raster_ndvi
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); n=d/"n.tif"; r=d/"r.tif"; o=d/"out.tif"
            profile=dict(driver="GTiff",width=2,height=1,count=1,dtype="float32",crs="EPSG:32636",transform=from_origin(0,30,30,30),nodata=-9999)
            for p,values in ((n,[.6,-9999]),(r,[.2,.2])):
                with rasterio.open(p,"w",**profile) as ds: ds.write(np.array([values],dtype="float32"),1)
            raster_ndvi(n,r,o)
            with rasterio.open(o) as ds:
                a=ds.read(1); self.assertAlmostEqual(float(a[0,0]),.5,places=5); self.assertEqual(float(a[0,1]),-9999)
if __name__=="__main__": unittest.main()

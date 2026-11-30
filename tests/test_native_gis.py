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
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ("geopandas","pyogrio","shapely")),"optional vector libraries unavailable")
class VectorTest(unittest.TestCase):
    def test_buffer_clip_reproject(self):
        import geopandas as gpd
        from shapely.geometry import Point,box
        from native_gis import vector_operation
        from research_io import digest
        import math
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'point.gpkg';a=root/'area.gpkg';m=root/'mask.gpkg';b=root/'buffer.gpkg';cl=root/'clip.gpkg';r=root/'geo.gpkg'
            gpd.GeoDataFrame({'id':[1]},geometry=[Point(500000,3000000)],crs='EPSG:32636').to_file(p,layer='point',driver='GPKG')
            gpd.GeoDataFrame({'id':[1]},geometry=[box(0,0,10,10)],crs='EPSG:32636').to_file(a,layer='area',driver='GPKG')
            gpd.GeoDataFrame({'id':[2]},geometry=[box(5,0,10,10)],crs='EPSG:32636').to_file(m,layer='mask',driver='GPKG')
            hashes=[digest(x) for x in (p,a,m)]
            with self.assertRaises(ValueError):vector_operation('buffer',p,b,distance=float('nan'))
            vector_operation('buffer',p,b,distance=10)
            g=gpd.read_file(b);self.assertAlmostEqual(g.geometry.area.iloc[0],math.pi*100,delta=1)
            vector_operation('clip',a,cl,mask=m);self.assertAlmostEqual(gpd.read_file(cl).geometry.area.iloc[0],50)
            vector_operation('reproject',p,r,crs='EPSG:4326');self.assertEqual(gpd.read_file(r).crs.to_epsg(),4326)
            self.assertEqual(hashes,[digest(x) for x in (p,a,m)])
            with self.assertRaises(ValueError):vector_operation('clip',a,cl,mask=m)
if __name__=="__main__": unittest.main()

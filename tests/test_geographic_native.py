import importlib.util,sys,tempfile,unittest,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import geographic_native as g
def has(*names):return all(importlib.util.find_spec(x) for x in names)
class Geography(unittest.TestCase):
    @unittest.skipUnless(has('pyproj','numpy'),'Optional geodesic dependencies unavailable')
    def test_geodesic(self):
        self.assertAlmostEqual(g.geodesic([0,0],[1,0],'EPSG:4326','lon_lat')['distance_m'],111319.490793,places=5)
        self.assertAlmostEqual(g.geodesic([179,0],[-179,0],'EPSG:4326','lon_lat')['distance_m'],222638.981587,places=5)
        self.assertAlmostEqual(g.geodesic([0,90],[180,90],'EPSG:4326','lon_lat')['distance_m'],0)
        with self.assertRaises(ValueError):g.geodesic([0,91],[1,0],'EPSG:4326','lon_lat')
    @unittest.skipUnless(has('networkx'),'Optional network dependency unavailable')
    def test_centrality(self):
        r=g.centrality(['A','B','C'],[['A','B'],['B','C']],False,False)['results'];self.assertEqual(r[1]['betweenness'],1);self.assertEqual(r[0]['degree'],.5)
        d=g.centrality(['A','B','C'],[['A','B',1],['B','C',2]],True,True)['results'];self.assertEqual(d[0]['in_degree'],0);self.assertEqual(d[1]['out_degree'],.5)
        with self.assertRaises(ValueError):g.centrality(['A','B'],[['A','B',0]],True,True)
    @unittest.skipUnless(has('pyproj','numpy'),'Optional KDE dependencies unavailable')
    def test_kde(self):
        r=g.kernel_density([[0,0]],[[0,0],[5,0],[10,0]],10,[2],'EPSG:32636')['values']
        self.assertAlmostEqual(r[0],6/(100*math.pi));self.assertAlmostEqual(r[1],r[0]*.75**2);self.assertEqual(r[2],0)
        with self.assertRaises(ValueError):g.kernel_density([[0,0]],[[0,0]],1,[1],'EPSG:4326')
    @unittest.skipUnless(has('scipy','numpy','pyproj'),'Optional RBF dependencies unavailable')
    def test_rbf(self):
        r=g.rbf([[0,0],[1,0],[0,1],[1,1]],[1,3,4,6],[[.5,.5],[2,2]],'EPSG:32636',0)
        self.assertAlmostEqual(r['values'][0],3.5);self.assertIsNone(r['values'][1])
        with self.assertRaises(ValueError):g.rbf([[0,0],[1,0],[2,0]],[1,2,3],[[.5,0]],'EPSG:32636',0)
    @unittest.skipUnless(has('numpy'),'Optional numeric dependency unavailable')
    def test_curvature(self):
        a=[[x*x+2*y*y for x in [-1,0,1]] for y in [-1,0,1]]
        self.assertEqual(g.curvature(a,1,1,True)['laplacian_per_m'],6)
        with self.assertRaises(ValueError):g.curvature(a,1,1,False)
    @unittest.skipUnless(has('rasterio','pyproj','numpy'),'Optional raster dependencies unavailable')
    def test_profile_and_los(self):
        import rasterio,numpy as np
        from rasterio.transform import from_origin
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'dem.tif'
            with rasterio.open(p,'w',driver='GTiff',width=3,height=1,count=1,dtype='float64',crs='EPSG:32636',transform=from_origin(0,1,1,1)) as f:f.write(np.array([[0.,10.,0.]]),1)
            r=g.profile(p,[.5,.5],[2.5,.5],1,True);self.assertEqual(r['elevation_m'],[0,10,0])
            self.assertFalse(g.sampled_los(r['distance_m'],r['elevation_m'],1,1,True)['visible']);self.assertTrue(g.sampled_los(r['distance_m'],r['elevation_m'],20,20,True)['visible'])
            self.assertIsNone(g.sampled_los([0,1,2],[0,None,0],1,1,True)['visible'])
    @unittest.skipUnless(has('shapely','pyproj'),'Optional vector dependencies unavailable')
    def test_areal(self):
        from shapely.geometry import box
        s=[{'id':'s','wkt':box(0,0,10,10).wkt,'total':100}]
        t=[{'id':'a','wkt':box(0,0,5,10).wkt},{'id':'b','wkt':box(5,0,8,10).wkt}]
        r=g.areal_interpolation(s,t,'EPSG:6933',True);self.assertEqual(r['targets'][0]['estimated_total'],50);self.assertEqual(r['allocated_total'],80);self.assertEqual(r['unallocated_total'],20)
        with self.assertRaises(ValueError):g.areal_interpolation(s,t,'EPSG:32636',True)
        with self.assertRaises(ValueError):g.areal_interpolation(s,t+[{'id':'c','wkt':box(0,0,2,2).wkt}],'EPSG:6933',True)
    @unittest.skipUnless(has('rasterio','numpy'),'Optional raster dependencies unavailable')
    def test_lst(self):
        import rasterio,numpy as np
        from rasterio.transform import from_origin
        from research_io import digest
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'raw.tif';q=Path(d)/'temp.tif'
            with rasterio.open(p,'w',driver='GTiff',width=2,height=1,count=1,dtype='uint16',crs='EPSG:32636',transform=from_origin(0,30,30,30),nodata=0) as f:f.write(np.array([[44947,0]],dtype='uint16'),1)
            before=digest(p);r=g.landsat_temperature(p,q,'C2_L2_ST',[1,65455],'K',True);self.assertEqual(r['valid_cells'],1);self.assertEqual(digest(p),before)
            with rasterio.open(q) as f:self.assertAlmostEqual(f.read(1)[0,0],302.62974494,places=5);self.assertTrue(np.isnan(f.read(1)[0,1]));self.assertEqual(f.units[0],'K')
            with self.assertRaises(ValueError):g.landsat_temperature(p,q,'C2_L2_ST',[1,65455],'K',True)
if __name__=='__main__':unittest.main()

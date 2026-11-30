import importlib.util,sys,unittest,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import advanced_spatial as a
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('numpy','scipy','pyproj')),'Optional spatial dependencies unavailable')
class Spatial(unittest.TestCase):
    def test_kriging(self):
        p=[[0,0],[1,0],[0,1],[1,1]]
        r=a.ordinary_kriging(p,[2,4,6,8],[[0,0],[.5,.5],[2,2]],'EPSG:32636',1,2,True)
        self.assertAlmostEqual(r['results'][0]['prediction'],2);self.assertAlmostEqual(r['results'][0]['model_variance'],0);self.assertAlmostEqual(r['results'][1]['prediction'],5);self.assertIsNone(r['results'][2])
        with self.assertRaises(ValueError):a.ordinary_kriging(p,[2,4,6,8],[[0,0]],'EPSG:32636',1,2,False)
    def test_regression(self):
        p=[[0,0],[1,0],[2,0],[3,0],[4,0],[5,0]]
        r=a.local_regression(p,[1,3,5,7,9,11],[[i] for i in range(6)],[[2,0]],'EPSG:32636',10)
        self.assertAlmostEqual(r['results'][0]['coefficients'][0],1);self.assertAlmostEqual(r['results'][0]['coefficients'][1],2)
        self.assertIsNone(a.local_regression(p,[1,3,5,7,9,11],[[1] for i in range(6)],[[2,0]],'EPSG:32636',10)['results'][0])
    def test_pattern(self):
        p=[[1,1],[2,1],[5,1],[6,1]];args=(p,[0,0,10,10],'EPSG:32636',99,42,True)
        r=a.point_pattern(*args);self.assertEqual(r,a.point_pattern(*args));self.assertEqual(r['observed_mean_nn_m'],1);self.assertGreaterEqual(r['lower_tail_p'],.01)
        with self.assertRaises(ValueError):a.point_pattern(p,[0,0,1,1],'EPSG:32636',99,42,True)
    def test_compactness(self):
        self.assertAlmostEqual(a.compactness(math.pi,2*math.pi,True)['polsby_popper'],1);self.assertAlmostEqual(a.compactness(1,4,True)['polsby_popper'],math.pi/4)
        with self.assertRaises(ValueError):a.compactness(100,1,True)
    def test_horizon(self):
        r=a.horizon([0,90],[10,20],[[10,0],[0,20]],0,True)
        self.assertAlmostEqual(r['horizon'][0]['elevation_angle_deg'],45);self.assertEqual(r['horizon'][1]['distance_m'],20)
        self.assertIsNone(a.horizon([0],[10,20],[[None,0]],0,True)['horizon'][0])
if __name__=='__main__':unittest.main()

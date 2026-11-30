import importlib.util,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import environment_native as e
@unittest.skipUnless(importlib.util.find_spec('numpy'),'Optional NumPy unavailable')
class Environment(unittest.TestCase):
    def test_flood_scenario_and_unknown(self):
        r=e.flood_exposure([[0,2],[None,1]],[[100,200],[50,None]],[[.2,.5],[.4,.3]],100,'s1',0,True,{'depth':'S1','assets':'S2','damage':'S3'})
        self.assertEqual(r['inundated_area_m2_above_threshold'],200);self.assertEqual(r['known_exposed_amount'],200);self.assertEqual(r['known_scenario_damage_amount'],100);self.assertEqual(r['scenario_damage_grid'],[[0,100],[None,None]]);self.assertEqual(r['unknown_depth_cells'],1)
        with self.assertRaises(ValueError):e.flood_exposure([[1]],[[10]],[[2]],1,'s1',0,True,{'depth':'S1','assets':'S2','damage':'S3'})
    def test_degradation(self):
        r=e.degradation_screen([[0,-1,1,None,1]],[[0,1,0,0,1]],[[0,None,0,0,1]],[[1,1,1,1,0]],True)
        self.assertEqual(r['categories'],[[0,-1,1,None,None]]);self.assertEqual(r['counts']['unknown_dryland'],1)
    def test_viewshed(self):
        r=e.viewshed([[0,0,0,0]],1,1,[0,0],1,1,10,True,True)
        self.assertEqual(r['visibility'],[[1,1,1,1]])
        r=e.viewshed([[0,10,0,0]],1,1,[0,0],1,1,10,True,True);self.assertEqual(r['visibility'],[[1,1,0,0]])
        r=e.viewshed([[0,None,0]],1,1,[0,0],1,1,10,True,True);self.assertIsNone(r['visibility'][0][2])
        r=e.viewshed([[0,0,0]],1,1,[0,0],1,1,1.5,True,True);self.assertIsNone(r['visibility'][0][2])
        with self.assertRaises(ValueError):e.viewshed([[0,0]],1,1,[0,0],1,1,10,True,False)
if __name__=='__main__':unittest.main()

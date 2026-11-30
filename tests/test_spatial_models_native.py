import importlib.util,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import spatial_models_native as m
def has(*names):return all(importlib.util.find_spec(x) for x in names)
class SpatialModels(unittest.TestCase):
    @unittest.skipUnless(has('numpy'),'Optional NumPy unavailable')
    def test_spatial_error(self):
        n=6;w=[[1 if j==(i+1)%n else 0 for j in range(n)] for i in range(n)]
        r=m.spatial_error([1,3,5,7,9,11],[[i] for i in range(n)],w,.4,True)
        self.assertAlmostEqual(r['coefficients'][0],1);self.assertAlmostEqual(r['coefficients'][1],2);self.assertIsNone(r['residual_moran_descriptive'])
        with self.assertRaises(ValueError):m.spatial_error([1,3,5,7,9,11],[[i] for i in range(n)],w,1,True)
    def fixture(self,task):
        def data(offset,block,n):
            v=[i%2 for i in range(n)]
            return {'id':[block+str(i) for i in range(n)],'xy':[[offset+i,0] for i in range(n)],'block':[block]*n,'features':[[x] for x in v],'target':[('A' if x==0 else 'B') if task=='classification' else float(10*x) for x in v]}
        return data(0,'train',40),data(1000,'test',10)
    @unittest.skipUnless(has('numpy','scipy','pyproj','sklearn'),'Optional random forest dependencies unavailable')
    def test_rf_classification_and_regression(self):
        for task in ('classification','regression'):
            a,b=self.fixture(task);r=m.fit_model('random-forest',task,a,b,'EPSG:32636',100,7,40,3,['f'])
            self.assertEqual(r['test_count'],10)
            if task=='classification':self.assertEqual(r['metrics']['accuracy'],1)
            else:self.assertLess(r['metrics']['rmse'],r['metrics']['baseline_rmse'])
            b['block']=['train']*10
            with self.assertRaises(ValueError):m.fit_model('random-forest',task,a,b,'EPSG:32636',100,7,40,3,['f'])
    @unittest.skipUnless(has('numpy','scipy','pyproj','sklearn','xgboost'),'Optional XGBoost dependencies unavailable')
    def test_xgboost(self):
        for task in ('classification','regression'):
            a,b=self.fixture(task);r=m.fit_model('xgboost',task,a,b,'EPSG:32636',100,7,40,3,['f'])
            if task=='classification':self.assertEqual(r['metrics']['accuracy'],1)
            else:self.assertLess(r['metrics']['rmse'],r['metrics']['baseline_rmse'])
            self.assertGreater(r['minimum_observed_separation_m'],100)
if __name__=='__main__':unittest.main()

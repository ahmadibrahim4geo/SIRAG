import sys,unittest,importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('numpy','scipy','pyproj','sklearn','xgboost')),'Optional spatial CV dependencies unavailable')
class SpatialCV(unittest.TestCase):
    def samples(self,features=False,classification=False):
        out=[]
        for block in range(3):
            for i,(x,y) in enumerate([(0,0),(10,0),(0,10),(10,10),(5,5),(4,7)]):
                xx=1000*block+x;z=i%2
                row={'id':str(block)+'-'+str(i),'block':str(block),'xy':[xx,y],'target':('A' if z==0 else 'B') if classification else (10*z if features else 3+xx*.01+y*.02)}
                if features:row['features']=[z]
                out.append(row)
        return out
    def test_interpolation_cv(self):
        from spatial_cross_validation import spatial_cv
        for algorithm,parameters in [('idw',{'power':2}),('rbf',{'smoothing':0}),('kriging',{'range_m':1000,'sill':10,'stationarity_confirmed':True})]:
            r=spatial_cv(self.samples(),algorithm,'regression','EPSG:32636',100,parameters,True,allow_extrapolation=True)
            self.assertEqual(r['pooled_metrics']['count'],18);self.assertEqual(len(r['folds']),3);self.assertTrue(all(f['minimum_observed_separation_m']>=100 for f in r['folds']))
            if algorithm=='rbf':self.assertLess(r['pooled_metrics']['rmse'],1e-7)
    def test_geoai_cv(self):
        from spatial_cross_validation import spatial_cv
        for alg in ('random-forest','xgboost'):
            for task in ('classification','regression'):
                r=spatial_cv(self.samples(True,task=='classification'),alg,task,'EPSG:32636',100,{'seed':7,'n_estimators':40,'max_depth':3},True,['f'])
                self.assertEqual(r['pooled_metrics']['count'],18)
                if task=='classification':self.assertEqual(r['pooled_metrics']['accuracy'],1)
                else:self.assertLess(r['pooled_metrics']['rmse'],r['pooled_baseline']['rmse'])
    def test_leakage_and_extrapolation(self):
        from spatial_cross_validation import spatial_cv
        s=self.samples()
        with self.assertRaisesRegex(ValueError,'extrapolation'):spatial_cv(s,'idw','regression','EPSG:32636',100,{'power':2},True)
        with self.assertRaisesRegex(ValueError,'separation'):spatial_cv(s,'idw','regression','EPSG:32636',2000,{'power':2},True,allow_extrapolation=True)
        s[1]['xy']=s[0]['xy']
        with self.assertRaisesRegex(ValueError,'Duplicate coordinates'):spatial_cv(s,'idw','regression','EPSG:32636',100,{'power':2},True,allow_extrapolation=True)
if __name__=='__main__':unittest.main()

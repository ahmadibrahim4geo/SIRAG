import sys,unittest,importlib.util,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('numpy','scipy')),'Optional native science libraries unavailable')
class DeepScience(unittest.TestCase):
    def test_adjustment(self):
        from spatial_inference import adjust_pvalues
        for a,b in zip(adjust_pvalues([.01,.04,.03,.2]),[.04,.09,.09,.2]):self.assertAlmostEqual(a,b)
        self.assertEqual(adjust_pvalues([.01,.5],'bonferroni'),[.02,1.])
    def spatial(self,kind):
        n=8;w=[[float(abs(i-j)==1 or kind=='gi-star' and i==j) for j in range(n)] for i in range(n)]
        return dict(values=[1,2,1,2,8,9,8,9],weights=w,ids=[str(i) for i in range(n)],statistic=kind,permutations=199,seed=21,alternative='two-sided',alpha=.05,assumptions={k:True for k in ('exchangeability_reviewed','weight_design_reviewed','sampling_design_reviewed','multiple_testing_family_reviewed')})
    def test_global_moran(self):
        import numpy as np
        from spatial_inference import spatial_permutation
        p=self.spatial('global-moran');r=spatial_permutation(**p);z=np.array(p['values'])-5;w=np.array(p['weights']);self.assertAlmostEqual(r['observed'],8*(z@w@z)/(w.sum()*(z@z)));self.assertEqual(r['expected_under_randomization'],-1/7);self.assertEqual(r,spatial_permutation(**p));self.assertGreaterEqual(r['p_value'],1/200)
    def test_local_moran(self):
        from spatial_inference import spatial_permutation
        p=self.spatial('local-moran');r=spatial_permutation(**p);self.assertEqual(r['tested_count'],8);self.assertEqual(r['family_size'],8);self.assertEqual(r['results'][0]['pattern'],'LL');self.assertTrue(all(x['p_adjusted']>=x['p_value'] for x in r['results']))
        p['weights'][0]=[0]*8;self.assertEqual(spatial_permutation(**p)['results'][0]['reason'],'ISOLATE')
        p['assumptions']['exchangeability_reviewed']=False;self.assertEqual(spatial_permutation(**p)['status'],'BLOCKED')
    def test_gi_star(self):
        import numpy as np
        from spatial_inference import spatial_permutation
        p=self.spatial('gi-star');r=spatial_permutation(**p);x=np.array(p['values']);w=np.array(p['weights'][0]);expected=(w@x-x.mean()*w.sum())/(x.std()*math.sqrt((8*(w@w)-w.sum()**2)/7));self.assertAlmostEqual(r['results'][0]['observed'],expected);self.assertEqual(r['results'][0]['pattern'],'LOW_SCORE');p['weights'][0][0]=0
        with self.assertRaises(ValueError):spatial_permutation(**p)
    def test_spi_gamma(self):
        from climate_indices import spi_monthly
        records=[{'year':y,'month':m,'precip_mm':float(5+(y-1990)*2+m)} for y in range(1990,2022) for m in range(1,13)]
        r=spi_monthly(records,3,1991,2020,True);self.assertTrue(all(x['status']=='FITTED' for x in r['fits']));self.assertEqual(r['series'][0]['status'],'MISSING_ACCUMULATION');self.assertGreater(r['series'][-1]['spi'],r['series'][23]['spi']);self.assertEqual(r['series'][2]['accumulation_mm'],21)
        records[-2]['precip_mm']=None;self.assertIsNone(spi_monthly(records,3,1991,2020,True)['series'][-1]['spi'])
    def test_spi_zeros_and_insufficient(self):
        from climate_indices import spi_monthly
        records=[{'year':y,'month':m,'precip_mm':0 if y%5==0 else (y%13+1)*m} for y in range(1990,2021) for m in range(1,13)]
        r=spi_monthly(records,1,1991,2020,True);self.assertAlmostEqual(r['fits'][0]['zero_probability'],.2);self.assertAlmostEqual(r['series'][-1]['spi'],-1.2815515655446,places=8)
        records[12]['precip_mm']=None;self.assertEqual(spi_monthly(records,1,1991,2020,True)['fits'][0]['status'],'BLOCKED')
        with self.assertRaises(ValueError):spi_monthly(records,1,2001,2020,True)
    def assumptions(self):
        return {k:True for k in ('sampling_design_reviewed','independent_units','no_unmodeled_spatial_temporal_dependence','missingness_reviewed','paired_observations','difference_normality_reviewed','independent_groups','normality_reviewed','equal_variance_reviewed','ordinal_or_continuous_reviewed','independent_counts','mutually_exclusive_categories')}
    def test_paired(self):
        from statistical_inference import inference
        r=inference('paired-t',groups=[[2,4,7,10],[1,2,4,6]],assumptions=self.assumptions());self.assertAlmostEqual(r['effect']['value'],2.5);self.assertAlmostEqual(r['statistic'],2.5/(math.sqrt(5/3)/2));self.assertTrue(r['confidence_interval'][0]<2.5<r['confidence_interval'][1])
        a=self.assumptions();a['no_unmodeled_spatial_temporal_dependence']=False;self.assertFalse(inference('paired-t',groups=[[1,2,3],[2,3,4]],assumptions=a)['test_executed'])
    def test_anova_rank(self):
        from statistical_inference import inference
        from scipy.stats import f
        g=[[1,2,3,4,5],[6,7,8,9,10],[11,12,13,14,15]]
        r=inference('anova',groups=g,assumptions=self.assumptions());self.assertAlmostEqual(r['statistic'],50);self.assertAlmostEqual(r['effect']['value'],.8928571428571429)
        r=inference('welch-anova',groups=g,assumptions=self.assumptions());self.assertAlmostEqual(r['statistic'],600/13);self.assertAlmostEqual(r['p_value'],f.sf(600/13,2,8))
        r=inference('mann-whitney',groups=g[:2],assumptions=self.assumptions());self.assertEqual(r['effect']['value'],-1.)
        self.assertGreater(inference('kruskal',groups=g,assumptions=self.assumptions())['statistic'],0)
    def test_chi_square(self):
        from statistical_inference import inference
        r=inference('chi-square',table=[[20,10],[10,20]],assumptions=self.assumptions());self.assertAlmostEqual(r['statistic'],20/3);self.assertAlmostEqual(r['effect']['value'],1/3)
        self.assertEqual(inference('chi-square',table=[[1,0],[0,1]],assumptions=self.assumptions())['status'],'BLOCKED')
if __name__=='__main__':unittest.main()

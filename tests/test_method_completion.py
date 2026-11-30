import sys,unittest,importlib.util,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
class BasinMetrics(unittest.TestCase):
    def reaches(self):
        return [{"id":i,"from":a,"to":b,"length_m":l} for i,a,b,l in [("a","A","X",100),("b","B","X",200),("c","X","Y",50),("d","Y","O",50)]]
    def test_known_basin(self):
        from basin_morphometry import basin_metrics
        r=basin_metrics(self.reaches(),1000000,4000,1500,100,True)
        self.assertEqual(r["maximum_order"],2);self.assertEqual(r["total_channel_length_m"],400);self.assertEqual(r["longest_network_path_m"],300)
        self.assertAlmostEqual(r["drainage_density_km_per_km2"],.4);self.assertEqual(r["by_order"][0]["segment_count"],2);self.assertEqual(r["by_order"][1]["segment_count"],1);self.assertEqual(r["by_order"][0]["bifurcation_ratio_to_next"],2)
    def test_invalid_network(self):
        from basin_morphometry import basin_metrics
        for extra in [{"id":"e","from":"A","to":"Q","length_m":1},{"id":"e","from":"Q","to":"R","length_m":1}]:
            with self.assertRaises(ValueError):basin_metrics(self.reaches()+[extra],1e6,4000,1500,100,True)
        with self.assertRaises(ValueError):basin_metrics(self.reaches(),1e6,4000,1500,100,False)
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ("numpy","scipy","pyproj")),"Optional native science libraries unavailable")
class GWRValidation(unittest.TestCase):
    def samples(self):
        return [{"id":str(b)+"-"+str(i),"block":str(b),"xy":[b*1000+i*10,i*10],"features":[float(i)],"target":3+2*i} for b in range(4) for i in range(6)]
    def test_nested_linear_known_answer(self):
        from gwr_validation import gwr_nested_cv
        r=gwr_nested_cv(self.samples(),"EPSG:32636",[2000,5000],500,True)
        self.assertEqual(len(r["predictions"]),24);self.assertEqual(len(r["folds"]),4);self.assertLess(r["gwr_metrics"]["rmse"],1e-9);self.assertLess(r["ols_baseline_metrics"]["rmse"],1e-9)
    def test_leakage(self):
        from gwr_validation import gwr_nested_cv
        with self.assertRaises(ValueError):gwr_nested_cv(self.samples(),"EPSG:32636",[2000],2000,True)
        s=self.samples();s[1]["xy"]=s[0]["xy"]
        with self.assertRaises(ValueError):gwr_nested_cv(s,"EPSG:32636",[2000],500,True)
if __name__=="__main__":unittest.main()

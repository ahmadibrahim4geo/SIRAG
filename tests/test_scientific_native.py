import importlib.util,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from scientific_native import netcdf_inventory,align_raster,welch,digest
class ScientificNative(unittest.TestCase):
    @unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('xarray','scipy','numpy')),'Optional dependencies unavailable')
    def test_netcdf(self):
        import xarray as xr
        import numpy as np
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'مناخ.nc';ds=xr.Dataset({'rain':(('time','lat'),np.array([[1,2],[3,-9999]],dtype='int16'),{'units':'mm','cell_methods':'time: sum','_FillValue':-9999})},coords={'time':('time',[0,1],{'units':'days since 2000-01-01','calendar':'360_day'}),'lat':[29.,30.]},attrs={'Conventions':'CF-1.8'});ds.to_netcdf(p,engine='scipy');h=digest(p);r=netcdf_inventory(p);v={x['name']:x for x in r['variables']};self.assertEqual(r['dimensions'],{'time':2,'lat':2});self.assertEqual(v['time']['attributes']['calendar'],'360_day');self.assertEqual(v['rain']['attributes']['_FillValue'],-9999);self.assertEqual(v['rain']['attributes']['cell_methods'],'time: sum');self.assertEqual(digest(p),h)
    @unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('rasterio','numpy')),'Optional dependencies unavailable')
    def test_alignment(self):
        import numpy as np
        import rasterio
        from rasterio.transform import from_origin
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);s=d/'source.tif';r=d/'reference.tif';base=dict(driver='GTiff',count=1,dtype='float64',crs='EPSG:32636',nodata=-9999)
            with rasterio.open(s,'w',**base,width=2,height=2,transform=from_origin(0,4,2,2)) as f:f.write(np.array([[1,2],[3,4]],dtype=float),1)
            with rasterio.open(r,'w',**base,width=4,height=4,transform=from_origin(0,4,1,1)) as f:f.write(np.ones((4,4)),1)
            h=digest(s);a=align_raster(s,r,d/'category.tif','categorical');b=align_raster(s,r,d/'continuous.tif','continuous');self.assertEqual(a['resampling'],'nearest');self.assertEqual(b['resampling'],'bilinear');self.assertEqual(digest(s),h)
            with rasterio.open(d/'category.tif') as f:self.assertTrue(np.array_equal(f.read(1),np.repeat(np.repeat([[1,2],[3,4]],2,axis=0),2,axis=1)))
            with rasterio.open(d/'continuous.tif') as f:self.assertTrue(np.any(f.read(1)%1!=0))
            with self.assertRaises(ValueError):align_raster(s,r,d/'category.tif','continuous')
    @unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('scipy','numpy')),'Optional dependencies unavailable')
    def test_welch(self):
        from scipy.stats import ttest_ind
        a=[1,2,3,4,5];b=[3,5,7,9,11];assumptions=dict(independent_groups=True,independent_observations=True,distribution_appropriate=True,no_unmodeled_spatial_temporal_dependence=True,sampling_design_reviewed=True)
        r=welch(a,b,assumptions);expected=ttest_ind(a,b,equal_var=False);self.assertAlmostEqual(r['t'],expected.statistic);self.assertAlmostEqual(r['p_value'],expected.pvalue);self.assertAlmostEqual(r['degrees_of_freedom'],expected.df);self.assertEqual(r['mean_difference'],-4);self.assertLess(r['confidence_interval'][0],-4);self.assertGreater(r['confidence_interval'][1],-4);self.assertFalse(welch(a,b,{})['test_executed'])
if __name__=='__main__':unittest.main()

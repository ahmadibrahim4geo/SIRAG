import importlib.util,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inventory_extended import inspect
class ExtendedInventory(unittest.TestCase):
    def test_format_recognition_and_limits(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'missing.shp').touch();(p/'terrain.vrt').touch();(p/'cad.dwg').touch();(p/'store.gdb').mkdir();(p/'cube.zarr').mkdir();(p/'participants').mkdir();(p/'participants'/'private.csv').write_text('x\n1\n');(p/'nested').mkdir();(p/'nested'/'points.csv').write_text('x\n1\n');r=inspect(p,max_depth=0);names={x['path']:x for x in r['records']};self.assertEqual(set(names),{'missing.shp','terrain.vrt','cad.dwg','store.gdb','cube.zarr'});self.assertIn('Missing .shx',names['missing.shp']['issues']);self.assertTrue(r['depth_limited']);self.assertEqual(r['skipped_sensitive_or_symlink'],1);self.assertTrue(inspect(p,max_files=1)['file_limit_reached'])
    @unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('openpyxl','geopandas','pyogrio','shapely','xarray','scipy','numpy','rasterio')),'Optional dependencies unavailable')
    def test_real_mixed_inventory(self):
        import geopandas as gpd
        from shapely.geometry import Point
        import openpyxl,xarray as xr,numpy as np,rasterio
        from rasterio.transform import from_origin
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'بيانات.csv').write_text('اسم,قيمة\nA,1\nB\n',encoding='utf-8');w=openpyxl.Workbook();w.active.title='مناخ';w.active.append(['محطة','مطر']);w.create_sheet('سكان');w.save(p/'table.xlsx');w.close();g=gpd.GeoDataFrame({'name':['a']},geometry=[Point(1,2)],crs='EPSG:4326');g.to_file(p/'data.gpkg',layer='one',driver='GPKG');g.to_file(p/'data.gpkg',layer='two',driver='GPKG');xr.Dataset({'rain':('time',[1,2],{'units':'mm'})}).to_netcdf(p/'data.nc',engine='scipy');
            with rasterio.open(p/'dem.tif','w',driver='GTiff',width=2,height=2,count=1,dtype='float32',crs='EPSG:32636',transform=from_origin(0,2,1,1),nodata=-9999) as f:f.write(np.ones((2,2),dtype='float32'),1)
            rows={x['path']:x for x in inspect(p,deep=True)['records']};self.assertTrue(all(x['status']=='METADATA_READ' for x in rows.values()));self.assertEqual(rows['بيانات.csv']['malformed_records'],1);self.assertEqual(len(rows['table.xlsx']['sheets']),2);self.assertEqual(len(rows['data.gpkg']['layers']),2);self.assertEqual(rows['data.nc']['netcdf']['dimensions']['time'],2);self.assertEqual(rows['dem.tif']['crs'],'EPSG:32636')
if __name__=='__main__':unittest.main()

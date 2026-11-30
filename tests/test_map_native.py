import sys,tempfile,unittest,importlib.util,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('geopandas','PIL','shapely','pyogrio','fontTools')),'Optional map dependencies unavailable')
class NativeMapTest(unittest.TestCase):
    def test_arabic_choropleth_png(self):
        import geopandas as gpd
        from shapely.geometry import box
        from PIL import Image,features
        from map_native import render
        font=os.environ.get('SIRAG_TEST_ARABIC_FONT','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
        if not features.check('raqm') or not Path(font).is_file(): self.skipTest('Arabic font or RAQM unavailable')
        spec=dict(title='خريطة اختبار الكثافة السكانية',source='بيانات اصطناعية للاختبار فقط',units='نسمة لكل كيلومتر مربع',normalization='السكان / المساحة',field='density',value_kind='density',language='ar',breaks=[0,20,50],colors=['#C6DBEF','#2171B5'])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'areas.gpkg'; q=Path(d)/'map.png'; g=gpd.GeoDataFrame({'density':[10.,30.,None]},geometry=[box(0,0,1000,1000),box(1000,0,2000,1000),box(2000,0,3000,1000)],crs='EPSG:32636');g.to_file(p,layer='areas',driver='GPKG')
            result=render(p,q,spec,font,'areas');self.assertEqual(result['class_counts'],[1,1]);self.assertEqual(result['nodata'],1)
            with Image.open(q) as image:
                self.assertEqual(image.size,(1600,1200));self.assertAlmostEqual(image.info['dpi'][0],300,places=0)
                self.assertTrue({(198,219,239),(33,113,181),(189,189,189)}<=set(image.get_flattened_data()))
            if os.environ.get('SIRAG_TEST_MAP_PREVIEW'):
                import shutil;shutil.copyfile(q,os.environ['SIRAG_TEST_MAP_PREVIEW'])
            with self.assertRaises(ValueError):render(p,Path(d)/'bad.png',{**spec,'value_kind':'count'},font,'areas')
if __name__=='__main__': unittest.main()

import sys,unittest,importlib.util,tempfile,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('geopandas','pyogrio','shapely','pyproj','PIL','fontTools')),'Optional real geography dependencies unavailable')
class RealGeography(unittest.TestCase):
    def data(self):
        import geopandas as gpd
        return tuple(gpd.read_file(ROOT/'tests'/'fixtures'/('natural-earth-'+n+'.geojson')) for n in ('countries','capitals'))
    def test_real_geometry_and_population(self):
        from pyproj import Geod
        g,p=self.data();self.assertEqual(len(g),3);self.assertEqual(len(p),3);self.assertEqual(g.crs.to_epsg(),4326);self.assertFalse(g.geometry.is_valid.all(),'Upstream invalid geometry must be detected');self.assertEqual(set(g['POP_YEAR']),{2019})
        self.assertEqual(dict(zip(g.ADM0_A3,g.POP_EST)),{'EGY':100388073,'LBY':6777452,'SDN':42813238})
        import geopandas as gpd
        from geometry_repair import repair_polygons
        from research_io import digest
        source=ROOT/'tests'/'fixtures'/'natural-earth-countries.geojson';before=digest(source)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'repaired.gpkg';report=repair_polygons(source,None,out,'ADM0_A3','EPSG:6933',.01,True)
            self.assertGreater(report['repaired_count'],0);self.assertEqual(report['repaired_count'],int((~g.geometry.is_valid).sum()))
            self.assertEqual(digest(source),before)
            print('NATURAL_EARTH_REPAIR_EVIDENCE '+json.dumps(report,ensure_ascii=False))
            q=gpd.read_file(out);self.assertTrue(q.geometry.is_valid.all())
            area=q.to_crs(6933).geometry.area.to_numpy();geo=Geod(ellps='WGS84')
            for geom,computed in zip(q.geometry,area):
                geodesic=abs(geo.geometry_area_perimeter(geom)[0]);self.assertLess(abs(computed-geodesic)/geodesic,.03)
            from spatial_consistency import check_points
            point_source=ROOT/'tests'/'fixtures'/'natural-earth-capitals.geojson'
            check=check_points(point_source,None,out,'result','name','adm0_a3','ADM0_A3','EPSG:6933')
            actual={x['point_id']:x for x in check['results']}
            self.assertEqual(actual['Cairo']['status'],'MATCH');self.assertEqual(actual['Khartoum']['status'],'MATCH')
            self.assertEqual(actual['Tripoli']['status'],'OUTSIDE_EXPECTED_REGION');self.assertGreater(actual['Tripoli']['diagnostic_grid_distance_m'],0)
            self.assertEqual(check['issues'],1)
            print('NATURAL_EARTH_CONSISTENCY_EVIDENCE '+json.dumps(check,ensure_ascii=False))
    def test_real_capital_distances(self):
        from geographic_native import geodesic
        _,p=self.data();points={r['name']:[r.geometry.x,r.geometry.y] for _,r in p.iterrows()}
        d=geodesic(points['Cairo'],points['Khartoum'],'EPSG:4326','lon_lat')['distance_m'];e=geodesic(points['Cairo'],points['Tripoli'],'EPSG:4326','lon_lat')['distance_m']
        self.assertTrue(1500000<d<1700000);self.assertTrue(1700000<e<1900000);self.assertAlmostEqual(d,geodesic(points['Khartoum'],points['Cairo'],'EPSG:4326','lon_lat')['distance_m'],places=6)
    def test_real_gpkg_and_cartography(self):
        import geopandas as gpd
        from PIL import Image
        from native_gis import vector_operation
        from map_native import render
        from geometry_repair import repair_polygons
        from research_io import digest
        g,_=self.data()
        candidates=[os.environ.get('SIRAG_TEST_ARABIC_FONT'),'/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',r'C:\Windows\Fonts\DejaVuSans.ttf',r'C:\Windows\Fonts\arial.ttf']
        font=next((Path(c) for c in candidates if c and Path(c).is_file()),None)
        if font is None:self.skipTest('Local test font unavailable')
        source=ROOT/'tests'/'fixtures'/'natural-earth-countries.geojson';before=digest(source)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);input=root/'countries.gpkg';projected=root/'projected.gpkg';out=root/'density.gpkg';png=root/'density.png'
            g.to_file(input,layer='countries',driver='GPKG')
            with self.assertRaisesRegex(ValueError,'Invalid'):vector_operation('reproject',input,projected,layer='countries',crs='EPSG:6933')
            fixed=root/'repaired.gpkg';repair_polygons(input,'countries',fixed,'ADM0_A3','EPSG:6933',.01,True)
            vector_operation('reproject',fixed,projected,layer='result',crs='EPSG:6933')
            q=gpd.read_file(projected);q['density']=q['POP_EST']/(q.geometry.area/1e6)
            self.assertTrue(90<q.loc[q.ADM0_A3=='EGY','density'].iloc[0]<115)
            self.assertTrue(3<q.loc[q.ADM0_A3=='LBY','density'].iloc[0]<5)
            q.to_file(out,layer='density',driver='GPKG')
            spec={'title':'Natural Earth - 2019 population density estimate','source':'Natural Earth 1:110m; 2019 estimates; not legal boundaries','units':'persons per km2','normalization':'2019 POP_EST / generalized equal-area km2','field':'density','value_kind':'density','language':'en','breaks':[0,10,50,150],'colors':['#deebf7','#9ecae1','#2171b5']}
            result=render(out,png,spec,font,'density');self.assertEqual(result['class_counts'],[1,1,1])
            with Image.open(png) as im:self.assertEqual(im.size,(1600,1200));self.assertEqual(im.format,'PNG')
        self.assertEqual(digest(source),before)
if __name__=='__main__':unittest.main()

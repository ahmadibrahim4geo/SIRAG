import unittest,sys,importlib.util,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('geopandas','shapely','pyproj','pyogrio')),'Optional spatial consistency dependencies unavailable')
class Consistency(unittest.TestCase):
    def test_expected_region_and_overlap(self):
        import geopandas as gpd
        from shapely.geometry import Point,box
        from spatial_consistency import check_points
        from research_io import digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'p.gpkg';g=root/'g.gpkg'
            gpd.GeoDataFrame({'rid':['A','B']},geometry=[box(0,0,10,10),box(10,0,20,10)],crs='EPSG:6933').to_file(g,layer='r',driver='GPKG')
            gpd.GeoDataFrame({'id':['ok','outside','boundary','unknown'],'expected':['A','A','A','X']},geometry=[Point(2,2),Point(15,5),Point(10,5),Point(5,5)],crs='EPSG:6933').to_file(p,layer='p',driver='GPKG')
            before=[digest(x) for x in (p,g)]
            r=check_points(p,'p',g,'r','id','expected','rid','EPSG:6933');self.assertEqual([x['status'] for x in r['results']],['MATCH','OUTSIDE_EXPECTED_REGION','AMBIGUOUS_OVERLAP_OR_BOUNDARY','EXPECTED_REGION_NOT_FOUND']);self.assertEqual(r['results'][1]['matching_regions'],['B']);self.assertAlmostEqual(r['results'][1]['diagnostic_grid_distance_m'],5);self.assertEqual(before,[digest(x) for x in (p,g)])
if __name__=='__main__':unittest.main()

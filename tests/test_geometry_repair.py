import unittest,sys,importlib.util,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('geopandas','shapely','pyproj','pyogrio')),'Optional vector repair dependencies unavailable')
class GeometryRepair(unittest.TestCase):
    def test_repair_spike_and_guard(self):
        import geopandas as gpd
        from shapely.geometry import Polygon
        from geometry_repair import repair_polygons
        from research_io import digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'source.gpkg';out=root/'new.gpkg'
            geom=Polygon([(0,0),(10,0),(10,10),(5,10),(5,15),(5,10),(0,10),(0,0)])
            self.assertFalse(geom.is_valid)
            gpd.GeoDataFrame({'id':['x']},geometry=[geom],crs='EPSG:6933').to_file(p,layer='a',driver='GPKG')
            before=digest(p)
            with self.assertRaises(ValueError):repair_polygons(p,'a',out,'id','EPSG:6933',.001,False)
            self.assertFalse(out.exists())
            r=repair_polygons(p,'a',out,'id','EPSG:6933',.001,True);self.assertEqual(r['repaired_count'],1);self.assertEqual(r['changes'][0]['discarded_nonpolygon_parts'],1);self.assertAlmostEqual(gpd.read_file(out).geometry.area.iloc[0],100);self.assertEqual(digest(p),before)
            with self.assertRaises(ValueError):repair_polygons(p,'a',out,'id','EPSG:6933',.001,True)
    def test_repair_area_change_block(self):
        import geopandas as gpd
        from shapely.geometry import Polygon
        from geometry_repair import repair_polygons
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'source.gpkg';out=root/'new.gpkg'
            geom=Polygon([(0,0),(10,10),(0,10),(10,0),(0,0)])
            gpd.GeoDataFrame({'id':['x']},geometry=[geom],crs='EPSG:6933').to_file(p,layer='a',driver='GPKG')
            with self.assertRaises(ValueError):repair_polygons(p,'a',out,'id','EPSG:6933',.01,True)
            self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()

import importlib.util,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from vector_native import operate,digest
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('geopandas','pyogrio','numpy','shapely')),'Optional GIS dependencies unavailable')
class VectorNative(unittest.TestCase):
    def test_overlay_and_dissolve(self):
        import geopandas as gpd
        from shapely.geometry import box
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'أصل.gpkg';b=p/'mask.gpkg';crs='EPSG:32636';gpd.GeoDataFrame({'group':['A','A'],'value':[10,20]},geometry=[box(0,0,2,2),box(2,0,4,2)],crs=crs).to_file(a,layer='areas',driver='GPKG');gpd.GeoDataFrame({'category':['B']},geometry=[box(1,0,3,2)],crs=crs).to_file(b,layer='mask',driver='GPKG');h=digest(a)
            for op,area in [('intersect',4),('union',8),('erase',4)]:
                out=p/(op+'.gpkg');r=operate(op,a,'areas',out,b,'mask');self.assertAlmostEqual(r['report']['output_area'],area);self.assertAlmostEqual(gpd.read_file(out).geometry.area.sum(),area)
            out=p/'dissolve.gpkg';r=operate('dissolve',a,'areas',out,group='group');self.assertEqual(r['output_count'],1);self.assertNotIn('value',gpd.read_file(out).columns);self.assertEqual(digest(a),h)
            with self.assertRaises(ValueError):operate('erase',a,'areas',out,b,'mask')
    def test_join_cardinality_and_unmatched(self):
        import geopandas as gpd
        from shapely.geometry import box
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'a.gpkg';b=p/'b.gpkg';crs='EPSG:32636';gpd.GeoDataFrame({'name':['A','B']},geometry=[box(0,0,2,2),box(9,9,10,10)],crs=crs).to_file(a,layer='a',driver='GPKG');gpd.GeoDataFrame({'name':['X','Y']},geometry=[box(0,0,1,1),box(1,1,2,2)],crs=crs).to_file(b,layer='b',driver='GPKG');r=operate('spatial-join',a,'a',p/'join.gpkg',b,'b',predicate='intersects');self.assertEqual(r['output_count'],3);self.assertEqual(r['report']['matched_pairs'],2);self.assertEqual(r['report']['unmatched_left_ids'],[1])
if __name__=='__main__':unittest.main()

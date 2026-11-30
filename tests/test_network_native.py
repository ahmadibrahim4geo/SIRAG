import sys,tempfile,unittest,importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ('geopandas','networkx','shapely','pyogrio')),'Optional GIS dependencies unavailable')
class NetworkTest(unittest.TestCase):
    def test_directed_network_gpkg(self):
        import geopandas as gpd
        from shapely.geometry import Point,LineString
        from network_native import run
        from research_io import digest
        crs='EPSG:32636'; pts={'v':(500000,0),'a':(500001,0),'b':(500010,0),'bridge':(500000,100),'isolated':(500100,100)}
        nodes=gpd.GeoDataFrame({'node_id':list(pts)},geometry=[Point(p) for p in pts.values()],crs=crs)
        pairs=[('v','bridge','both'),('bridge','a','both'),('v','b','forward')]
        edges=gpd.GeoDataFrame({'from_id':[x[0] for x in pairs],'to_id':[x[1] for x in pairs],'direction':[x[2] for x in pairs]},geometry=[LineString([pts[a],pts[b]]) for a,b,_ in pairs],crs=crs)
        villages=gpd.GeoDataFrame({'id':['V','I'],'node_id':['v','isolated']},geometry=[Point(pts['v']),Point(pts['isolated'])],crs=crs)
        schools=gpd.GeoDataFrame({'id':['A','B'],'node_id':['a','b']},geometry=[Point(pts['a']),Point(pts['b'])],crs=crs)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'network.gpkg'; out=Path(d)/'out.json'
            for name,g in zip(('nodes','edges','villages','schools'),(nodes,edges,villages,schools)):g.to_file(p,layer=name,driver='GPKG')
            h=digest(p); rows=run(p,out)['results']; self.assertEqual(digest(p),h)
            self.assertEqual(rows[0]['school_id'],'B'); self.assertEqual(rows[0]['distance_m'],10); self.assertEqual(rows[1]['status'],'UNREACHABLE'); self.assertIsNone(rows[1]['distance_m'])
            self.assertLess(Point(pts['v']).distance(Point(pts['a'])),Point(pts['v']).distance(Point(pts['b'])))
if __name__=='__main__': unittest.main()

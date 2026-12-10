import sys,unittest,importlib.util,tempfile,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ("geopandas","shapely","PIL","fontTools","pyogrio")),"Optional cartography libraries unavailable")
class MapSeries(unittest.TestCase):
    def test_common_support_and_breaks(self):
        import geopandas as gpd
        from shapely.geometry import box
        from map_series import render_series
        from PIL import Image
        candidates = [
            os.environ.get("SIRAG_TEST_ARABIC_FONT"),
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            r"C:\Windows\Fonts\DejaVuSans.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]
        font = next((Path(c) for c in candidates if c and Path(c).is_file()), None)
        if font is None:self.skipTest("Local fixture font unavailable")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"sample.gpkg";o=root/"series"
            gpd.GeoDataFrame({"id":["a","b"],"y1":[2,7],"y2":[6,8]},geometry=[box(0,0,100,100),box(100,0,200,100)],crs="EPSG:6933").to_file(p,layer="zones",driver="GPKG")
            c={"common_support_reviewed":True,"comparable_definition_reviewed":True,"id_field":"id","periods":[{"id":"t1","field":"y1","label":"2020","source":"Synthetic 2020"},{"id":"t2","field":"y2","label":"2021","source":"Synthetic 2021"}],"map":{"title":"Density","units":"persons/km2","normalization":"area","value_kind":"density","breaks":[0,5,10],"colors":["#deebf7","#2171b5"],"language":"en"}}
            r=render_series(p,o,c,font,"zones");self.assertEqual([x["class_counts"] for x in r["periods"]],[[1,1],[0,2]])
            for name in ("t1","t2"):
                with Image.open(o/(name+".png")) as im:self.assertEqual(im.size,(1600,1200))
            c["common_support_reviewed"]=False
            with self.assertRaises(ValueError):render_series(p,root/"no",c,font,"zones")
if __name__=="__main__":unittest.main()

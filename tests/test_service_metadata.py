import sys,unittest,tempfile,importlib.util,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
@unittest.skipUnless(importlib.util.find_spec("lxml"),"Optional XML library unavailable")
class ServiceMetadata(unittest.TestCase):
    def test_wms_wfs_and_unsafe_xml(self):
        from service_metadata import inspect
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"cap.xml";p.write_text('<WMS_Capabilities xmlns="http://www.opengis.net/wms"><Capability><Layer><Title>Group</Title><Layer><Name>elevation</Name><CRS>EPSG:4326</CRS></Layer></Layer></Capability></WMS_Capabilities>')
            r=inspect(p,"wms");self.assertEqual(r["records"][0]["id"],"elevation");self.assertFalse(r["data_downloaded"])
            p.write_text('<WFS_Capabilities><FeatureTypeList><FeatureType><Name>roads</Name><DefaultCRS>EPSG:4326</DefaultCRS></FeatureType></FeatureTypeList></WFS_Capabilities>');self.assertEqual(inspect(p,"wfs")["records"][0]["id"],"roads")
            p.write_text('<!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><WFS_Capabilities>&e;</WFS_Capabilities>')
            with self.assertRaises(ValueError):inspect(p,"wfs")
    def test_rest_and_records(self):
        from service_metadata import inspect
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"data.json";p.write_text(json.dumps({"layers":[{"id":0,"name":"roads","type":"Feature Layer"}]}))
            self.assertEqual(inspect(p,"arcgis-rest")["records"][0]["fields_status"],"NEEDS_LAYER_METADATA")
            p.write_text(json.dumps({"id":0,"name":"roads","fields":[{"name":"id","type":"esriFieldTypeOID"}],"extent":{"spatialReference":{"wkid":4326}}}));self.assertEqual(inspect(p,"arcgis-rest")["records"][0]["fields"][0]["name"],"id")
            p.write_text(json.dumps({"type":"FeatureCollection","features":[{"id":"a","properties":{"title":"Synthetic catalog"}}]}));self.assertEqual(inspect(p,"ogc-records")["records"][0]["id"],"a")
if __name__=="__main__":unittest.main()

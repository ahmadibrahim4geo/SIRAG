import unittest, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from local_inventory import inspect
class InventoryTests(unittest.TestCase):
    def test_read_only_and_missing_sidecars(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); p=root/"عينة بيانات.csv"; p.write_text("id,value\n1,2\n",encoding="utf-8")
            (root/"broken.shp").write_bytes(b"synthetic invalid file")
            before=p.read_bytes()
            rows=inspect(root)["records"]
            self.assertEqual(p.read_bytes(),before)
            table=next(x for x in rows if x["path"]==p.name)
            self.assertEqual(table["records"],1)
            shape=next(x for x in rows if x["path"]=="broken.shp")
            self.assertIn("Missing .shx",shape["issues"])
            self.assertIsNone(shape["crs"])
if __name__=="__main__": unittest.main()

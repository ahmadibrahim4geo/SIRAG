import copy
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from academic_index_validator import audit
from academic_field_refresh import preflight


class IndexAuditTests(unittest.TestCase):
    def ledger(self):
        targets = [{"id":"chapter-a","number":"1","physical_page":7,"printed_page":"1"},
                   {"id":"map-a","number":"1-1","physical_page":9,"printed_page":"3"},
                   {"id":"intro","number":"","physical_page":3,"printed_page":"ii"}]
        expected = [{"index":"contents","id":"intro"},{"index":"contents","id":"chapter-a"},
                    {"index":"maps","id":"map-a"},{"index":"reference-1","id":"map-a"}]
        by_id = {t["id"]:t for t in targets}
        return {"docx_sha256":"docx","pdf_sha256":"pdf","page_count":10,
                "independent_observation":True,"targets":targets,"expected":expected,
                "observed":[{**by_id[e["id"]],"index":e["index"]} for e in expected]}

    def run_audit(self, data):
        return audit(data,"docx","pdf",10)

    def codes(self, data):
        return {x["code"] for x in self.run_audit(data)["issues"]}

    def test_correct_and_arabic_digits(self):
        d = self.ledger()
        d["observed"][1]["printed_page"] = "١"
        self.assertEqual(self.run_audit(d)["status"],"PASS_SUPPLIED_EVIDENCE_ONLY")

    def test_physical_is_not_printed(self):
        d = self.ledger()
        d["observed"][1]["printed_page"] = "7"
        self.assertIn("PRINTED_PAGE_MISMATCH",self.codes(d))

    def test_moved_deleted_duplicate_stale(self):
        d = self.ledger()
        d["targets"][1]["physical_page"] = 10
        d["observed"].pop(0)
        d["observed"].append(copy.deepcopy(d["observed"][1]))
        d["pdf_sha256"] = "old"
        self.assertTrue({"PHYSICAL_PAGE_MISMATCH","MISSING_ENTRY","DUPLICATE_ENTRY","STALE_HASH"} <= self.codes(d))

    def test_wrong_order_and_dangling(self):
        d = self.ledger()
        d["observed"][0],d["observed"][1] = d["observed"][1],d["observed"][0]
        d["observed"][2]["id"] = "deleted-map"
        self.assertTrue({"INDEX_ORDER_OR_COVERAGE","DANGLING_TARGET","UNEXPECTED_ENTRY"} <= self.codes(d))

    def test_unverified_and_invalid_page(self):
        d = self.ledger()
        d["independent_observation"] = False
        self.assertIn("OBSERVATION_UNVERIFIED",self.codes(d))
        d["observed"][0]["physical_page"] = 11
        with self.assertRaises(ValueError):
            self.run_audit(d)

    def test_refuses_protected_fields(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"fixture.docx"
            for code in ("PAGE","SEQ Table","ADDIN ZOTERO_ITEM","CITATION x","INCLUDETEXT x"):
                with zipfile.ZipFile(path,"w") as z:
                    z.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:fldSimple w:instr="'+code+'"/></w:p></w:body></w:document>')
                if code in ("PAGE","SEQ Table"):
                    preflight(path)
                else:
                    with self.assertRaises(ValueError):
                        preflight(path)

    def test_zotero_preservation_inventory_is_opt_in(self):
        from xml.sax.saxutils import escape

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fixture.docx"
            def make(instruction):
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("word/document.xml", (
                        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                        '<w:body><w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                        f'<w:r><w:instrText>{escape(instruction)}</w:instrText></w:r>'
                        '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>(Sample, 2020)</w:t></w:r>'
                        '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:body></w:document>'
                    ))
            instruction = 'ADDIN ZOTERO_ITEM CSL_CITATION {"citationID":"fixture"}'
            make(instruction)
            with self.assertRaisesRegex(ValueError, "protected field"):
                preflight(path)
            self.assertEqual(preflight(path, preserve_zotero=True), [("word/document.xml", instruction, "(Sample, 2020)")])
            make("ADDIN unrelated")
            with self.assertRaisesRegex(ValueError, "protected field"):
                preflight(path, preserve_zotero=True)


if __name__ == "__main__":
    unittest.main()

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from research_source_folder import inventory


class SourceFolderTest(unittest.TestCase):
    def test_local_identity_coverage_and_excerpts(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(inventory(root)["status"], "NO_SUPPORTED_SOURCES")
            text = "عنوان المصدر\nهذا نص تجريبي.\n".encode("utf-8")
            source = root / "مرجع.txt"
            source.write_bytes(text)
            (root / "القسم").mkdir()
            (root / "القسم" / "data.csv").write_text("value\n42\n", encoding="utf-8")
            (root / "refs.ris").write_text("TY  - JOUR\nTI  - Fixture\nER  - \n", encoding="utf-8")
            (root / "private.exe").write_text("unreadable as a reference", encoding="utf-8")

            metadata = inventory(root)
            self.assertEqual(metadata["counts"], {"supported": 3, "other": 1})
            self.assertEqual(next(row for row in metadata["files"] if row["format"] == ".ris")["evidence_access"], "METADATA_ONLY")
            self.assertTrue(all("blocks" not in record for record in metadata["files"]))
            extracted = inventory(root, include_text=True)
            record = next(record for record in extracted["files"] if record["path"] == source.name)
            self.assertEqual(record["source_id"], "local:" + hashlib.sha256(text).hexdigest())
            self.assertEqual(record["blocks"][1]["locator"], "line 2")
            self.assertEqual(record["blocks"][1]["text"], "هذا نص تجريبي.")
            self.assertEqual(source.read_bytes(), text)
            self.assertEqual(inventory(root, max_files=1)["omitted_supported_files"], 2)
            self.assertEqual(inventory(root, include_text=True, max_chars=4)["status"], "PARTIAL")

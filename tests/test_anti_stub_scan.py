import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from anti_stub_scan import scan_repo


class AntiStubScanTests(unittest.TestCase):
    def test_detects_python_pass_ellipsis_todo_and_empty_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "scripts").mkdir()
            (root / "skills" / "demo").mkdir(parents=True)
            (root / "scripts" / "bad.py").write_text(
                "def unimpl():\n    pass\n\ndef ell():\n    ...\n",
                encoding="utf-8",
            )
            (root / "scripts" / "marker.mjs").write_text(
                "export function f() { throw new Error('Not implemented'); }\n",
                encoding="utf-8",
            )
            (root / "skills" / "demo" / "SKILL.md").write_text("   \n", encoding="utf-8")
            report = scan_repo(root)
            self.assertEqual(report["status"], "FAIL")
            kinds = {item["kind"] for item in report["findings"]}
            self.assertEqual(
                kinds,
                {"PYTHON_PASS_STUB", "PYTHON_ELLIPSIS_STUB", "JS_STUB_MARKER", "EMPTY_FILE"},
            )

    def test_repo_has_zero_stubs(self):
        repo_root = Path(__file__).resolve().parents[1]
        report = scan_repo(repo_root)
        self.assertEqual(report["status"], "PASS", msg=str(report["findings"]))
        self.assertGreater(report["files_scanned"], 100)


if __name__ == "__main__":
    unittest.main()

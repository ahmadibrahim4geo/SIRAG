import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import install_local_skill as ils


class InstallLocalSkillTests(unittest.TestCase):
    def test_install_check_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / ".agents" / "skills" / "sirag"
            with mock.patch.object(ils, "target_dir", return_value=dest):
                before = ils.install("workspace", check_only=True)
                self.assertEqual(before["status"], "OUT_OF_SYNC_OR_MISSING")
                res = ils.install("workspace")
                self.assertEqual(res["status"], "INSTALLED_OR_UPDATED")
                self.assertTrue((dest / "SKILL.md").is_file())
                self.assertNotIn(b"\r\n", (dest / "SKILL.md").read_bytes())
                after = ils.install("workspace", check_only=True)
                self.assertEqual(after["status"], "IN_SYNC")
                (dest / "SKILL.md").write_text("modified", encoding="utf-8")
                with self.assertRaises(FileExistsError):
                    ils.install("workspace")
                forced = ils.install("workspace", force=True)
                self.assertEqual(forced["status"], "INSTALLED_OR_UPDATED")
                self.assertEqual(ils.install("workspace", check_only=True)["status"], "IN_SYNC")


if __name__ == "__main__":
    unittest.main()

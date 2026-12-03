import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import install_local_skill as ils


class InstallLocalSkillTests(unittest.TestCase):
    def test_antigravity_staging_preserves_both_files_and_requires_explicit_replacement(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/'.agents'/'skills'/'sirag'
            with mock.patch.object(ils,'target_dir',return_value=dest):
                ils.install('codex')
                canonical=(dest/'SKILL.md').read_bytes()
                with self.assertRaises(FileExistsError):
                    ils.install('antigravity')
                self.assertFalse((dest/'WORKFLOW.md').exists())
                self.assertEqual((dest/'SKILL.md').read_bytes(),canonical)
                ils.install('antigravity',force=True)
                self.assertEqual((dest/'WORKFLOW.md').read_bytes(),canonical)
                self.assertIn(b'(WORKFLOW.md)',(dest/'SKILL.md').read_bytes())
                self.assertEqual(ils.install('antigravity',check_only=True)['status'],'IN_SYNC')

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

    def test_new_targets_opencode_gemini_and_copilot_resolve_paths_and_install(self):
        for name, expected_parts in [
            ("gemini-cli", (".gemini", "skills", "sirag")),
            ("github-copilot", (".github", "skills", "sirag")),
            ("opencode", (".opencode", "skills", "sirag")),
            ("opencode-global", (".config", "opencode", "skills", "sirag")),
        ]:
            resolved = ils.target_dir(name)
            self.assertEqual(resolved.parts[-len(expected_parts):], expected_parts)

        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / ".opencode" / "skills" / "sirag"
            with mock.patch.object(ils, "target_dir", return_value=dest):
                res = ils.install("opencode")
                self.assertEqual(res["status"], "INSTALLED_OR_UPDATED")
                self.assertTrue((dest / "SKILL.md").is_file())
                self.assertTrue((dest / "NOTICE.md").is_file())


if __name__ == "__main__":
    unittest.main()

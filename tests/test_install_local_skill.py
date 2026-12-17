import json, shutil, subprocess, sys, tempfile, unittest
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
                self.assertTrue((dest / "references" / "07-capability-limits-and-tools.md").is_file())

    def test_external_project_install_writes_full_parity_runtime_pointer_and_references(self):
        with tempfile.TemporaryDirectory() as proj:
            res = ils.install("antigravity", project_dir=proj, force=True)
            self.assertEqual(res["status"], "INSTALLED_OR_UPDATED")
            self.assertEqual(res["runtime_parity"], "LINKED_ENGINE_44_TOOLS")
            dest = Path(proj) / ".agents" / "skills" / "sirag"
            self.assertTrue((dest / "SKILL.md").is_file())
            self.assertTrue((dest / "WORKFLOW.md").is_file())
            self.assertEqual(len(list((dest / "references").glob("0*.md"))), 7)
            runtime_cfg = json.loads((dest / "sirag_runtime.json").read_text(encoding="utf-8"))
            self.assertEqual(runtime_cfg["runtime_mode"], "LINKED_ENGINE")
            self.assertEqual(runtime_cfg["tools_count"], 44)
            self.assertTrue(Path(runtime_cfg["cli_entry"]).is_file())
            check = ils.install("antigravity", project_dir=proj, check_only=True)
            self.assertEqual(check["status"], "IN_SYNC")

    def test_self_contained_project_skill_runs_all_44_tools_independently(self):
        with tempfile.TemporaryDirectory() as proj:
            res = ils.install("codex", project_dir=proj, self_contained=True, force=True)
            self.assertEqual(res["status"], "INSTALLED_OR_UPDATED")
            self.assertEqual(res["runtime_parity"], "SELF_CONTAINED_44_TOOLS")
            dest = Path(proj) / ".agents" / "skills" / "sirag"
            runtime_cfg = json.loads((dest / "sirag_runtime.json").read_text(encoding="utf-8"))
            self.assertEqual(runtime_cfg["runtime_mode"], "SELF_CONTAINED")
            cli_entry = dest / runtime_cfg["cli_entry"]
            self.assertTrue(cli_entry.is_file())
            if shutil.which("node"):
                proc = subprocess.run(
                    ["node", str(cli_entry), "--list", "--workspace", proj],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=True,
                    timeout=20,
                )
                out = json.loads(proc.stdout)
                self.assertEqual(out["ok"], True)
                self.assertEqual(out["tools_count"], 44)

    def test_antigravity_plugin_project_staging_resolves_mcp_path(self):
        with tempfile.TemporaryDirectory() as proj:
            res = ils.install("antigravity-plugin", project_dir=proj, force=True)
            self.assertEqual(res["status"], "INSTALLED_OR_UPDATED")
            self.assertEqual(res["runtime_parity"], "NATIVE_PLUGIN_MCP_AND_CLI")
            dest = Path(proj) / ".agents" / "plugins" / "sirag"
            self.assertTrue((dest / "plugin.json").is_file())
            self.assertTrue((dest / "skills" / "sirag" / "SKILL.md").is_file())
            self.assertTrue((dest / "framework" / "scripts" / "sirag_cli.mjs").is_file())
            mcp_txt = (dest / "mcp_config.json").read_text(encoding="utf-8")
            self.assertNotIn("${PLUGIN_ROOT}", mcp_txt)
            self.assertIn("framework/scripts/sirag_mcp.mjs", mcp_txt)


if __name__ == "__main__":
    unittest.main()

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from v10_p08_doctor_and_host_matrix import run_p08_suite


class P08InstallationAndCompatibilityTests(unittest.TestCase):
    def test_p08_doctor_arabic_installer_workbench_and_host_matrix(self):
        summary = run_p08_suite(write_reports=False)
        self.assertTrue(summary["doctor_portable_fallback"])
        self.assertTrue(summary["doctor_offline_ready"])
        self.assertTrue(summary["installer_arabic_fixture_pass"])
        self.assertEqual(summary["workbench_audit_status"], "PASS_STATIC_AUDIT")
        self.assertEqual(summary["hosts_in_matrix"], 10)
        self.assertFalse(summary["final_release_built"])

    def test_p08_generated_artifacts_exist_and_valid(self):
        for rel in (
            "execution/P08/environment_doctor_report.json",
            "execution/P08/installer_arabic_path_fixture.json",
            "execution/P08/web_workbench_ux_audit.json",
            "execution/P08/host_capability_matrix.json",
        ):
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing P08 artifact: {rel}")
            self.assertIsInstance(json.loads(p.read_text(encoding="utf-8")), dict)
        probes = ROOT / "execution/P08/manual_host_verification_probes.md"
        self.assertTrue(probes.is_file())
        self.assertIn("hydraulic head", probes.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

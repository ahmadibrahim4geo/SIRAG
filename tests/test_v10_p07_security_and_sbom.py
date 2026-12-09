import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from v10_p07_threat_sbom import run_p07_security_and_sbom_audit


class P07SecurityAndSbomTests(unittest.TestCase):
    def test_p07_security_fixtures_and_sbom(self):
        rep = run_p07_security_and_sbom_audit(write_reports=False)
        self.assertTrue(rep["all_security_fixtures_pass"])
        self.assertGreater(rep["sbom_inventory_summary"]["component_count"], 0)
        self.assertEqual(rep["sbom_inventory_summary"]["bomFormat"], "CycloneDX-Compatible")
        self.assertGreaterEqual(len(rep["threat_model_boundary"]["locally_enforced_controls"]), 5)
        self.assertGreaterEqual(len(rep["threat_model_boundary"]["host_level_guidance_not_locally_provable"]), 2)

    def test_p07_governance_docs_and_registries_exist(self):
        for rel in ("CONTRIBUTING.md", "GOVERNANCE.md", "SECURITY.md", "DATA_LICENSES.md"):
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing governance doc: {rel}")
            self.assertGreater(p.stat().st_size, 100)
        for rel in (
            "execution/P07/mcp_tool_registry_and_handshake.json",
            "execution/P07/reference_and_local_repos_registry.json",
            "execution/P07/source_route_registry_p07.json",
            "execution/P07/threat_model_and_sbom.json",
        ):
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing P07 registry: {rel}")
            self.assertIsInstance(json.loads(p.read_text(encoding="utf-8")), dict)


if __name__ == "__main__":
    unittest.main()

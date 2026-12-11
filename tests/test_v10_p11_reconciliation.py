import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P11_DIR = ROOT / "execution" / "P11"


class P11FinalReleaseReconciliationTests(unittest.TestCase):
    def test_all_p01_to_p11_checkpoints_exist_and_honest(self):
        for idx in range(1, 12):
            cp = ROOT / "execution" / f"P{idx:02d}" / "checkpoint.json"
            self.assertTrue(cp.exists(), f"Missing checkpoint: {cp}")
            data = json.loads(cp.read_text(encoding="utf-8"))
            self.assertIn(data.get("status"), {"PARTIAL", "PASS", "BLOCKED"})
            if idx == 11:
                self.assertEqual(data.get("product_version"), "4.1.0")
                self.assertFalse(data.get("release_published"))
                self.assertFalse(data.get("git_tag_created"))
                self.assertFalse(data.get("tracked_packages_modified"))
                self.assertEqual(
                    data.get("phase_acceptance"),
                    "RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED",
                )

    def test_p11_dossiers_and_consolidated_blockers_valid(self):
        for name in (
            "FINAL_CORE_ACCEPTANCE.md",
            "FINAL_EVAL.md",
            "RELEASE_ACCEPTANCE.md",
            "PHASE_REPORT.md",
            "CONSOLIDATED_BLOCKERS_MASTER.json",
            "release_candidate_package_audit.json",
            "requirement_gate_coverage.json",
            "stage_docs_sync.json",
        ):
            self.assertTrue((P11_DIR / name).exists(), f"Missing P11 artifact: {name}")

        blockers = json.loads((P11_DIR / "CONSOLIDATED_BLOCKERS_MASTER.json").read_text(encoding="utf-8"))
        self.assertEqual(blockers["product_version"], "4.1.0")
        self.assertEqual(blockers["plan_version"], "10.0")
        self.assertFalse(blockers["release_published"])
        self.assertEqual(blockers["release_classification"], "RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED")
        self.assertTrue(blockers["phases_summary"]["all_prior_phases_present"])
        self.assertEqual(blockers["counts"]["human_review_blockers"], 0)
        self.assertEqual(len(blockers["human_review_blockers"]), 0)
        self.assertGreater(len(blockers["roadmap_optional"]), 0)
        self.assertGreater(blockers["counts"]["external_host_ui_not_run"], 0)

        rc = json.loads((P11_DIR / "release_candidate_package_audit.json").read_text(encoding="utf-8"))
        self.assertTrue(rc["isolated_out_of_tree_only"])
        self.assertFalse(rc["tracked_packages_modified"])
        self.assertEqual(rc["total_archives_built"], 18)
        self.assertEqual(rc["check_skill_archives_native_exit_code"], 0)
        self.assertEqual(rc["native_mcp_plugins_verified"], 6)
        self.assertEqual(rc["mcp_tools_verified_per_plugin"], 39)


if __name__ == "__main__":
    unittest.main()

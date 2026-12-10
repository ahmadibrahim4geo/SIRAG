"""AUD-01 & AUD-02 regression tests: archive sync separation, full stale-ZIP diffing, dirty-tree blocking, and path redaction."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_skill_bundle as bsb  # type: ignore
import check_skill_archives as csa  # type: ignore
import p13_wp23_24_local_rc_packager as packager  # type: ignore


class Aud01And02IntegrityTests(unittest.TestCase):
    def _setup_mini_repo(self, root: Path) -> None:
        def write(rel: str, text: str) -> None:
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8", newline="\n")

        skills = [f"skill-{i}" for i in range(61)]
        source = (
            "---\nname: sirag\ndescription: \"SIRAG test skill\"\n---\n"
            "# Scientific Intelligence for Research and Analysis in Geography\n"
            + "\n".join(f"- **{n}** — fixture" for n in skills)
            + "\n## Capability limits\nThis standalone skill supplies test guidance.\n"
        )
        write("standalone/SKILL.md", source)
        write("SKILL.md", bsb.root_skill(source))
        write("NOTICE.md", "Original notice line.\n")
        write("plugins/antigravity/SKILL.md", "# SIRAG\n[Canonical workflow](WORKFLOW.md)\n")
        platforms = [
            {"id": "portable", "staging_path": "sirag"},
            {"id": "codex", "staging_path": ".agents/skills/sirag"},
            {"id": "antigravity", "staging_path": ".agents/skills/sirag"},
        ]
        write("plugins/platforms.json", json.dumps(platforms))
        names = [
            "SKILL.md", "standalone/SKILL.md", "NOTICE.md",
            "plugins/platforms.json", "plugins/full-bundle-files.json",
            "plugins/antigravity/SKILL.md",
        ]
        for n in skills:
            rel = f"skills/{n}/SKILL.md"
            write(rel, "fixture\n")
            names.append(rel)
        write("plugins/full-bundle-files.json", json.dumps(names))

        # Populate tracked plugins/packages from an initial build
        init_dist = root / "_init_dist"
        bsb.build(init_dist, root)
        pkg_dir = root / "plugins" / "packages"
        pkg_dir.mkdir(parents=True, exist_ok=True)
        checksums = []
        for p in sorted(platforms, key=lambda x: x["id"]):
            zname = f"sirag-{p['id']}-dev.zip"
            data = (init_dist / zname).read_bytes()
            (pkg_dir / zname).write_bytes(data)
            checksums.append(f"{hashlib.sha256(data).hexdigest()}  {zname}")
        (pkg_dir / "SHA256SUMS").write_text("\n".join(checksums) + "\n", encoding="ascii")

    def test_single_char_canonical_mutation_detected_across_all_tracked_archives_while_fresh_build_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "repo"
            repo.mkdir()
            self._setup_mini_repo(repo)

            # Initially tracked archives match canonical sources
            clean_rep = csa.inspect_tracked(repo)
            self.assertEqual(clean_rep["status"], "PASS_TRACKED_CANONICAL_BYTES")
            self.assertEqual(clean_rep["stale_archives_count"], 0)
            self.assertEqual(clean_rep["diffs"], [])

            # Mutate 1 character in NOTICE.md (reproduces AUD-01 scenario)
            (repo / "NOTICE.md").write_text("Original notice line!\n", encoding="utf-8", newline="\n")

            # Tracked check must report ALL 3 stale archives (not stop at first!)
            stale_rep = csa.inspect_tracked(repo)
            self.assertEqual(stale_rep["status"], "BLOCKED_TRACKED_SYNC")
            self.assertEqual(stale_rep["tracked_archives_checked"], 3)
            self.assertEqual(stale_rep["stale_archives_count"], 3)
            self.assertEqual(stale_rep["stale_entries_count"], 3)
            self.assertTrue(all(d["crlf_only_diff"] is False for d in stale_rep["diffs"]))
            self.assertTrue(all(d["canonical_sha256"] != d["archive_sha256"] for d in stale_rep["diffs"]))

            # Meanwhile a fresh build passes fresh_build_integrity independently
            fresh_out = base / "fresh_dist"
            bsb.build(fresh_out, repo)
            plat_res = csa.verify_platform_built(fresh_out, repo)
            self.assertEqual(len(plat_res), 3)
            self.assertTrue(all(r["status"] == "PASS_BUILT_PLATFORM_CANONICAL_BYTES" for r in plat_res))

    def test_release_gate_blocks_dirty_snapshot_and_tracked_sync_drift(self) -> None:
        git_info = {"head_commit": "21ee58d79fcba247dd9219c984879a155b75eb45", "branch": "main", "version": "git 2.56"}
        rc_receipt = {
            "fresh_build_integrity": "PASS",
            "build_manifest_sha256": "abc123",
            "toolchain": {"python": "3.14"},
            "reproducibility_audit": {"byte_for_byte_reproducible": True, "forbidden_data_or_secret_hits": []},
            "staged_mcp_smoke": {"status": "PASS", "result": {"init": {"version": "4.1.0"}}},
        }
        dirty_tree = {"source_tree_sha": "deadbeef", "worktree_clean": False, "dirty_entries_count": 3, "dirty_diff_sha256": "f00d", "snapshot_kind": "DIRTY_SNAPSHOT"}
        blocked_tracked = {"status": "BLOCKED_TRACKED_SYNC", "tracked_archives_checked": 10, "stale_archives_count": 10, "stale_entries_count": 10, "checksums_match_tracked_zips": True, "policy_ref": "P13 §0.2"}

        rep = packager.build_release_gate_report(git_info, rc_receipt, dirty_tree, blocked_tracked)
        self.assertEqual(rep["snapshot_kind"], "DIRTY_SNAPSHOT")
        self.assertFalse(rep["authorization"]["release_ready"])
        self.assertEqual(rep["publish_gate_status"], "DIRTY_SNAPSHOT_NOT_RELEASE_ELIGIBLE")
        self.assertIn("dirty_worktree_snapshot_not_release_eligible", rep["release_blockers"])
        self.assertIn("tracked_artifact_sync_blocked_p13_0_2", rep["release_blockers"])
        # All 27 WPs (including WP-20, WP-22, WP-25) and G1..G11 accounted for
        self.assertEqual(len(rep["gate_results"]["work_packages"]), 27)
        self.assertEqual(len(rep["gate_results"]["general_gates"]), 11)
        for wp_id in ("WP-20", "WP-22", "WP-25"):
            self.assertNotEqual(rep["gate_results"]["work_packages"][wp_id]["status"], "MISSING_RECEIPT")

    def test_path_redaction_strips_user_home_and_repo_root(self) -> None:
        red_repo = packager.redact_local_path(str(ROOT / "execution" / "P13"))
        self.assertEqual(red_repo, "${REPO_ROOT}/execution/P13")
        red_home = packager.redact_local_path(str(Path.home() / "AppData" / "Local" / "SIRAG" / "cache" / "quran"))
        self.assertNotIn(str(Path.home()).replace("\\", "/"), red_home or "")


if __name__ == "__main__":
    unittest.main()

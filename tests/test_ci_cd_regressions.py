"""CI/CD Failure Remediation & Regression Tests.

Locks in every root cause identified across GitHub Actions runs
#318, #310, #303, #293, #292, #264, #260, #259, #258, #257, #256, #255, #254, #236
and all earlier historical failures (#235 down to #8) so none can recur silently.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import check_derived_indexes
import check_skill_archives
import check_workflows


class CiCdRegressionTests(unittest.TestCase):
    def test_r01_tracked_packages_sha256_and_bundle_manifest_integrity(self):
        """Regression for #318, #230..#212, #164, #143, #122: tracked archives & SHA256SUMS sync."""
        report = check_skill_archives.inspect_tracked(ROOT)
        self.assertEqual(report["status"], "PASS_TRACKED_CANONICAL_BYTES")
        self.assertEqual(report["tracked_archives_checked"], 10)
        self.assertEqual(report["stale_archives_count"], 0)
        self.assertEqual(report["stale_entries_count"], 0)
        self.assertEqual(report["inventory_missing"], [])
        self.assertEqual(report["inventory_extra"], [])
        self.assertTrue(report["checksums_match_tracked_zips"])

        manifest = json.loads((ROOT / "plugins/full-bundle-files.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest), len(set(manifest)), "Duplicate entries in full-bundle-files.json")
        missing = [rel for rel in manifest if not (ROOT / rel).is_file()]
        self.assertEqual(missing, [], f"Missing files referenced in full-bundle-files.json: {missing}")

    def test_r02_p06_lazy_gis_imports_and_geopandas_1_1_buffer_compatibility(self):
        """Regression for #310: optional GIS libraries must remain lazy-imported and GeoPandas 1.1+ safe."""
        # Verify v10_p06_gis_compute_verification imports cleanly when optional GIS packages are blocked
        probe = (
            "import sys\n"
            "for m in ('geopandas','shapely','rasterio','matplotlib','networkx','numpy','scipy'):\n"
            "    sys.modules[m] = None\n"
            "import scripts.v10_p06_gis_compute_verification as mod\n"
            "assert hasattr(mod, 'run_library_first_known_answer_suite')\n"
        )
        res = subprocess.run(
            [sys.executable, "-c", probe],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(res.returncode, 0, f"Offline lazy-import regression: {res.stderr}")

        # Verify no GeoDataFrame.buffer(..., quad_segs=...) pattern exists in scripts/
        gdf_buf_pat = re.compile(r"\b(?:gdf|pt_utm|df|frame)\w*\.buffer\([^)]*quad_segs")
        offenders = []
        for py in sorted((ROOT / "scripts").rglob("*.py")):
            text = py.read_text(encoding="utf-8", errors="replace")
            for idx, line in enumerate(text.splitlines(), 1):
                if gdf_buf_pat.search(line):
                    offenders.append(f"{py.relative_to(ROOT)}:{idx}: {line.strip()}")
        self.assertEqual(offenders, [], f"GeoPandas 1.1+ incompatible buffer(quad_segs) call: {offenders}")

    def test_r03_workflow_yaml_gate_and_anti_258_scalar_guard(self):
        """Regression for #258 & #259: validate real workflow YAML and catch unquoted colon hazards & continue-on-error."""
        report = check_workflows.check_all_workflows(ROOT)
        self.assertEqual(report["status"], "PASS", f"Workflow gate failed: {report['errors']}")
        self.assertGreaterEqual(report["workflows_checked"], 1)

        # Synthetic #258 regression: unquoted ':all:' followed by whitespace in plain scalar `run:`
        bad_258 = (
            "name: Broken\n"
            "on: [push]\n"
            "permissions:\n"
            "  contents: read\n"
            "jobs:\n"
            "  offline:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - name: Install\n"
            "        run: python -m pip install --only-binary=:all: -r requirements-core-ci.txt\n"
        )
        res_258 = check_workflows.validate_workflow_text("broken-258.yml", bad_258)
        self.assertEqual(res_258["status"], "FAIL")
        self.assertTrue(any("#258" in e or "Unquoted YAML" in e or "PyYAML" in e for e in res_258["errors"]))

        # Synthetic governance regression: continue-on-error: true must be blocked
        bad_coe = (
            "name: BadCOE\n"
            "on: [push]\n"
            "permissions:\n"
            "  contents: read\n"
            "jobs:\n"
            "  offline:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - name: Hidden\n"
            "        continue-on-error: true\n"
            "        run: echo hi\n"
        )
        res_coe = check_workflows.validate_workflow_text("bad-coe.yml", bad_coe)
        self.assertEqual(res_coe["status"], "FAIL")
        self.assertTrue(any("continue-on-error" in e for e in res_coe["errors"]))

    def test_r04_dependency_profiles_separation_and_modern_pymupdf_imports(self):
        """Regression for #264, #260, #257..#254: clean core vs optional dependency separation and no legacy `import fitz`."""
        core_lines = [
            l.strip()
            for l in (ROOT / "requirements-core-ci.txt").read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.strip().startswith("#")
        ]
        full_lines = [
            l.strip()
            for l in (ROOT / "requirements-ci.txt").read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.strip().startswith("#")
        ]
        core_pkgs = {l.split("==")[0].lower() for l in core_lines if "==" in l}
        full_direct_pkgs = {l.split("==")[0].lower() for l in full_lines if "==" in l}

        self.assertIn("-r requirements-core-ci.txt", full_lines)
        for required_core in ("defusedxml", "lxml", "openpyxl", "pillow", "pymupdf", "python-docx", "pyarrow"):
            self.assertIn(required_core, core_pkgs)
        self.assertEqual(
            sorted(core_pkgs & full_direct_pkgs),
            [],
            "Core CI pins must not be duplicated in requirements-ci.txt",
        )

        # Ensure deprecated bare `import fitz` is not reintroduced outside explicit pymupdf fallback
        legacy_fitz = []
        for folder in ("scripts", "tests"):
            for py in sorted((ROOT / folder).rglob("*.py")):
                if py.name == Path(__file__).name:
                    continue
                lines = py.read_text(encoding="utf-8", errors="replace").splitlines()
                for idx, line in enumerate(lines, 1):
                    if re.match(r"^\s*import\s+fitz\b", line):
                        prev = lines[idx - 2].strip() if idx >= 2 else ""
                        if not prev.startswith("except ImportError"):
                            legacy_fitz.append(f"{py.relative_to(ROOT)}:{idx}")
        self.assertEqual(legacy_fitz, [], f"Deprecated bare `import fitz` found: {legacy_fitz}")

    def test_r05_knowledge_banks_derived_indexes_and_holdout_leakage_guards(self):
        """Regression for KB/holdout integrity: zero derived index drift, exact holdout SHA-256, zero leakage."""
        idx_res = check_derived_indexes.check_all(ROOT)
        self.assertEqual(idx_res["status"], "PASS")

        hm = json.loads((ROOT / "knowledge/arabic-academic/evaluation/holdout-manifest.json").read_text(encoding="utf-8"))
        hc_bytes = (ROOT / hm["file"]).read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(hc_bytes).hexdigest(), hm["sha256"])

        holdout_texts = {json.loads(l)["text"].strip() for l in hc_bytes.decode("utf-8").splitlines() if l.strip()}
        self.assertEqual(len(holdout_texts), hm["total_items"])
        for df in sorted((ROOT / "knowledge/arabic-academic").rglob("*.json*")):
            if "holdout" in df.name.lower():
                continue
            raw = df.read_text(encoding="utf-8", errors="replace")
            for sentence in holdout_texts:
                self.assertNotIn(sentence, raw, f"Holdout sentence leaked into {df.relative_to(ROOT)}")

        silver = [json.loads(l) for l in (ROOT / "benchmarks/v4/silver_sample.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        hold = [json.loads(l) for l in (ROOT / "benchmarks/v4/holdout_stratified.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len({r["record_id"] for r in silver} & {r["record_id"] for r in hold}), 0)

    def test_r06_mcp_39_tools_contract_and_path_traversal_denial(self):
        """Regression for #303/#292/#236 & MCP cross-platform parity: 39 tools valid & traversal refused."""
        with tempfile.TemporaryDirectory(prefix="sirag-mcp-reg-") as td:
            ws = Path(td) / "workspace"
            outside = Path(td) / "outside"
            ws.mkdir()
            outside.mkdir()
            calls = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "sirag_read_source_folder",
                        "arguments": {"folder": "../outside", "read_authorized": True},
                    },
                },
            ]
            res = subprocess.run(
                ["node", str(ROOT / "scripts/sirag_mcp.mjs")],
                input="\n".join(json.dumps(c) for c in calls) + "\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                env={**os.environ, "SIRAG_WORKSPACE_ROOT": str(ws), "SIRAG_PYTHON": sys.executable},
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            replies = {row["id"]: row["result"] for row in map(json.loads, res.stdout.splitlines()) if "id" in row}
            tools = replies[2]["tools"]
            self.assertEqual(len(tools), 39)
            for t in tools:
                self.assertTrue(t.get("description"))
                self.assertIsInstance(t.get("inputSchema"), dict)
            # Traversal must be denied (isError=True or forbidden/outside error payload)
            trav = replies[3]
            trav_text = json.dumps(trav, ensure_ascii=False).lower()
            self.assertTrue(
                trav.get("isError") is True or "outside" in trav_text or "forbidden" in trav_text or "denied" in trav_text,
                f"Expected traversal refusal, got: {trav}",
            )

    def test_r07_windows_83_short_path_accepted_while_reparse_remains_blocked(self):
        """Regression for #324 windows-offline: Windows 8.3 TEMP aliases (RUNNER~1) must not trigger false junction error."""
        import v10_local_policy as pol
        with tempfile.TemporaryDirectory(prefix="sirag_long_runneradmin_") as td:
            target = Path(td) / "memory.json"
            if os.name == "nt":
                import ctypes
                buf = ctypes.create_unicode_buffer(1024)
                if ctypes.windll.kernel32.GetShortPathNameW(td, buf, 1024) > 0:
                    target = Path(buf.value) / "memory.json"
            contract = {
                "task_id": "R07",
                "allowed_actions": ["read", "run", "write"],
                "forbidden_actions": ["network"],
                "action_approvals": ["run", "write"],
                "permissions_v10": {"read_authorized_local": True, "run": True, "write_local": True},
                "output_paths_v10": [str(target)],
            }
            resolved = pol.require_private_file(contract, target, "write")
            self.assertEqual(resolved.name, "memory.json")

            # Regression for #328 windows-offline: external_resource_registry must resolve 8.3 cache_root consistently
            import external_resource_registry as err_reg
            cache_dir = target.parent / "cache"
            cache_dir.mkdir(exist_ok=True)
            sample_src = Path(td) / "sample.txt"
            sample_src.write_text("Synthetic licensed fixture.\n", encoding="utf-8")
            entry = err_reg.register_resource(
                resource_id="r07_fixture",
                file_path=sample_src,
                purpose="Regression test",
                wp="CI",
                canonical_url="https://example.org/r07",
                license_id="CC0-1.0",
                cache_root=cache_dir,
            )
            self.assertEqual(entry["resource_id"], "r07_fixture")

        # Regression for #325 windows-offline: overclaim_lint must emit Arabic warnings safely under cp1252 stdout
        cp1252_env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
        lint_proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts/overclaim_lint.py"), "execution", "reports", "--strict-critical"],
            cwd=str(ROOT),
            capture_output=True,
            timeout=30,
            env=cp1252_env,
        )
        self.assertEqual(lint_proc.returncode, 0, lint_proc.stderr.decode("utf-8", errors="replace"))


if __name__ == "__main__":
    unittest.main()

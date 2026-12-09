"""Ensure packaging does not accept installed or vendored dependency payloads."""
import unittest
from scripts.build_skill_bundle import reject_dependency_payload

class DependencyPayloadTests(unittest.TestCase):
    def test_installed_and_vendor_paths_are_refused(self):
        for path in ("site-packages/pkg/a.py", "x/DIST-PACKAGES/a.py",
                     "node_modules/pkg/package.json", ".venv/lib/a.py",
                     "vendor/pkg/a.py", "pkg-1.dist-info/METADATA",
                     "pkg.egg-info/PKG-INFO", "pkg-1.data/data/a.json",
                     "wheels/index.json"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                reject_dependency_payload(path)

    def test_normal_project_paths_preserved(self):
        for path in ("scripts/native_gis.py", "knowledge/geolex/concepts.jsonl",
                     "docs/DEPENDENCIES.md", "tests/fixtures/data.json"):
            reject_dependency_payload(path)

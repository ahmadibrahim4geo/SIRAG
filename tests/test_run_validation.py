import json
from pathlib import Path
import sys
import tempfile
import unittest

from scripts.run_validation import run_suites, summarize


class ValidationRunnerTests(unittest.TestCase):
    def test_failing_suite_is_logged_and_does_not_skip_the_next_suite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            node_log = "not ok 1 - first check\n# tests 1\n# pass 0\n# fail 1\n"
            python_log = "fixture ... ok\nRan 1 test in 0.001s\nOK\n"
            suites = [
                ("node", (sys.executable, "-c", f"print({node_log!r}); raise SystemExit(1)")),
                ("python", (sys.executable, "-c", f"print({python_log!r})")),
            ]
            self.assertEqual(run_suites(suites, root), 1)
            result = json.loads((root / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(result["suites"][0]["failures"], ["first check"])
            self.assertEqual(result["suites"][1]["status"], "PASS")
            self.assertIn("first check", (root / "node.log").read_text(encoding="utf-8"))

    def test_skipped_fixture_is_visible_in_counts_and_by_name(self):
        counts, failures, skips = summarize("fixture ... skipped 'unavailable'\nRan 1 test in 0.01s\nOK (skipped=1)", "python")
        self.assertEqual(counts["passed"], 0)
        self.assertEqual(counts["skipped"], 1)
        self.assertEqual(failures, [])
        self.assertEqual(skips, ["fixture ... skipped 'unavailable'"])

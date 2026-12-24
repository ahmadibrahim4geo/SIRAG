# -*- coding: utf-8 -*-
"""Tests for SIRAG self-contained split-pane review & citation triage HTML builder."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from scripts.review_triage_html import (
    build_triage_html,
    main,
    make_run_dir,
    validate_external_id,
)


class TestReviewTriageHtml(unittest.TestCase):
    def test_validate_external_id_and_isolated_run_dir(self):
        self.assertEqual(validate_external_id("run_2026-12_A1"), "run_2026-12_A1")
        for bad in ("", "-flag", "--trashed", "../escape", "a/b", "bad id"):
            with self.assertRaises(ValueError):
                validate_external_id(bad)
        with tempfile.TemporaryDirectory() as td:
            d = make_run_dir(Path(td), "study_01")
            self.assertTrue(d.exists())
            self.assertEqual(d.name, "review_study_01")

    def test_escaping_dismissed_state_and_url_and_bibtex_guards(self):
        html_doc = build_triage_html(
            title='تقرير </script><script>alert(1)</script>',
            manuscript_text="<!-- page: 1 -->\nنص عربي تجريبي\n<!-- page: 2 -->\nفقرة ثانية",
            issues=[
                {
                    "id": "i1",
                    "severity": "CRITICAL",
                    "page": 2,
                    "quote": "<img src=x onerror=alert(1)>",
                    "summary": "ملاحظة حرجة",
                    "dismissed": False,
                    "citation_report": {
                        "final_verdict": "MISMATCH",
                        "field_comparisons": [{"field": "year", "expected": 2023, "found": 2019, "match": False}],
                        "grounding_urls": ["https://example.org/paper", "javascript:alert(1)"],
                        "retrieved_bibtex": "",
                    },
                },
                {
                    "id": "i2",
                    "severity": "MINOR",
                    "summary": "ملاحظة مرفوضة مسبقاً",
                    "dismissed": True,
                },
            ],
            citation_results=[
                {
                    "key": "ar1",
                    "status": "not-found",
                    "reason": "No match",
                    "note": "Missing from international index does not prove fabrication for Arabic/regional works.",
                    "retrieved_bibtex": None,
                }
            ],
            needs_web_fallback=["ar1"],
        )
        self.assertIn('dir="rtl"', html_doc)
        self.assertNotIn("<script>alert(1)</script>", html_doc)
        self.assertNotIn("javascript:alert(1)", html_doc)
        m = re.search(r'<script id="sirag-triage-data" type="application/json">(.*?)</script>', html_doc, re.S)
        self.assertIsNotNone(m)
        payload = json.loads(m.group(1))
        self.assertEqual(len(payload["pages"]), 2)
        self.assertEqual(payload["needs_web_fallback"], ["ar1"])
        self.assertEqual(payload["issues"][0]["citation_report"]["grounding_urls"], ["https://example.org/paper"])
        self.assertIsNone(payload["issues"][0]["citation_report"]["retrieved_bibtex"])
        self.assertTrue(payload["issues"][1]["dismissed"])

    def test_cli_writes_html_file(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            issues_f = p / "issues.json"
            cit_f = p / "cits.json"
            ms_f = p / "ms.md"
            out_f = p / "out" / "triage.html"
            issues_f.write_text(json.dumps([{"id": "c1", "severity": "MAJOR", "summary": "Test"}], ensure_ascii=False), encoding="utf-8")
            cit_f.write_text(json.dumps({"needs_web_fallback": ["k1"], "results": [{"key": "k1", "status": "mismatch"}]}, ensure_ascii=False), encoding="utf-8")
            ms_f.write_text("<!-- page: 1 -->\nHello", encoding="utf-8")
            rc = main(["--issues", str(issues_f), "--citations", str(cit_f), "--manuscript", str(ms_f), "--out", str(out_f)])
            self.assertEqual(rc, 0)
            self.assertTrue(out_f.exists())
            self.assertIn("<!DOCTYPE html>", out_f.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

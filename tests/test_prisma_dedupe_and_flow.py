# -*- coding: utf-8 -*-
"""Tests for S4 PRISMA 2020 Multi-Format Deduplicator and Checked Flow Generator."""
import unittest

from scripts.prisma_dedupe_and_flow import dedupe_exports, generate_prisma_flow


class TestPrismaDedupeAndFlow(unittest.TestCase):
    def test_dedupe_across_ris_bibtex_and_csv(self):
        ris = """TY  - JOUR
TI  - Cairo Urban Heat Study
AU  - Hassan, Ali
PY  - 2024
DO  - 10.1000/cairo-uhi
ER  -
"""
        bib = """@article{h2024,
  title = {Cairo Urban Heat Study},
  author = {Hassan, Ali},
  year = {2024},
  doi = {10.1000/cairo-uhi}
}
@article{nile2025,
  title = {Nile Delta NDVI Dynamics},
  author = {Ibrahim, Ahmad},
  year = {2025}
}
"""
        csv_txt = "title,author,year,doi\nNile Delta NDVI Dynamics,Ibrahim,2025,\n"
        out = dedupe_exports(
            [
                {"source": "openalex", "format": "ris", "content": ris},
                {"source": "scopus", "format": "bibtex", "content": bib},
                {"source": "local", "format": "csv", "content": csv_txt},
            ]
        )
        self.assertEqual(out["total_identified"], 4)
        self.assertEqual(out["duplicates_removed"], 2)
        self.assertEqual(out["unique_for_screening"], 2)

    def test_prisma_flow_rejects_unlogged_or_inconsistent_counts(self):
        bad_unlogged = {
            "identification": {"databases": 6, "registers": 0},
            "removed_before_screening": {"duplicates": 1},
            "screening": {"records_screened": 5, "records_excluded": 2, "reports_sought": 3, "reports_not_retrieved": 1, "reports_assessed": 2, "reports_excluded_reasons": {}},
            "included": {"reports_included": 2, "studies_included": 1},
            "search_log": [],
        }
        r_bad = generate_prisma_flow(bad_unlogged)
        self.assertEqual(r_bad["status"], "INVALID_PRISMA_FLOW")
        self.assertTrue(any("search_log" in e for e in r_bad["errors"]))

        good = {
            **bad_unlogged,
            "search_log": [
                {"source": "OpenAlex", "platform": "API", "query": '("urban heat" AND Cairo)', "date_run": "2026-12-19", "hits": 6, "limits": "2020-2026"}
            ],
        }
        r_good = generate_prisma_flow(good, fmt="mermaid")
        self.assertEqual(r_good["status"], "VALID_PRISMA_2020")
        self.assertIn("flowchart TD", r_good["diagram"])
        self.assertIn("Studies included in review (n = 1)", r_good["diagram"])
        self.assertIn("OpenAlex", r_good["search_strategy_table_md"])

        r_dot = generate_prisma_flow(good, fmt="dot")
        self.assertIn("digraph PRISMA2020", r_dot["diagram"])


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""Tests for S3 Citation Verifier (9 statuses + DataCite + Retraction), BibTeX Hygiene, and Knowledge Graph."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.citation_verifier_batch import annotate_bib_text, parse_bib, verify_batch
from scripts.bib_hygiene import convert_references, fulltext_status, lint_bib
from scripts.research_knowledge_graph import build_knowledge_graph, export_graphml, export_mermaid_citations, write_outputs


SAMPLE_BIB = """@article{clean2024,
  title = {Cairo Urban Heat Analysis},
  author = {Hassan, Ali},
  journal = {Geo Journal},
  year = {2024},
  doi = {10.1000/clean}
}

@misc{zenodo2025,
  title = {Nile Delta Dataset v1},
  author = {Ibrahim, Ahmad},
  year = {2025},
  doi = {10.5281/zenodo.999999}
}

@article{retracted2021,
  title = {Flawed Climate Study},
  author = {Smith, John},
  journal = {Climate Letters},
  year = {2021},
  doi = {10.1000/retracted}
}

@article{mismatch2023,
  title = {Wrong Title Attached To Real DOI},
  author = {Doe, Jane},
  journal = {Some Journal},
  year = {2023},
  doi = {10.1000/real}
}
"""


class TestCitationVerifierAndKG(unittest.TestCase):
    def test_verifier_blocked_without_network_approval(self):
        entries = parse_bib(SAMPLE_BIB)
        res = verify_batch(entries, network_approved=False)
        self.assertEqual(res["total"], 4)
        self.assertTrue(all(r["status"] == "error" for r in res["results"]))

    def test_verifier_handles_crossref_datacite_retraction_mismatch_and_annotation(self):
        def fake_http(url, headers=None):
            if "api.crossref.org/works/10.1000%2Fclean" in url:
                return 200, json.dumps({"message": {"title": ["Cairo Urban Heat Analysis"], "author": [{"family": "Hassan"}], "issued": {"date-parts": [[2024]]}}})
            if "api.openalex.org/works/doi:10.1000%2Fclean" in url:
                return 200, json.dumps({"is_retracted": False})
            if "api.crossref.org/works/10.5281%2Fzenodo.999999" in url:
                return 404, ""
            if "api.datacite.org/dois/10.5281%2Fzenodo.999999" in url:
                return 200, json.dumps({"data": {"attributes": {"titles": [{"title": "Nile Delta Dataset v1"}], "creators": [{"familyName": "Ibrahim"}], "publicationYear": 2025}}})
            if "api.crossref.org/works/10.1000%2Fretracted" in url:
                return 200, json.dumps({"message": {"title": ["Flawed Climate Study"], "author": [{"family": "Smith"}], "issued": {"date-parts": [[2021]]}, "updated-by": [{"type": "retraction", "DOI": "10.1000/ret-notice"}]}})
            if "api.crossref.org/works/10.1000%2Freal" in url:
                return 200, json.dumps({"message": {"title": ["Completely Different Paper"], "author": [{"family": "Other"}], "issued": {"date-parts": [[2018]]}}})
            return 404, ""

        entries = parse_bib(SAMPLE_BIB)
        res = verify_batch(entries, network_approved=True, http_get=fake_http)
        by_key = {r["key"]: r for r in res["results"]}
        self.assertEqual(by_key["clean2024"]["status"], "verified")
        self.assertEqual(by_key["zenodo2025"]["status"], "verified")
        self.assertEqual(by_key["zenodo2025"]["source"], "datacite")
        self.assertEqual(by_key["retracted2021"]["status"], "retracted")
        self.assertEqual(by_key["mismatch2023"]["status"], "mismatch")

        # Idempotent annotation
        ann1 = annotate_bib_text(SAMPLE_BIB, res["results"])
        ann2 = annotate_bib_text(ann1, res["results"])
        self.assertEqual(ann1, ann2)
        self.assertIn("% UNVERIFIED (retracted):", ann1)
        self.assertIn("% UNVERIFIED (mismatch):", ann1)
        self.assertNotIn("% UNVERIFIED (verified):", ann1)

        # New DeepMind-inspired metadata guards & fallback routing
        self.assertEqual(res["needs_web_fallback"], ["mismatch2023"])
        mm = by_key["mismatch2023"]
        self.assertIsNone(mm["retrieved_bibtex"])
        bad_fields = {c["field"] for c in mm["field_comparisons"] if not c["match"]}
        self.assertEqual(bad_fields, {"title", "author", "year"})

    def test_entailment_gate_and_arabic_not_found_note(self):
        ar_entry = [{"key": "ar1", "title": "الجزر الحرارية في القاهرة الكبرى", "author": "أحمد حسن", "year": 2022}]
        res_skip = verify_batch(
            ar_entry,
            network_approved=True,
            http_get=lambda url, h=None: (404, ""),
            claims=[{"reference_ids": ["ar1"], "directly_verifiable": False, "unambiguously_attributed": True}],
        )
        self.assertEqual(res_skip["needs_web_fallback"], ["ar1"])
        self.assertEqual(res_skip["checkable_ref_keys"], [])
        self.assertTrue(res_skip["skip_fulltext_check"])
        self.assertIsNone(res_skip["results"][0]["retrieved_bibtex"])
        self.assertIn("Arabic/regional", res_skip["results"][0].get("note", ""))

        res_check = verify_batch(
            ar_entry,
            network_approved=True,
            http_get=lambda url, h=None: (404, ""),
            claims=[{"reference_ids": ["ar1"], "directly_verifiable": True, "unambiguously_attributed": True}],
        )
        self.assertEqual(res_check["checkable_ref_keys"], ["ar1"])
        self.assertFalse(res_check["skip_fulltext_check"])

        # Title-based OpenAlex match also populates field_comparisons & retrieved_bibtex=None
        oa_entry = [{"key": "oa1", "title": "Urban Heat Island in Cairo", "author": "Hassan, Ali", "year": 2024}]
        def fake_oa(url, h=None):
            if "api.openalex.org/works?search=" in url:
                return 200, json.dumps({"results": [{"title": "Urban Heat Island in Cairo", "doi": "https://doi.org/10.1000/oa1", "publication_year": 2024, "is_retracted": False, "authorships": [{"author": {"display_name": "Ali Hassan"}}]}]})
            return 404, ""
        res_oa = verify_batch(oa_entry, network_approved=True, http_get=fake_oa)
        r0 = res_oa["results"][0]
        self.assertEqual(r0["status"], "found-add-doi")
        self.assertIsNone(r0["retrieved_bibtex"])
        self.assertTrue(all(c["match"] for c in r0["field_comparisons"]))

    def test_bib_hygiene_interop_and_fulltext_status(self):
        lint = lint_bib(SAMPLE_BIB)
        self.assertEqual(lint["entries_count"], 4)
        self.assertEqual(lint["error_count"], 0)

        csl = convert_references(SAMPLE_BIB, "bibtex", "csl-json")
        self.assertEqual(csl["count"], 4)
        ris = convert_references(SAMPLE_BIB, "bibtex", "ris")
        self.assertIn("TY  - JOUR", ris["output"])
        back = convert_references(ris["output"], "ris", "bibtex")
        self.assertEqual(back["count"], 4)

        ft = fulltext_status(parse_bib(SAMPLE_BIB), local_files=["clean2024.pdf"])
        self.assertEqual(ft["have_fulltext_count"], 1)
        self.assertEqual(ft["missing_fulltext_count"], 3)

    def test_knowledge_graph_metrics_strict_author_merge_and_exports(self):
        records = [
            {"id": "p1", "title": "Paper One", "year": 2020, "authors": [{"name": "Ali Hassan", "orcid": "0000-0001"}], "journal": "GeoJ", "topics": ["UHI"], "cites": []},
            {"id": "p2", "title": "Paper Two", "year": 2022, "authors": [{"name": "Ali Hassan", "orcid": "0000-0001"}, "Common Name"], "journal": "GeoJ", "topics": ["UHI", "ERA5"], "cites": ["p1"]},
            {"id": "p3", "title": "Paper Three", "year": 2024, "authors": ["Common Name"], "journal": "ClimateJ", "topics": ["ERA5"], "cites": ["p2"]},
        ]
        g = build_knowledge_graph(records)
        # ORCID author merged into 1 node, while bare-name "Common Name" stays separated per paper!
        author_nodes = [n for n in g["nodes"] if n["type"] == "author"]
        self.assertEqual(len([n for n in author_nodes if n.get("orcid") == "0000-0001"]), 1)
        self.assertEqual(len([n for n in author_nodes if n["label"] == "Common Name"]), 2)
        # p2 bridges p3 -> p2 -> p1
        self.assertGreater(g["analysis"]["betweenness"]["paper:p2"], 0.0)
        self.assertEqual(g["analysis"]["in_degree"]["paper:p1"], 1)
        self.assertIn("<graphml", export_graphml(g))
        self.assertIn("flowchart LR", export_mermaid_citations(g))
        with tempfile.TemporaryDirectory() as td:
            files = write_outputs(g, Path(td))
            self.assertTrue(Path(files["graph_json"]).exists())
            self.assertTrue(Path(files["graphml"]).exists())
            self.assertTrue(Path(files["nodes_csv"]).exists())
            self.assertTrue(Path(files["vault_dir"]).exists())


if __name__ == "__main__":
    unittest.main()

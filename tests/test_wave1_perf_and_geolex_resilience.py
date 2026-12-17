"""Wave 1 verification: lazy MCP Python bridge, GeoLex meta-index resilience (missing/stale/corrupt), and scoped native_workflow checksums."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.index_builder import build_sqlite_index
from scripts.geolex.lookup import lookup_geolex


def _sample_concept(cid: str, en: str, ar: str, acr: list[str] | None = None) -> dict:
    return {
        "concept_id": cid,
        "schema_version": "1.0",
        "primary_domain": "hydrogeology",
        "geology_track": "G-09",
        "domain_pack": None,
        "terms": {
            "en": {"preferred": en, "acronyms": acr or []},
            "ar": {"preferred": ar, "term_status": "source_imported"},
        },
        "definitions": {"en": {"text": f"Definition of {en}"}},
        "sources": [],
        "review": {"scientific": "pending", "linguistic": "pending"},
        "license_status": "redistributable",
        "release_status": "draft",
    }


class TestWave1PerfAndResilience(unittest.TestCase):
    def test_lazy_bridge_does_not_import_defusedxml_for_geolex(self):
        probe = (
            "import sys, json; "
            "from scripts.tr_dia_mcp_bridge import dispatch_action; "
            "out = dispatch_action('geolex', {'query': 'aquifer', 'limit': 2}); "
            "assert 'defusedxml' not in sys.modules, 'defusedxml eagerly imported!'; "
            "assert out['count'] >= 1; "
            "print('OK')"
        )
        res = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "-c", probe],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("OK", res.stdout)

    def test_geolex_missing_stale_and_corrupt_index_recovery(self):
        with tempfile.TemporaryDirectory(prefix="sirag-geolex-resilience-") as td:
            base = Path(td)
            concepts = base / "concepts.jsonl"
            acronyms = base / "acronyms.json"
            missing_repo_idx = base / "no_repo_index.sqlite"
            cache_dir = base / "cache"

            concepts.write_text(
                json.dumps(_sample_concept("C-1", "Aquifer", "خزان جوفي", ["AQ"]), ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            acronyms.write_text(
                json.dumps(
                    {
                        "entries": [
                            {
                                "acronym": "AQ",
                                "expanded_en": "Aquifer",
                                "expanded_ar": "خزان جوفي",
                                "concept_id": "C-1",
                                "primary_domain": "hydrogeology",
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            # 1. Missing repo index -> builds cached index automatically & resolves acronym via indexed column
            r1 = lookup_geolex(
                "aq",
                concepts_path=concepts,
                acronyms_path=acronyms,
                repo_index_path=missing_repo_idx,
                cache_dir=cache_dir,
            )
            self.assertEqual(r1["count"], 1)
            self.assertEqual(r1["results"][0]["concept_id"], "C-1")

            # 2. Stale index -> update concepts.jsonl with new concept & verify automatic rebuild
            time.sleep(0.02)
            concepts.write_text(
                "\n".join(
                    [
                        json.dumps(_sample_concept("C-1", "Aquifer", "خزان جوفي", ["AQ"]), ensure_ascii=False),
                        json.dumps(_sample_concept("C-2", "Piezometer", "بيزومتر", ["PZ"]), ensure_ascii=False),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            r2 = lookup_geolex(
                "piezometer",
                concepts_path=concepts,
                acronyms_path=acronyms,
                repo_index_path=missing_repo_idx,
                cache_dir=cache_dir,
            )
            self.assertEqual(r2["count"], 1)
            self.assertEqual(r2["results"][0]["concept_id"], "C-2")

            # 3. Corrupt index -> overwrite cached SQLite with garbage & verify transparent rebuild
            cached_files = list((cache_dir / "sirag-geolex").glob("*.sqlite"))
            self.assertTrue(cached_files)
            for db in cached_files:
                db.write_bytes(b"NOT_A_VALID_SQLITE_DATABASE_HEADER_CORRUPT")
            r3 = lookup_geolex(
                "pz",
                concepts_path=concepts,
                acronyms_path=acronyms,
                repo_index_path=missing_repo_idx,
                cache_dir=cache_dir,
            )
            self.assertEqual(r3["count"], 1)
            self.assertEqual(r3["results"][0]["concept_id"], "C-2")

    def test_native_workflow_hashes_only_executed_modules(self):
        scripts_dir = str(ROOT / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import native_workflow

        checksums = native_workflow._executed_code_checksums([{"operation": "slope"}])
        self.assertIn("native_workflow.py", checksums)
        self.assertIn("terrain_native.py", checksums)
        self.assertLessEqual(len(checksums), 5)


if __name__ == "__main__":
    unittest.main()

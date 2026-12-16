"""Unit tests for protocol-shared MOS foreign library and ETD adapters."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.foreign_libraries_mos import (
    PROTOCOL_PROVIDERS,
    build_provider_registry_artifact,
    parse_atom_entries,
    parse_oai_identify_or_records,
    query_mos_provider,
    simulate_checkpoint_recovery,
    validate_public_https,
)


class ForeignLibrariesMosTest(unittest.TestCase):
    def test_validate_public_https_rejects_private_or_http(self):
        for bad in (
            "http://example.org/api",
            "https://127.0.0.1/api",
            "https://localhost/api",
            "https://user:pass@example.org/api",
        ):
            with self.assertRaises(ValueError):
                validate_public_https(bad)

    def test_query_requires_explicit_network_and_privacy_gate(self):
        res = query_mos_provider("hal", "hydrologie", contract={"network_policy": "DENY"})
        self.assertEqual(res["status"], "BLOCKED")
        res2 = query_mos_provider(
            "hal", "hydrologie", contract={"network_policy": "ALLOW", "query_contains_private_data": True}
        )
        self.assertEqual(res2["status"], "BLOCKED")

    def test_parse_atom_entries_and_oai_identify_block_entities(self):
        atom = b"""<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>https://arxiv.org/abs/2501.00002</id>
            <title>Test GeoAI Paper</title>
            <published>2025-01-02T00:00:00Z</published>
            <summary>Abstract text</summary>
            <author><name>Jane Doe</name></author>
          </entry>
        </feed>"""
        rows = parse_atom_entries(atom)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "2501.00002")

        oai = b"""<?xml version="1.0" encoding="UTF-8"?>
        <OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">
          <Identify>
            <repositoryName>Copernicus Publications</repositoryName>
            <protocolVersion>2.0</protocolVersion>
            <earliestDatestamp>2001-01-01</earliestDatestamp>
            <granularity>YYYY-MM-DD</granularity>
          </Identify>
        </OAI-PMH>"""
        ident = parse_oai_identify_or_records(oai, verb="Identify")
        self.assertTrue(ident["ok"])
        self.assertEqual(ident["repository_name"], "Copernicus Publications")

        with self.assertRaises(Exception):
            parse_atom_entries(b'<!DOCTYPE foo [<!ENTITY x SYSTEM "file:///etc/passwd">]><feed/>')

    def test_mocked_rate_limit_and_recovery_simulation(self):
        contract = {"network_policy": "ALLOW", "query_contains_private_data": False}
        res = query_mos_provider(
            "zenodo",
            "climate",
            contract=contract,
            fetcher=lambda url, **kw: {"ok": False, "status": "RATE_LIMITED", "http_status": 429, "url": url, "elapsed_ms": 12.0},
        )
        self.assertEqual(res["status"], "RATE_LIMITED")
        self.assertEqual(res["http_status"], 429)

        sim = simulate_checkpoint_recovery(["arxiv", "hal", "zenodo", "eric"], injected_fail_at="hal")
        self.assertEqual(sim["status"], "PASS")
        self.assertTrue(sim["no_silent_omission"])

    def test_provider_registry_covers_protocols_and_crosswalk_links(self):
        reg = build_provider_registry_artifact()
        self.assertGreaterEqual(reg["provider_count"], 25)
        self.assertGreaterEqual(reg["mapped_crosswalk_sources"], 30)
        self.assertIn("hal", PROTOCOL_PROVIDERS)


if __name__ == "__main__":
    unittest.main()

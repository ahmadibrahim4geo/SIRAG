# Phase 15 Acceptance Report — Security, Governance, MCP/A2A Protocols & Provenance (§8.5, §12)

- **Status:** `PASS` (Automated Security, MCP, A2A, W3C PROV / RO-Crate / Croissant & SBOM Suite `E1-E3`; Formal Legal Counsel Sign-Off & External Expert Acceptance `E5` = `BLOCKED_HUMAN`)
- **Axis Linkage:** `Q09` Security, Privacy, Governance & Licensing (`2,000 / 2,000` passed)

## 1. Delivered Artifacts
1. [sirag_mcp.mjs](file:///d:/My%20Software/Skills/SIRAG/scripts/sirag_mcp.mjs): Upgraded to version `4.1.0` with MCP protocol version negotiation (`2024-11-05` & `2025-03-26`), adding `sirag_extract_task_contract` and `sirag_export_provenance` (`39` unique MCP tools total).
2. [agent-card.json](file:///d:/My%20Software/Skills/SIRAG/integrations/a2a/agent-card.json): A2A capability descriptor declaring read-only field defaults, `auto_install: false`, and human confirmation requirements.
3. [security_and_provenance.py](file:///d:/My%20Software/Skills/SIRAG/scripts/security_and_provenance.py): Implemented `validate_contained_path`, `inspect_archive_zip_safety` (zip-slip/symlink/bomb limits), `scan_prompt_injection_and_secrets`, `check_model_weights_safety` (blocks unsafe `.pkl`/`.pt`/`.joblib`, allows `.safetensors`/`.onnx`), `export_w3c_prov_manifest`, `export_rocrate_and_croissant_metadata`, offline `generate_sbom_inventory`, NIST AI RMF / EU AI Act technical readiness checker, and the `2,000`-case `Q09` suite.
4. [test_phase15_security_provenance.py](file:///d:/My%20Software/Skills/SIRAG/tests/test_phase15_security_provenance.py), [phase15_mcp_security.test.mjs](file:///d:/My%20Software/Skills/SIRAG/tests/unit/phase15_mcp_security.test.mjs), and updated [v4_e2e_integration.test.mjs](file:///d:/My%20Software/Skills/SIRAG/tests/integration/v4_e2e_integration.test.mjs).

## 2. Observed Test Evidence
- `python -m unittest tests/test_phase15_security_provenance.py -v`: `2 / 2 OK` (`2,000 / 2,000` `Q09` cases passed; CycloneDX-compatible local Python SBOM inventoried cleanly).
- `node --test tests/integration/sirag-mcp.test.mjs tests/integration/tr_dia_mcp.test.mjs`: `5 / 5 PASS`.
- `node scripts/run_node_tests.mjs`: `318 / 318 PASS`, `0` failures, `0` skipped.
- `python scripts/anti_stub_scan.py`: `PASS` (`360` files scanned, `0` findings).

## 3. Limitations
- NIST AI RMF 1.0 and EU AI Act (Reg 2024/1689) checklists are technical engineering audits only; formal regulatory/legal compliance remains human legal counsel responsibility. `E5` = `BLOCKED_HUMAN`.

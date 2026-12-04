# SIRAG v4.1 — Phase 34 Core Stage 1 Acceptance Report (`0.9.0-rc`)

## Core Skill Acceptance Summary

Stage 1 covers complete V4.1 knowledge banks, recipes, natural-language routing, `R/P/S/D/A/E` academic engines, Geospatial Research Intelligence (`GRI-01..18`), security audits, core documentation, and workspace skill synchronization prior to pushing `main` and executing Stage 2 platform plugin package rebuilds.

## Observed Verification Gates

| Gate / Suite | Command | Observed Result |
| --- | --- | --- |
| **Node Core & Benchmark Suite** | `node scripts/run_node_tests.mjs` | `277/277` PASS (`0` fail, `0` skipped; includes Phase 10 G1/G2, Phase 12 `120`-routing + `20` scenarios, Phase 15 `60`-ref N6, Phase 23–24 `S`/`E`, Phase 29 `41/42` = `97.62%`, Phase 30 `50p/60d` + Blind `R` vs `R+E`, and `tests/packaging/structure.test.mjs`) |
| **Python Scientific, GRI & DOCX Suite** | `python -B -m unittest discover -s tests -p "test_*.py" -v` | `Ran 158 tests in 55.354s — OK (skipped=17)` (`17` skipped cleanly for unavailable optional deps: `jsonschema`, `xgboost`, RF/spatial-CV, missing local fixture Arabic fonts / `raqm` in system PIL; live ArcMap `10.9.1`, QGIS `4.2.3`, PyMuPDF, SciPy, and `202`-page + E2E DOCX/PDF passed) |
| **Anti-Stub Verification** | `python -B scripts/anti_stub_scan.py` | `PASS` (`241` files scanned, `0` findings) |
| **Local Workspace Skill Sync** | `python -B scripts/install_local_skill.py --target workspace --check` | `IN_SYNC` at `.agents/skills/sirag` (`SKILL.md` + `NOTICE.md`) |
| **MCP Live Tool Count Check** | `tools/list` on `node scripts/sirag_mcp.mjs` | `23` MCP tools served live over stdio JSON-RPC |
| **Security & Secret Scan** | Python scan (`685` files) | `0` secrets, `0` hardcoded user paths |

## Honest Exclusions / Environment Limits (Non-Blocking for Core Release)

- `ArcGIS Pro` (`arcgispro-py3`) timed out on host initialization -> `BLOCKED` (logged honestly in [ARCGIS_DESKTOP_COMPATIBILITY.md](../docs/ARCGIS_DESKTOP_COMPATIBILITY.md)).
- Headless Word COM / LibreOffice desktop rendering (`win32com: False`, `soffice: None`) -> `NOT_RUN` (structural OOXML + PyMuPDF verified; see [LIMITATIONS.md](../docs/LIMITATIONS.md)).
- Multi-platform plugin manifests & 10 rebuilt platform archives execute next in Stage 2 (`Phase 31`).

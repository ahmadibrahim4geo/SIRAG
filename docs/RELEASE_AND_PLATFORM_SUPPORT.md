# SIRAG Release, Build & Platform Support Policy

## Mandatory Build & Documentation Sequence (§17)
Releases of SIRAG follow the ordered verification pipeline:
1. Core TR, DIA, Document, Security, and Benchmark tests pass locally (`PASS`).
2. `standalone/SKILL.md` -> synced to `SKILL.md` via `scripts/build_skill_bundle.root_skill(...)`.
3. `README.md`, `README.ar.md`, `index.html`, and `docs/KNOWLEDGE_INDEX.md` updated BEFORE packaging.
4. `scripts/build_skill_bundle.py` & `--native` bundles rebuilt cleanly (`61` specialist skills, `27` MCP tools).
5. Isolated package verification (`scripts/check_skill_archives.py dist/native --native`), `anti_stub_scan.py`, and workspace `--check`.

## Host Verification Summary
- **Workspace & MCP (`scripts/sirag_mcp.mjs`, 27 tools):** `PASS` (verified via Node stdio JSON-RPC integration suite and Python bridge).
- **Standalone Specialist Archives (10 targets):** Built via `scripts/build_skill_bundle.py` and verified byte-for-byte with SHA-256 checksums (`plugins/packages/*.zip`).
- **Native Plugins (6 MCP hosts):** Built with `--native` and verified isolated outside checkout (`check_skill_archives.py --native`); live third-party GUI chat execution remains `NOT_RUN` locally where external host accounts/runtimes are unavailable.
- **Word Rendering:** Microsoft Word 16 COM conversion (`WINWORD.EXE` -> PDF + `pymupdf` verification) `PASS`; LibreOffice `soffice` and Tesseract OCR remain `NOT_RUN` (binaries absent).

# Contributing to SIRAG

## 1. Scope & Research Data Protection
- Open a focused pull request from a development branch (or authorized working branch) and link the relevant plan or tracker entry in [docs/IMPLEMENTATION_TRACKER.md](docs/IMPLEMENTATION_TRACKER.md) or [execution/EXECUTION_TRACKER.md](execution/EXECUTION_TRACKER.md).
- **Never commit** private researcher manuscripts, raw sensitive coordinates (patients, heritage/archaeological sites, private wells), API keys, tokens, or unlicensed third-party corpora.
- Contributions are optional and credential-free; researchers are never required to share private manuscripts to report an issue or submit a fix.

## 2. Reproducible Setup & Verification
1. Install Node.js 22+ and Python 3.13+ in an isolated virtual environment.
2. Install pinned CI dependencies (`requirements-core-ci.txt` for offline core checks, or `requirements-ci.txt` for full GIS/library fixtures) — never install packages onto a researcher's machine without explicit consent.
3. Run verification from the repository root:
   - `node scripts/run_node_tests.mjs`
   - `python -m unittest discover -s tests -p "test_*.py" -v`
   - `node scripts/v10_canonical_registry.mjs --check`
4. Record exact environment versions, fixture outputs, and any checks that require a supported desktop host or qualified human review (`BLOCKED_HUMAN` / `NOT_RUN` — never report skipped checks as `PASS`).

## 3. Issue & PR Checklist (Bug / Feature / Source / Language Review)
- **Expected vs Actual:** Include minimal synthetic reproduction input (stripped of all personal/private data), expected behavior, observed output, and runtime versions.
- **Source & License Attribution:** Every new dataset, dictionary, or knowledge card requires verifiable provenance, locator, and license status compatible with [DATA_LICENSES.md](DATA_LICENSES.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- **Governance & Security:** Follow [GOVERNANCE.md](GOVERNANCE.md) and report security vulnerabilities privately per [SECURITY.md](SECURITY.md). Automated agents may draft patches and docs but never publish issues, comments, or releases as the repository owner without explicit consent.

The source code is licensed under the [MIT License](LICENSE).

# Literature Review Assistant

Version 1.0.0, verified locally on Windows. Extract the standalone ZIP and install the literature-review-assistant directory using the host's skill installation convention. In the SIRAG framework find it in integrations/literature-review-assistant. The CLI needs Node 20 or newer. Library commands need Python 3.11 or newer with SQLite FTS5. PDF reading uses optional local PyMuPDF. Approved OCR uses local Tesseract and installed language data. Linux acceptance and a live licensed-provider session are tracked separately as deferred work.

Run **node scripts/lra.mjs --help** from the skill directory. Supply a JSON path or pass a hyphen to read UTF-8 standard input. Set LRA_PYTHON to a trusted absolute interpreter path if needed.

- Run init with assets/protocol.json. Customize the exact source root in assets/inventory-request.json and run inventory. Index and query require a separate approved SQLite target.
- Run discover for an offline search plan. Search and resume require an approved exact public query, provider and network policy. Inspect provider counts, attempts and limits.
- Run import and reconcile for references, verify for observed metadata and screen for reviewed records, reports and studies. Run extract, appraisal, audit and synthesize on the resulting evidence. With local jsonschema installed, validate checks a review or permissions exchange against the bundled schema.
- Run chapter to produce audited Markdown or export to produce RIS, BibTeX and CSL JSON. Retain the hash-bound reference export sidecar for round-trip restoration if requested.
- Run sirag-inspect to observe installed tools. Run sirag-inventory and sirag-chapter with the latest session and exact authorized destination. See [the adapter contract](references/sirag-integration.md).
- Explicit query alternatives, year/language filters and title/author fields require an updated index. Tables detected in PDF stay candidates until visually checked. Use package-sources for a fresh verified archive. A private archive includes only hash-checked copies with approved private packaging rights; a shared archive includes explicitly cleared public metadata.

Use save_result only with a matching contract.output_path and write permission. The CLI creates a new file atomically and refuses to overwrite a prior result. Keep checkpoints and source manifests in a private project.

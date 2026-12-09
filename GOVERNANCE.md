# SIRAG Governance & Continuity Policy

## 1. Ownership & Decision Authority
- **Repository Owner:** Responsible for strategic scope, normative ADRs, release authorization, and appointing any co-maintainers. No co-maintainer, contributor role, or institutional partnership is claimed or appointed without explicit owner authorization.
- **Maintainers & Reviewers:** Follow least-privilege access, verify changes against reproducible tests and acceptance gates, and preserve original research data and licensing boundaries.
- **No Critical Gate Exceptions:** No policy exception may convert a failed, skipped, or human-blocked critical security, licensing, privacy, or scientific integrity gate (`A04`, `A22–A25`, `A28–A29`, `V9-B05/B08/B12`, `V10-G03/G04/G12`) into `PASS`.

## 2. Branch Protection & Merge Rules
- Protect `main` from unreviewed force pushes, history rewrites, or destructive resets.
- Every merged batch requires clean `node scripts/run_node_tests.mjs`, applicable Python unit/fixture tests, canonical documentation sync (`node scripts/v10_canonical_registry.mjs --check` = `IN_SYNC`), zero secret/privacy leaks, and verified GitHub Actions CI (`offline`, `native-fixtures`, `academic-render`).
- Historical execution reports and earlier benchmark records are never deleted to conceal lower earlier scores.

## 3. Bus-Factor Mitigation & Maintainer Runbook
- **Architecture Map:** Canonical registries live in `scripts/v10_canonical_registry.mjs`, `core/`, `knowledge/`, `skills/` (61 skills), `scripts/sirag_mcp.mjs` (39 MCP tools), and `execution/EXECUTION_TRACKER.md`.
- **Reproducible Offline Testing:** All core unit tests run credential-free using Node.js 22+ and pinned `requirements-core-ci.txt` / `requirements-ci.txt`.
- **Rollback & Recovery:** Pin prior commits before any dependency or repository update; quarantine breaking changes and never overwrite dirty user workspaces.
- **Security Reporting:** Use the channel documented in [SECURITY.md](SECURITY.md); never disclose credentials, private manuscripts, or sensitive coordinates in public issues or pull requests.

## 4. Release Checklist Boundary
- Product version updates, Git tags, final plugin archives, and marketplace publishing occur **only** during the designated release phase after explicit separate owner approval.

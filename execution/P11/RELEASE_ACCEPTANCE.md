# SIRAG V10.0 — Release Acceptance, SBOM, Rights & Rollback Dossier (`P11-R04`)

- **Date**: 2026-12-10
- **Product Version**: `4.1.0` (`V10-R40` preserved; plan V10.0 not conflated with product SemVer)
- **Release Published?**: **`NO` (`RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED`)**
- **Git Tag Created?**: **`NO`** (Requires separate explicit owner publication approval — `V9-T045`, `V10-R39`)
- **Tracked `plugins/packages/*.zip` Modified?**: **`NO`**

## 1. Supply-Chain & Rights Pre-Flight
- **CycloneDX SBOM (`execution/P07/threat_model_and_sbom.json`)**: Present (`121` components inventoried).
- **Manifest Rights & Secret Scan**: `1051` files scanned; `0` secrets; `0` restricted/NC corpora (`AW-T038`, `AW-T040`).
- **Isolated Out-of-Tree Build & Verification**: `18/18` out-of-tree archives built & verified (`check_skill_archives.py --native` exit `0`; `6/6` native MCP plugins × `39` tools × `11` calls PASS; tracked `plugins/packages/*.zip` untouched).

## 2. Non-Destructive Rollback Plan (`V9-B14`, `V9-T043`, `E23`)
1. Record incident receipt referencing exact faulty commit SHA without mutating historical evidence.
2. Revert using non-destructive `git revert <sha>` on `main` (NEVER `git reset --hard`, NEVER `git push --force`, NEVER delete or reuse an existing Git tag).
3. Re-run full Node, Python, canonical registry, and isolated archive checks + GitHub Actions CI.
4. For any already-published version, issue a new corrective SemVer patch release (`4.1.1`, etc.).

## 3. Publication Paths Available for Separate Owner Authorization
- **Path 1 — Limited Development / Pre-Release** (e.g., `v4.2.0-rc.1` or `v4.1.0-dev` with explicit limitations notice): Structurally ready once final P11 CI is green AND owner signs explicit publication approval naming exact SemVer, channel, target SHA, and tracked-package refresh scope.
- **Path 2 — Full `stable` Release**: Remains **BLOCKED** until all `21` `BLOCKED_HUMAN` items and required external-host E2E checks in `execution/P11/CONSOLIDATED_BLOCKERS_MASTER.json` are closed with verified evidence.

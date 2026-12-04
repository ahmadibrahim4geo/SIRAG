# External skill candidates
Canonical records: [registry](../registry.json), plan sections 19–20. Query via [repository discovery](../repository-discovery/resolve.mjs); use [compatibility gate](../compatibility-checks/preflight.mjs) before any reuse. No clone, install, copy or execution unless rights, commit, dependencies, security, user approval and local test are established. Reference-only is not an installed integration.

The [V4.1 Atlas staging records](easi-v41-staging.json) can be queried without a separate catalog download.

```sh
node scripts/sirag.mjs atlasCatalog integrations/external-skills/easi-v41-staging.json 01_Literature_and_Evidence
```

The staging envelope records the supplied plan's SHA-256 and line locators. Each row inherits its review defaults from the envelope. Normalized names identify overlap candidates for manual review. Confirm the actual upstream repository, skill path and pinned revision, and validate rights and dependencies separately before adoption.

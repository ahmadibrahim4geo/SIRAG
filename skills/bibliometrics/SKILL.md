---
name: bibliometrics
description: "Normalize author and institution identifiers, deduplicate, document database coverage and avoid treating citation count as quality. DO NOT use as an automated proxy for study validity or to run unconsented scraping beyond authorized metadata catalogs."
metadata:
  version: "0.2.0-dev"
---
# bibliometrics

## Activation and input
Exported records with identifiers and citation links. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Normalize ORCID/ROR where known
2. distinguish same-name authors
3. deduplicate
4. define database time window
5. compute networks only on observed links
6. document missing data.

## Output contract
Counts, network inputs and limitations. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Citation quantity does not measure research quality.

## Resources
Detailed governing requirements: [master plan §5](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Reference management implementation
Use `citationNetwork` to count observed work IDs and citation links, with explicit author identifiers. Missing database coverage must be disclosed.
See [Reference workflows](../../docs/REFERENCE_WORKFLOWS.md).

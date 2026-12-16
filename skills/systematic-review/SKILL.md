---
name: systematic-review
description: "Create screening protocol, deduplication log, exclusion reasons and flow counts; apply PRISMA only when appropriate. DO NOT use for casual narrative background summaries lacking screening queries and inclusion logs."
metadata:
  version: "0.2.0-dev"
---
# systematic-review

## Activation and input
Protocol and study records. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Deduplicate by DOI then title-author-year
2. screen titles/abstracts before full texts
3. record reasons and counts
4. assess bias
5. check comparable effect measures before meta-analysis.

## Output contract
Screening ledger and reconciliation counts; PRISMA only if applicable. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Run screening helper for explicit decisions; ambiguous versions need human confirmation.

## Resources
Detailed governing requirements: [master plan §5](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Reference management implementation
Use `reviewLedger` for explicit screening decisions, duplicate originals, exclusion reasons, full-text review confirmation and pending counts. This simplified ledger is not a complete PRISMA flow.
See [Reference workflows](../../docs/REFERENCE_WORKFLOWS.md).

See [review and service discovery extensions](../../docs/REVIEW_AND_SERVICE_DISCOVERY.md). Distinguish declared record/report counts or service metadata from actual verified research and data access.

For imported records, custody manifests, multi-study reports and appraisal, use the [Literature Review Assistant](../../integrations/literature-review-assistant/SKILL.md). Its screening wrapper reuses this mode's SIRAG reconciler and preserves unresolved decisions.

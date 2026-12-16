---
name: literature-review
description: "Log bilingual queries and inclusion criteria; compare methods, contexts, findings and limitations instead of serial summaries. مراجعة الأدبيات والدراسات السابقة وتحليلها نقديًا وببليومتريًا. DO NOT use as a substitute for strict systematic PRISMA protocols when a full review protocol was absent (use systematic-review)."
metadata:
  version: "0.2.0-dev"
---
# literature-review

## Activation and input
Topic, languages, dates, databases. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Log queries, inclusion/exclusion, source coverage
2. verify original studies
3. extract study area, methods and findings
4. synthesize differences by context and quality.

## Output contract
Search protocol and comparison matrix. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not claim exhaustive novelty on limited search.

## Resources
Detailed governing requirements: [master plan §5](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Multilingual operation
Respect independent research, source, search, review and output languages. See [multilingual policy](../../docs/MULTILINGUAL_RESEARCH.md). Do not force translation, discard non-English evidence or assume language-specific tool support. Preserve original references and verify terminology with relevant native-language sources.

## Reference management implementation
Preserve source titles and authors in their original language; use the multilingual query ledger and local reference exports.
See [Reference workflows](../../docs/REFERENCE_WORKFLOWS.md).

For executable review protocols, source custody, claim matrices and chapter delivery, use the [Literature Review Assistant](../../integrations/literature-review-assistant/SKILL.md) when installed. Keep the current SIRAG session and canonical reference and evidence IDs.

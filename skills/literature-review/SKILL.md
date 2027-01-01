---
name: literature-review
description: "Log bilingual queries and inclusion criteria; compare methods, contexts, findings and limitations instead of serial summaries. مراجعة الأدبيات والدراسات السابقة وتحليلها نقديًا وببليومتريًا. DO NOT use as a substitute for strict systematic PRISMA protocols when a full review protocol was absent (use systematic-review)."
metadata:
  version: "4.8.0"
---
# literature-review

## Activation and input
Topic, languages, dates, databases. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Plan a corpus-first, bilingual search strategy (`planDeepSearchStrategy`), logging exact queries, inclusion/exclusion criteria, and source coverage.
2. Verify original studies, edition identity, and retraction/correction notices (preserving valid Arabic/regional works without DOI).
3. Extract a comparative **Three-Way Literature Scan (`WHY / HOW / WHAT`)** covering problem/motivation, method/data/AOI/scale/CRS/period, scoped findings, limitations, and text access tier (`FULL_TEXT` / `ABSTRACT_ONLY` / `METADATA_ONLY`).
4. Synthesize cross-paper agreements, methodological/geographic divergences, and coverage-qualified gaps, emitting a `SHA-256`-bound `corpus_handoff` for downstream `Plan` and `Research`.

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

For a requested theme, use the [same appraisal-to-paragraph workflow](../../integrations/literature-review-assistant/references/sirag-integration.md) in `/SIRAG litreview` or within `/SIRAG research`. Treat its decision as a proposal bound to the requested objective and reviewed evidence.

When there is an authorized researcher folder, automatically deliver the [researcher package](../../integrations/literature-review-assistant/references/sirag-integration.md#researcher-folder) after the theme check. Extract study geography from reviewed source passages, distinguish the study area from affiliations, and populate country-level coverage or verified site geometry at the available level. Add article copies only after exact download and saving permissions are recorded.

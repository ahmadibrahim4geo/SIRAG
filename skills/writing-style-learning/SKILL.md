---
name: writing-style-learning
description: "With consent infer general style patterns, not copied passages; offer a reviewable, revocable local profile. DO NOT use to copy identifiable phrases from external scholars or persist profiles without explicit user consent."
metadata:
  version: "4.7.0"
---
# writing-style-learning

## Activation and input
Consent and author-owned samples. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Sample across sections
2. record typical paragraph length, transitions, citation handling, terminology and figure interpretation
3. distinguish institution style
4. avoid copying passages
5. test new excerpt and allow edits/revocation.

## Output contract
Local author profile only with consent. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No impersonation or hidden cross-project persistence.

## Resources
Detailed governing requirements: [master plan §6](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Additional validated component path
Use `profile` only with explicit local, revocable consent and approved sample scope. Return descriptive aggregate statistics, not copied text or identity inference; review terminology and preferences with the author.
See [Quality](../../docs/QUALITY_EXTENSIONS.md), [Governance](../../docs/GOVERNANCE_EXTENSIONS.md), [Review modes](../../docs/REVIEW_MODES.md) and [Research project](../../docs/RESEARCH_PROJECT.md) as applicable. Fixtures are bounded; do not claim host acceptance.

## Multilingual operation
Respect independent research, source, search, review and output languages. See [multilingual policy](../../docs/MULTILINGUAL_RESEARCH.md). Do not force translation, discard non-English evidence or assume language-specific tool support. Preserve original references and verify terminology with relevant native-language sources.

## Learning from academic literature
Use `academicStyleProfile` in scripts/quality_extensions.mjs for inspected permitted theses, articles, manuals and consented researcher samples/correction rules. Record source locator and abstract rhetorical features, not copied passages; check genre and language, preserve researcher voice and scientific facts. Do not equate style with factual support or claim model training. Use session style_guidance events for reviewed abstract guidance. Pair with `scripts/academic_writing_authenticity.mjs` (`AWT-21`) and `Tutor` (`8`) / `Writing Coach` (`9`) via `core/role-router/tutor-writer-engine.mjs` without verbatim copying or Quranic imitation.

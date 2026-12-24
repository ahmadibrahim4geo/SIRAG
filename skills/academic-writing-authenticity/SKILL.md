---
name: academic-writing-authenticity
description: "Review repetition, unsupported claims and attribution; no detector evasion, certainty scores or authorship claims. DO NOT use to evade AI detectors, produce AI probability percentages, or fabricate style corpora."
metadata:
  version: "4.7.0"
---
# academic-writing-authenticity

## Activation and input
Authorized writing and references. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Review unsupported generalizations, repetitive structure, copied passages and style shifts
2. assess attribution and institutional AI disclosure
3. propose edits only within scope.

## Output contract
Authenticity/integrity review with examples. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No AI percentage, guarantees or detector evasion.

## Resources
Detailed governing requirements: [master plan §6](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Additional validated component path
Use `authenticity` (`authenticityReview`) for legacy exact repeated-sentence screening, and use `scripts/academic_writing_authenticity.mjs` (`reviewAcademicWritingAuthenticity`, `verifyAuthenticityEdit`, `toUnifiedDocxFindings`, `loadAwtRules`) for contextual H01–H08 analysis across the `30` canonical rules (`knowledge/arabic-academic/rules/awt-rules.jsonl`, `awt-discipline-contexts.json`):
- Offset-preserving UTF-16 findings with `CONFIRMED | POSSIBLE | NEEDS_CONTEXT | DISMISSED`, honoring Scope Lock (`T15`), untrusted prompt-injection isolation (`T14`), short/low-confidence abstention (`T17`), and counterexamples (`T02`, `T05`, `T06`, `T12`, `T20`).
- H07 post-edit verification (`verifyAuthenticityEdit`) blocks any drop/alteration of numbers, units, minus signs, year ranges, `EPSG`, coordinates, DOIs, quotes, Quranic verses, negation, or correlation→causation drift (`detectClaimStrengthDrift`).
- H08 maps findings directly to `unified_docx_review.py` (`--findings`) without any duplicate Word engine.
- Shared engine AND Always-ON natural human academic prose discipline (`NATURAL_HUMAN_WRITING_MANDATE` / `selfAuditAgentProse`) enforced across **all 9 canonical SIRAG modes** (`Research`, `Plan`, `Mix`, `Quick`, `Guided`, `Expert`, `Delegated`, `Tutor`, `Writing Coach`) via `core/role-router/skill-control-plane.mjs`, `core/role-router/tutor-writer-engine.mjs`, and `sirag_advisory_session`.
- Always returns `ai_probability: null`, `human_score: null`, `authorship: "NOT_DETERMINED"`, `evasion_supported: false`.
See [Quality](../../docs/QUALITY_EXTENSIONS.md), [Governance](../../docs/GOVERNANCE_EXTENSIONS.md), [Review modes](../../docs/REVIEW_MODES.md) and [Research project](../../docs/RESEARCH_PROJECT.md) as applicable. Fixtures (`knowledge/arabic-academic/eval/awt-eval-dataset.jsonl`, `T01–T20`) are original synthetic regression fixtures (`E-T5` human study: `DEFERRED_ROADMAP`).

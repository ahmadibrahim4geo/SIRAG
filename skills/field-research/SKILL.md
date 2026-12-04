---
name: field-research
description: "Design sample, instruments and pilot from objectives; require consent, protect identities and record sampling bias. DO NOT use when analyzing purely secondary archival or remote sensing tables."
metadata:
  version: "0.2.0-dev"
---
# field-research

## Activation and input
Objectives, population, consent and sampling frame. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Choose design, sampling unit and selection process
2. draft neutral items and pilot plan
3. evaluate bias, missingness, privacy and location sensitivity
4. create codebook
5. no fabricated responses.

## Output contract
Survey/interview draft, sample plan, anonymized codebook. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No external upload of identifiable data without explicit permission.

## Resources
Detailed governing requirements: [master plan §13](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Additional validated component path
Use `privacy` only for authorized local non-identifying group aggregation, suppress small groups and prohibit automatic publication. This is not anonymization or ethics approval.
See [Quality](../../docs/QUALITY_EXTENSIONS.md), [Governance](../../docs/GOVERNANCE_EXTENSIONS.md), [Review modes](../../docs/REVIEW_MODES.md) and [Research project](../../docs/RESEARCH_PROJECT.md) as applicable. Fixtures are bounded; do not claim host acceptance.

## Additional bounded scientific tools
For sample planning, use `sampleSize`, `allocateStrata`, `codebook` and `cronbachAlpha` in the local CLI with explicit assumptions and researcher-approved data. No actual pilot, sample selection, participant responses or ethics approval is generated.
See [field, spatial, climate and hydrology workflows](../../docs/FIELD_SPATIAL_CLIMATE.md) and the corresponding evidence reports. Activate only when requested; real-data and native engine validation remain separate.

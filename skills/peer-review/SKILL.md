---
name: peer-review
description: "Produce simulated major/minor review and justified recommendation; critical defects block positive recommendations. DO NOT use when scoped strictly to typo-only/spelling-only checks (use arabic-proofreading or english-proofreading)."
metadata:
  version: "0.2.0-dev"
---
# peer-review

## Activation and input
Manuscript, reviewer rubric and target venue. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Summarize scope
2. inspect novelty, design, results, ethics and reproducibility
3. write critical/major/minor issues with impact
4. recommendation must reflect unresolved critical defects.

## Output contract
Simulated review and revision priorities. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Never claim real journal acceptance or independent human review.

## Resources
Detailed governing requirements: [master plan §8](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

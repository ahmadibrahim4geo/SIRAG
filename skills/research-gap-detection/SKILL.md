---
name: research-gap-detection
description: "Compare question, region, time, scale, data and methods; qualify novelty by search coverage. DO NOT use to assert absolute global novelty when search coverage was limited or excluded Arabic theses."
metadata:
  version: "0.2.0-dev"
---
# research-gap-detection

## Activation and input
Verified study matrix. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Compare locations, dates, variables, units, scales, methods, applications and uncertainty
2. test whether absence is due to query coverage
3. classify evidence gap versus implementation opportunity.

## Output contract
Gap statements with citations, limits and candidate question. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
No claim of first-ever study without documented adequate search.

## Resources
Detailed governing requirements: [master plan §5](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

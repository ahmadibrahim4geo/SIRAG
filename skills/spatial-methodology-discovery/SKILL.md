---
name: spatial-methodology-discovery
description: "Find credible scientific methods, compare assumptions and alternatives, create reproducible execution and validation plan."
metadata:
  version: "0.2.0-dev"
---
# spatial-methodology-discovery

## Activation and input
Question, region, data and tool availability. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Define phenomenon
2. search scientific papers and official docs separately
3. compare assumptions, resolution, uncertainty, costs and validation
4. choose method and reproducible steps.

## Output contract
MethodCard with alternatives. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Novel method requires scientific sources, not just software documentation.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

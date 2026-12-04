---
name: research-tool-generation
description: "Create parameterized scripts/tools only for supported engines; record versions, inputs, errors and known-answer fixtures. DO NOT use to build unverified scripts for engines unavailable on the host without declaring NOT_RUN status."
metadata:
  version: "0.2.0-dev"
---
# research-tool-generation

## Activation and input
MethodCard, engine and desired outputs. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Parameterize paths and settings
2. check inputs and CRS
3. guard source writes
4. capture versions and errors
5. run known-answer fixture and real sample where allowed.

## Output contract
Script/tool and run instructions. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Generated unexecuted code labeled NOT_RUN.

## Resources
Detailed governing requirements: [master plan §17](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

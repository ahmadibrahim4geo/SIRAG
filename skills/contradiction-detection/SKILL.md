---
name: contradiction-detection
description: "Compare fact records after matching geography, time, definition, units and denominator; flag potential conflict, not automatic replacement. DO NOT use to resolve contradictions by altering numerical data without primary source authority."
metadata:
  version: "0.2.0-dev"
---
# contradiction-detection

## Activation and input
Facts with context and locators. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Normalize definition, geographic boundaries, year, units, denominator and precision
2. compare like with like
3. distinguish contradiction, valid difference and unresolved
4. preserve both values.

## Output contract
Fact ledger and conflict report. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
12,500 vs 15,200 km² is only confirmed if definitions and time match.

## Resources
Detailed governing requirements: [master plan §8](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

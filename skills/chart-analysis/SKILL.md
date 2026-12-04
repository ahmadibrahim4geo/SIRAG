---
name: chart-analysis
description: "Check axes, origin, units and log scale; distinguish approximate visual readings from exact data. DO NOT use for geographic maps (use map-analysis) or extracting exact digital raw points by visual guesswork."
metadata:
  version: "0.2.0-dev"
---
# chart-analysis

## Activation and input
Chart and source data if available. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Check axis scale, baseline, units, labels, log axes and error bars
2. compare plotted data against table
3. distinguish estimated visual values.

## Output contract
Chart review and discrepancies. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not invent exact values from unreadable plot.

## Resources
Detailed governing requirements: [master plan §13](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

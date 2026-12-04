---
name: table-analysis
description: "Check units, denominator, totals, missingness and period; calculate summary statistics without invented causal explanations. DO NOT use to extrapolate spatial map boundaries or perform geostatistical modeling."
metadata:
  version: "0.2.0-dev"
---
# table-analysis

## Activation and input
Table, units and denominator. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Check completeness, counts, rounding, outliers and periods
2. calculate range/ratio and summaries
3. separate numeric result from interpretation
4. compare to text.

## Output contract
Summary with calculations and limitations. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Rainfall example 200,125,60,15: range 185, ratio 13.33.

## Resources
Detailed governing requirements: [master plan §13](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

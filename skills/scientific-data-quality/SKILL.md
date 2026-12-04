---
name: scientific-data-quality
description: "Classify essential/recommended/optional inputs and readiness; report impact of missing or unsuitable data. DO NOT use for bibliographic reference verification (use source-verification)."
metadata:
  version: "0.2.0-dev"
---
# scientific-data-quality

## Activation and input
Data requirements and observed metadata. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Assess completeness, accuracy, resolution, temporal alignment, topology, missingness and provenance
2. classify essential/recommended/optional and readiness
3. record effects and alternatives.

## Output contract
Data requirements matrix. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Missing roads or speeds prevents claiming network time.

## Resources
Detailed governing requirements: [master plan §10](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

---
name: geospatial-engine-selection
description: "Detect engines, versions, algorithms and licenses; choose scientific equivalent only with documented differences. DO NOT use to fabricate ArcMap/ArcGIS Pro execution when those runtimes are absent or broken."
metadata:
  version: "0.2.0-dev"
---
# geospatial-engine-selection

## Activation and input
MethodCard, installed software and resource limits. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Select the method and required formats from the scientific question and requested output.
2. Discover the local programming libraries relevant to those requirements. Verify actual algorithm, license and version.
3. Compare scientifically equivalent candidates and choose among eligible tools, favoring open libraries.
4. Probe one specified desktop backend when explicitly requested or required for a native deliverable. Log each checked capability and its evidence.

## Output contract
Engine selection ADR and status. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Module discovery alone is not proof of licensed functionality.

## Resources
Detailed governing requirements: [master plan §12](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Engine preflight
Use [capability selection](../../core/capability-discovery/select.mjs) with actual version, rights, format and algorithm probe evidence; free-first among eligible candidates, not a license determination.

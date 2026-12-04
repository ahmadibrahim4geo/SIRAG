---
name: reviewer-response
description: "Map each comment to reply, actual change, location, evidence and status; do not claim unmade edits. DO NOT use to mark reviewer comments as addressed prior to verifying an actual diff on the revised copy."
metadata:
  version: "0.2.0-dev"
---
# reviewer-response

## Activation and input
Reviewer comments and tracked actual edits. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Map each comment to response and disposition
2. include revised location and evidence
3. distinguish agreement, justified disagreement and not-yet-edited.

## Output contract
Response table and revision log. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Never claim a change absent from the revised document.

## Resources
Detailed governing requirements: [master plan §8](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

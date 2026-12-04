---
name: scientific-review
description: "Review question, methods, evidence and inference; report location, severity, impact and proposed correction without silently editing. DO NOT use as an automated spellchecker or silent rewriter (use arabic-proofreading for typos only)."
metadata:
  version: "0.2.0-dev"
---
# scientific-review

## Activation and input
Research manuscript and scope. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Evaluate objective alignment, methods, sampling, bias, data quality and reproducibility
2. compare results to evidence
3. classify severity and location
4. provide proposed remedy only.

## Output contract
ReviewIssue list and prioritized scientific report. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not overwrite manuscript or silently recalculate results.

## Resources
Detailed governing requirements: [master plan §8](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Interactive review
Record scoped issues with exact locator, original text, evidence, severity, classification and proposed remedy. Use the advisory session to record acceptance/rejection/defer/revision; do not execute review-only findings. A user-authorized scientific edit requires reviewed supporting evidence and the actual current document version.

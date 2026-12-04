---
name: cartographic-color-science
description: "Choose ordered, divergent, categorical or cyclic palette; test contrast, grayscale and color accessibility. DO NOT use for plain boundary location insets with zero thematic variable mapping."
metadata:
  version: "0.2.0-dev"
---
# cartographic-color-science

## Activation and input
Measurement scale, publication medium and palette rights. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Select sequential/diverging/categorical/cyclic palette
2. document source and class mappings
3. test grayscale and color vision accessibility
4. inspect final rendering.

## Output contract
Palette and accessibility check. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Color alone may not be sufficient; do not treat palette as universally official.

## Resources
Detailed governing requirements: [master plan §15](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Additional validated component path
Use `palette` for approximate grayscale and full-severity color vision screening. Review actual print and non-color encodings; this is not accessibility certification.
See [Quality](../../docs/QUALITY_EXTENSIONS.md), [Governance](../../docs/GOVERNANCE_EXTENSIONS.md), [Review modes](../../docs/REVIEW_MODES.md) and [Research project](../../docs/RESEARCH_PROJECT.md) as applicable. Fixtures are bounded; do not claim host acceptance.

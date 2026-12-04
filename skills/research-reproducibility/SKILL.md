---
name: research-reproducibility
description: "Record run IDs, hashes, versions, parameters, random seeds and validation; rerun where possible. DO NOT use to declare runs reproducible without clean-environment execution evidence and SHA-256 verification."
metadata:
  version: "0.2.0-dev"
---
# research-reproducibility

## Activation and input
Run artifacts, input hashes and methods. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Capture code versions, environment, parameters, seeds, checksums and validation
2. rerun in clean location
3. compare numeric tolerances
4. record nondeterminism.

## Output contract
AnalysisRun and DeliveryManifest. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Manifest cannot substitute for actual results.

## Resources
Detailed governing requirements: [master plan §17](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Additional validated component path
Use `research_project.py` for the bounded descriptive workflow and checksum manifest; `output` suggests unused versioned paths but filesystem writers must enforce exclusive creation. No scientific acceptance inferred from manifest existence.
See [Quality](../../docs/QUALITY_EXTENSIONS.md), [Governance](../../docs/GOVERNANCE_EXTENSIONS.md), [Review modes](../../docs/REVIEW_MODES.md) and [Research project](../../docs/RESEARCH_PROJECT.md) as applicable. Fixtures are bounded; do not claim host acceptance.

## Additional native workflow routing
Use [school project](../../docs/SCHOOL_ACCESSIBILITY_PROJECT.md) for repeated local network runs with checksummed editable artifacts and contract-shaped manifest.

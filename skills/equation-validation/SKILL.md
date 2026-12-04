---
name: equation-validation
description: "Document formula provenance, units, domain, zero denominators and known-answer test; reject undefined values. DO NOT use as a substitute for running statistical tests on actual sample observations."
metadata:
  version: "0.2.0-dev"
---
# equation-validation

## Activation and input
Formula, variables, units and domain. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Verify source and assumptions
2. normalize units
3. test edge cases and zero denominator
4. compare known-answer sample
5. distinguish measured and modeled values.

## Output contract
EquationCard and numeric checks. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not apply formula outside its domain; reject unit mismatch.

## Resources
Detailed governing requirements: [master plan §13](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Expanded implementation path
Use `equation` with the 25 domain-equation records; original method source and dimensional verification remain required.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md).

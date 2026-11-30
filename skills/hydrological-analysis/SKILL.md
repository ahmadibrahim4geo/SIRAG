---
name: hydrological-analysis
description: "Check sinks, flow algorithm, accumulation threshold and drainage boundaries; distinguish modeled flow from flood depth."
metadata:
  version: "0.2.0-dev"
---
# hydrological-analysis

## Activation and input
DEM, hydrology question and calibration data. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Choose fill/breach method
2. flow direction and accumulation
3. threshold with units
4. delineate watershed
5. validate stream alignment
6. distinguish discharge, inundation and susceptibility.

## Output contract
Flow layers and parameters; calibration limitations. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not infer flood depth from accumulation.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Tested local implementation path
Use `scripts/terrain_native.py flow` for strict downhill D8 contributing cells. This implementation does not fill pits or route flats; never interpret it as discharge or inundation.
See [Native extensions](../../docs/NATIVE_EXTENSIONS.md) for invocation and limitations.

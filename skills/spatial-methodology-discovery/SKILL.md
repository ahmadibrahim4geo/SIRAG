---
name: spatial-methodology-discovery
description: "Find credible scientific methods, compare assumptions and alternatives, create reproducible execution and validation plan. DO NOT use as a replacement for local data inspection (route to geospatial-data-inspection once inputs are verified)."
metadata:
  version: "4.7.0"
---
# spatial-methodology-discovery

## Activation and input
Question, region, data and tool availability. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Define phenomenon
2. search scientific papers and official docs separately
3. compare assumptions, resolution, uncertainty, costs and validation
4. choose method and reproducible steps.

## Output contract
MethodCard with alternatives. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Novel method requires scientific sources, not just software documentation.

## Resources
Detailed governing requirements: [master plan §11](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Additional validated component path
Use `method` to structure discovery when the method is absent. It plans scientific and software searches separately; no live search or verified scientific method is implied. Respect local-only and network policies.
See [Quality](../../docs/QUALITY_EXTENSIONS.md), [Governance](../../docs/GOVERNANCE_EXTENSIONS.md), [Review modes](../../docs/REVIEW_MODES.md) and [Research project](../../docs/RESEARCH_PROJECT.md) as applicable. Fixtures are bounded; do not claim host acceptance.

## Expanded executable and methodology path
Use `methodSearch` and `methodCard` for the 101-entry 20-family discovery index. This is not a whitelist; fill the full MethodCard and verify source literature for any method before execution.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md) as applicable.

## Open-ended execution
Use [method comparison](../../core/scientific-reasoning/compare.mjs), [capability gate](../../core/capability-discovery/select.mjs) and [general workflow](../../docs/GENERAL_RESEARCH_WORKFLOW.md). The 101 entries and executable adapters do not restrict the scientific question; an unlisted method triggers discovery, not substitution.

For approved public search terms only, use the optional [literature discovery adapter](../../docs/LITERATURE_DISCOVERY.md); never treat metadata as scientific acceptance. The local execution engine remains separate from network operations.

## Five-Tier Study Methods & Live Discovery Gate (`v1.5`)
Use `core/role-router/method-ledger.mjs` (`resolveCanonicalGeolexConcept`, `lookupLiveMethodStatus`, `buildMethodLedgerFromAnalysisRuns`) before proposing or drafting methods:
- Separate **`study_design`**, **`methodology`**, **`technique`**, **`data_instrument`**, and **`software_tool`** (never classify software as a method).
- Query live implementation status across `knowledge/methodologies/plan-method-index.json` (`101` base) and `reports/V2_METHOD_ACCEPTANCE_MATRIX.json` (`27` V2; `E5: DEFERRED_ROADMAP`) — never confuse `PARTIAL_COMPOSITION` or `E1–E2` with verified execution.
- Use the **`32` canonical `SGD/GeoLex` study-method/instrument concepts** (`behavioral-approach` over `al-behavioural-geography`, `inductive-deductive-reasoning` over `al-inductive-method`, `quantitative-method` over `al-quantitative-methods`). Handle **`الأصولي`** contextually (`systematic-approach` in geography vs. requesting institutional definition outside geography).

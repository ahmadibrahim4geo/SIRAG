# General research workflow / سير عمل البحث العام

The school project is one fixture, not the architecture. Section 11.1 requires open-ended discovery. Use the question/data/method comparison gate first; unknown methods need discovery and scientific review. This local numerical workflow composes **explicitly selected** pure operations; it never silently substitutes a method. A host can propose a new MethodCard, select an authorized native GIS adapter or generate an independently reviewed tool. The registry is not an exhaustive list of geography.

```sh
node scripts/run_workflow.mjs --list
node scripts/run_workflow.mjs examples/workflows/urban-change.json
node scripts/run_workflow.mjs examples/workflows/population-services.json
node scripts/run_workflow.mjs examples/workflows/environmental-suitability.json
node scripts/run_workflow.mjs examples/workflows/climate-anomaly.json
```

JSON specifies question, locked local-only contract, inputs with provenance, ordered steps with method ID/purpose and arguments. A sole `{"$ref":"step.stepID.field.0"}` references a prior output; `input.inputID` references a declared value. Results include hashes and per-step statuses; failure stops dependent work. No file mutation, network requests, arbitrary code or shell execution. Results are stdout JSON; explicitly authorize and choose a private output path when saving. Numeric workflow execution does not automatically run native GIS file adapters, review literature, or create a complete manuscript. Full scientific and output validation remains separate.

See [method comparison](../core/scientific-reasoning/compare.mjs), [capability gate](../core/capability-discovery/select.mjs), [delivery gate](../core/quality-gates/delivery.mjs). Synthetic examples only.

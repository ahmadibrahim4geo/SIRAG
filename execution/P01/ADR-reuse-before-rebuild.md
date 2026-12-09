# ADR draft — reuse before rebuild

Status: PROPOSED / not phase acceptance. Baseline 0604f8737b557d8eb36c5bc4f52926b716484e4a.

Use existing contracts, router, advisory session, retrieval, MCP and quality gates; extend compatible interfaces. Do not create a parallel runtime or force scoped installation. Mapping is candidate-only until existing calls and migration/regression tests are verified. Preserve product version and original plan. For rollback, revert isolated development commits (never force rewrite). Rights inventory does not grant redistribution.

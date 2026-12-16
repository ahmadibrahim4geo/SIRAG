# SIRAG integration

The specialist modes remain literature-review and systematic-review. The extension reuses SIRAG source reading, reference export, screening and production code. The standalone bundle includes only the dependency closure needed to run independently.

Run sirag-inspect to observe the server and gather schema fingerprints. The adapter checks the locally pinned fingerprints under schemas/sirag-mcp-lock.json. Re-audit inputs and safeguards before updating a changed schema. Source and evidence IDs in SIRAG govern production. The adapter does not create a competing advisory session. Generate session-binding from the latest returned researcher session. Stale state supplied together with a newly computed fingerprint does not establish that it is the latest revision.

The integrated document command accepts one approved literature section and calls the governing evidence gate and DOCX builder. Inline citation numbers follow first appearance and map to the canonical source IDs. The optional include_bibliography setting adds the verified ordered bibliography within that approved section, and the returned Markdown preserves the review keys. Native rendering and field refresh remain separate. Record actual roles through SIRAG using its role input fingerprint and role-execution-receipt schema.

Hosts without local execution use the methods as guidance. Only report a connected account, local file read or MCP tool call when the action was observed.

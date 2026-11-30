# Adaptive planning and recovery

Use the smallest scope that satisfies the user. Reasoning depth (0–5) describes workflow complexity; impact (0–4) describes side effects and permissions. A one-line publication action can be low-effort and high-impact. `planEffort` accepts explicit typed inputs, never infers user intent. `approvalGate` provides an additional structured preflight and never grants permission. `recoveryPlan` stops on security, permission, license, scope or unknown CRS problems; retry transient errors only within a bounded, reviewed limit and only with source integrity preserved. Existing TaskContract and host authorization remain binding. No arbitrary tool execution or automatic retry.

Evidence: four V8 fixture checks; source reference and gaps in [P0 crosswalk](../reports/gis-development-skills-p0-crosswalk.md).

The original `allowAction` guard now requires explicit `action_approvals` for high-impact operations, in addition to allowed/forbidden lists and network/data policy. Crossref was exercised with injected fixture responses and an AbortSignal shim; actual timeout and network service remain untested. For metadata lookup, approve `network` explicitly. This does not authorize downloading or uploading a manuscript.

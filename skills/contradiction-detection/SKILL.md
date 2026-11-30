---
name: contradiction-detection
description: "Compare fact records after matching geography, time, definition, units and denominator; flag potential conflict, not automatic replacement."
metadata:
  version: "0.1.0-dev"
---

# contradiction-detection

## Activation
Use only when the user's requested scope requires this capability.

## Procedure
1. Read the TaskContract; check permitted inputs, outputs, network and available tools.
2. Compare fact records after matching geography, time, definition, units and denominator; flag potential conflict, not automatic replacement.
3. Record actual evidence and limits; protect sources and avoid unapproved changes.
4. Verify requested outputs against original evidence and report PASS, PARTIAL, BLOCKED or NOT_RUN as appropriate.

## Acceptance
A claim, computation, edit or map must be supported by inspected input and actual validation. Do not claim execution without a working engine. For detailed domain-specific requirements, consult section 8.1 of the [master plan](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Root scope and integrity rules always apply.

## Status
Operational agent guidance; not an independently tested native engine or certified integration.

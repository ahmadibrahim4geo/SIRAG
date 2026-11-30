---
name: academic-translation
description: "Translate meaning, units, equations and citations faithfully; maintain bilingual term glossary; flag ambiguity."
metadata:
  version: "0.2.0-dev"
---
# academic-translation

## Activation and input
Source text, target language and glossary. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Preserve units, citations, equations, distinctions and uncertainty
2. map repeated technical terms
3. mark ambiguous terminology
4. compare source/target claim and numeric inventory.

## Output contract
Translation and glossary if requested. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not add explanations within translated text unless requested.

## Resources
Detailed governing requirements: [master plan §6](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

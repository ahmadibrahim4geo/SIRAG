---
name: english-proofreading
description: "Apply requested spelling or grammar scope, UK/US where specified, preserving technical facts and formatting. DO NOT use for Arabic manuscripts (use arabic-proofreading) or translation."
metadata:
  version: "0.2.0-dev"
---
# english-proofreading

## Activation and input
Original English text and UK/US preference. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Classify spelling, grammar and punctuation separately
2. protect names and specialist terminology
3. use explicit edits and verify numbers, citations and meaning
4. reject out-of-scope suggestions.

## Output contract
Issue list or scoped copy. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
A stylistic alternative is not necessarily an error.

## Resources
Detailed governing requirements: [master plan §7](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md), [scientific rhetoric & foreign grammar guide](../../knowledge/disciplinary-guides/arabic-rhetoric-syntax-morphology.md), and [interactive dialogue engine](../../knowledge/disciplinary-guides/interactive-research-dialogue-engine.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md), `scripts/unified_docx_review.py` for mixed/English DOCX redlining (`audit`, `mark-red`, `red-comments`), and `node scripts/sirag.mjs auditAcademicText <doc.json>` for tense/cliché/citation screening. Classify `CONFIRMED_ERROR` separately from optional `STYLE_SUGGESTION`. If the standalone package lacks full resources, execute text-only review and disclose unavailable host tools.

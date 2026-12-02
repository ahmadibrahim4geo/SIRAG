---
name: arabic-proofreading
description: "Distinguish spelling, grammar, punctuation and style; correct only authorized categories; preserve intentional Arabic diacritics and names."
metadata:
  version: "0.2.0-dev"
---
# arabic-proofreading

## Activation and input
Original text, requested category and output mode. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Identify exact offsets
2. distinguish spelling, grammar and style
3. preserve names and diacritics
4. apply explicit nonoverlapping edits only
5. compare facts, numbers and citations
6. preserve original.

## Output contract
Report or authorized copy, with before/after and rationale. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Example بإرتفاع → بارتفاع; do not fix scientific error in spelling-only mode.

## Resources
Detailed governing requirements: [master plan §7](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Arabic deep review and exact-span tool
Follow [Arabic language review](../../docs/ARABIC_LANGUAGE_REVIEW.md) and the curated orthography rule library. Run `arabic_proofread.py` in report-only mode first, screen all context, names, citations and quotations; explicitly approve individual issue IDs before making an exact-span copy. Contextual grammar, morphology, terminology and style require semantic review; do not claim model integration without actual execution. No manuscript sent externally. Do not convert acceptable variants into errors.

Optional local dictionary screening via `arabic_dictionary.py`; unknown words are not confirmed errors. Reviewer-approved contextual edits can use exact-span `approved_custom_edits`; protect meaning, facts, citations and names. No automatic model install.

## Syntax, Morphology & Scientific Rhetoric Screening
Consult [Arabic syntax, morphology and scientific rhetoric](../../knowledge/disciplinary-guides/arabic-rhetoric-syntax-morphology.md) and screen translation calques, repetitive connectors, and preposition usage via `node scripts/sirag.mjs auditAcademicText <doc.json>`. Do not alter facts or style silently when scope is `spelling-only`.

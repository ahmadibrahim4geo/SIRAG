---
name: scientific-writing
description: "Write only requested section from verified evidence, separate observation from interpretation, retain scientific terms and limitations. DO NOT use to invent missing statistics, citations, or empirical observations."
metadata:
  version: "4.7.0"
---
# scientific-writing

## Activation and input
Requested section, evidence and target audience. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Prepare pre-draft context (`AWT-PRE`) and enforce natural human academic prose (concrete evidence-first opening, varied sentence cadence, zero AI-style cosmic openings, stacked mechanical transitions, hype filler, or template closings — without ever claiming detector evasion)
2. Use accurate geographic terminology
3. draft observation and interpretation separately
4. link figures and tables
5. preserve units, uncertainty and citations
6. label missing data
7. self-audit drafted prose via `AWT-REV` (`reviewAcademicWritingAuthenticity`) and revise with author.

## Output contract
Draft and evidence mapping if requested. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not fabricate results, references, affiliations or author contributions.

## Resources
Detailed governing requirements: [master plan §6](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Multilingual operation
Respect independent research, source, search, review and output languages. See [multilingual policy](../../docs/MULTILINGUAL_RESEARCH.md). Do not force translation, discard non-English evidence or assume language-specific tool support. Preserve original references and verify terminology with relevant native-language sources.

## Full academic document route
For a full research paper, thesis, report, proposal or chapter, or authorized structural/formatting review, use [Arabic academic document workflow](../../docs/ARABIC_ACADEMIC_DOCUMENTS.md) and the six document specialists. Honor the supplied outline and institution rules. Do not deliver a few sample paragraphs when a complete document was requested; disclose missing evidence and native rendering limits. Preserve narrow proofreading/report-only scope.

## Evidence-grounded academic production
Read [academic writing and evidence](../../docs/ACADEMIC_WRITING_EVIDENCE.md), [academic formats and scientific rigor](../../knowledge/disciplinary-guides/academic-formats-and-scientific-rigor.md), [Arabic syntax, morphology and scientific rhetoric](../../knowledge/disciplinary-guides/arabic-rhetoric-syntax-morphology.md), and [interactive dialogue engine](../../knowledge/disciplinary-guides/interactive-research-dialogue-engine.md). Operate in the researcher's chosen speed mode (`Quick`, `Guided`, or `Expert`), extract terminology and rhetorical framing from inspected sources (`sourceLearningPlan`), enforce any requested page cap (`pageBudgetPlan`), audit claims via `academicEvidence`, and screen register/syntax/calques via `auditAcademicText`. Optionally export via `scripts/rigor_to_docx.py --profile <id>` (using institutional extracts via `scripts/extract_style_profile.py` where provided). Do not mark a structurally complete file as scientific or rendered acceptance; maintain multilingual support and narrow edit scopes.

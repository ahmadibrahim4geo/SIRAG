---
name: arabic-geographic-academic-writing
description: "Use precise Arabic geographic terminology and formal prose; protect numeric values, units and citations; provide English term where useful. DO NOT use for editing existing manuscripts in review mode (use arabic-proofreading or scientific-review) or running spatial GIS computations."
metadata:
  version: "4.7.0"
---
# arabic-geographic-academic-writing

## Activation and input
Arabic section and source terminology. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Set authentic natural human Arabic academic register and dialect-free narrative (`AWT-PRE` before drafting + `AWT-REV` self-audit; strictly avoid AI-cliché openings «في عالم يتسارع فيه…», stacked mechanical transitions «علاوة على ذلك/بالإضافة إلى ذلك/من الجدير بالذكر», hype filler, and robotic closings, without claiming AI-detector evasion)
2. preserve technical distinction e.g. قابلية/خطر/مخاطر
3. format numerals consistently
4. protect proper names, references and terms
5. verify changes against source.

## Output contract
Arabic draft and optional bilingual glossary. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Do not translate source meanings loosely or invent scientific terminology.

## Resources
Detailed governing requirements: [master plan §6](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Full academic document route
For a full research paper, thesis, report, proposal or chapter, or authorized structural/formatting review, use [Arabic academic document workflow](../../docs/ARABIC_ACADEMIC_DOCUMENTS.md) and the six document specialists. Honor the supplied outline and institution rules. Do not deliver a few sample paragraphs when a complete document was requested; disclose missing evidence and native rendering limits. Preserve narrow proofreading/report-only scope.

## Arabic terminology and language gates
Use [Arabic language review](../../docs/ARABIC_LANGUAGE_REVIEW.md) before final document assembly. Maintain a project glossary with term, definition, English equivalent, source, context and preferred form. Separate spelling/grammar from scientific meaning and preserve author style.

## Evidence-grounded academic production
Read [academic writing and evidence](../../docs/ACADEMIC_WRITING_EVIDENCE.md). Before full-document assembly, audit the actual outline, section text, claim-source locators, citation inventory and objective-method-result links using `academicEvidence` or equivalent reviewed ledger. Do not mark a structurally complete file as scientific acceptance; maintain multilingual support and narrow edit scopes.

## Arabic academic style acquisition
Inspect relevant accessible Arabic theses and articles; learn paragraph functions, argument transitions, precise terminology, evidence integration and interpretation of tables/maps. Use reviewed style profiles and accepted correction rules without copying passages; keep factual verification separate. Respect researcher preference and institutional conventions. Enforce formal Standard Arabic and anti-fluff discipline per [academic formats and scientific rigor](../../knowledge/disciplinary-guides/academic-formats-and-scientific-rigor.md).

## Selective Arabic Diacritization Support
When vocalizing geographic manuscripts or specialized scientific terms is requested, apply `D1` (Smart Selective) via `arabic-diacritization` (`scripts/diacritization/operations.py`) using `knowledge/arabic/diacritization/scientific_terms/terms_500.json` and `geographical_names/gazetteer.json` while keeping base letters, coordinates, DOIs, and unverified place names untouched.

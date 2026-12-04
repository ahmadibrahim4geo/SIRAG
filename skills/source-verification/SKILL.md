---
name: source-verification
description: "Match title, authors, year, venue, identifiers and publisher; verify websites, academic sources, DOI metadata, correction/retraction, access and source type. التحقق من المصادر والمراجع والمواقع والـDOI ومستوى الوصول. DO NOT use NOT_FOUND/NOT_INDEXED status from Crossref alone as proof that an Arabic/regional source is fabricated."
metadata:
  version: "0.2.0-dev"
---
# source-verification

## Activation and input
Citation or DOI and expected identity. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Search publisher and Crossref/DataCite as permitted
2. match title, year, authors, journal and identifiers
3. inspect correction/retraction
4. distinguish access levels and verify actual supporting passages.

## Output contract
SourceRecord and unresolved discrepancies. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Use scripts/sirag.mjs reference or crossref with authorized network; DOI match is not peer review.

## Resources
Detailed governing requirements: [master plan §4](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Reference management implementation
Use `referenceExport` for supplied and reviewed reference records; exclude known retractions and mismatched identities. Draft RIS/BibTeX/CSL output is not source verification or citation-style rendering.
See [Reference workflows](../../docs/REFERENCE_WORKFLOWS.md).

## Expanded implementation path
Use `datacite` to normalize explicit local DOI metadata; publisher identity, rights, publication state and claim support are separate checks.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md).

## Source audit at delivery
Record identity, publisher/source type, access, correction/retraction, date accessed, locator, exact supported claims, period/units/scope, conflicts and support status separately. Summarize actual unique sources and claim counts by verified/partial/unverified definitions with unresolved reasons; no DOI-only verification. See [expansion](../../docs/SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md).

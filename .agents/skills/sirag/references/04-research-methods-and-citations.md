# 04 — Research Design, Literature, Citations & Pre-Similarity Integrity

## Research Production Readiness
Before drafting any paper, thesis chapter, or technical report, map:
`Objective -> Data -> Method -> Analysis -> Results -> Evidence -> Paragraph`.
- **With authorized data + verified sources:** Full research paper/report.
- **With verified sources only:** Theoretical, literature, or methodology section only.
- **With neither:** Research proposal or structured skeleton only. Never invent data or results.

## Literature & Systematic Reviews
- Log exact multilingual search queries, date ranges, databases, and inclusion/exclusion criteria.
- Synthesize by comparing methods, geography, time period, scale, findings, and limitations — avoid serial author-by-author summaries.
- Apply PRISMA screening counts and deduplication logs only when conducting a genuine systematic review; never fabricate screening numbers.
- Qualify every claimed research gap by actual search coverage (absence of search hits is not proof of absolute novelty).

## Source & Citation Verification
- Verify bibliographic identity (title, authors, year, venue, identifier) and check for corrections or retractions separately from claim support.
- Detect contradictions only after aligning geography, period, definition, denominator, and units; flag both conflicting locations rather than silently replacing one value.

## Pre-Similarity Audit (Explicit Request Only)
Separate the four structural metrics cleanly:
1. `direct_quotation_ratio` (properly quoted passages)
2. `internal_self_overlap_ratio` (repetition inside the manuscript)
3. `cited_text_share` (structural citation coverage — never a plagiarism percentage)
4. `source_overlap_ratio` + `source_coverage` (`NOT_COMPUTABLE_NO_CORPUS` when no external corpus is supplied — never report `0%`, and always report `Turnitin/iThenticate = NOT_RUN` unless genuinely executed under license).
Exclude review blocks and bibliography, and tag low-quality scanned inputs as `OCR_LOW_CONFIDENCE`.

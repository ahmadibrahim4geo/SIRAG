---
name: claim-evidence-verification
description: "Record exact claim, source locator, access and support status; distinguish topical relevance from actual support. DO NOT use when no reference text or local locator exists (mark CANNOT_VERIFY instead of verifying blindly)."
metadata:
  version: "4.7.0"
---
# claim-evidence-verification

## Activation and input
Exact claims and inspected sources. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Split material claims
2. identify source locator and actual evidence
3. assess whether finding supports claim, magnitude and scope
4. record conflict and uncertainty
5. link calculated claims to run.

## Output contract
ClaimEvidenceRecord per material claim. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Abstract-only cannot support details not present in abstract.

## Resources
Detailed governing requirements: [master plan §4](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Evidence-grounded academic production
Read [academic writing and evidence](../../docs/ACADEMIC_WRITING_EVIDENCE.md). Before full-document assembly, audit the actual outline, section text, claim-source locators, citation inventory and objective-method-result links using `academicEvidence` or equivalent reviewed ledger. Do not mark a structurally complete file as scientific acceptance; maintain multilingual support and narrow edit scopes.

## Integrated report evidence gate
Map objectives, inspected source/data, method, actual output, visual and interpretation. Check each claim against exact source locator and temporal/spatial scope/units, including map captions and body discussion. Separate metadata, abstract and full-text access from actual support. Deliver actual verification counts and unresolved claims, not invented completeness. See [expansion](../../docs/SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md).

## Entailment gate, field provenance and scaling
- **Entailment-check gate:** download full texts and run claim-entailment verification **only** for references linked to at least one attributed claim marked both `directly_verifiable: true` and `unambiguously_attributed: true`. Standalone reference lists or references with zero checkable claims skip full-text retrieval/entailment and complete with metadata verification only.
- **Dual verbatim + normalized provenance:** keep prompt-normalized values separate from verbatim source quotes (`target_text`). Anchor each verified claim or extracted table cell to its exact `page_number` and `row_anchor` / `table_locator` (plus normalized `[0, 1]` bounding box when layout extraction provides it).
- **Boolean provenance asymmetry:** always ground `true` assertions with explicit source locators. Ground `false` assertions only when the source explicitly states the negation or exclusion—never cite an unrelated passage when a feature is simply omitted or unmentioned.
- **Scaling & bounded repair:** run full per-field provenance verification automatically for small sets (`<= 10` documents and `<= 100` total pages). For larger collections, emit a lightweight first pass carrying an explicit unverified-output notice and ask before running heavy per-field verification. Cap extraction/repair retries at **2 repair rounds** (3 verifier runs total); keep verified records, quarantine rejected records with exact failure reasons, and never fabricate quotes to force verification to pass.

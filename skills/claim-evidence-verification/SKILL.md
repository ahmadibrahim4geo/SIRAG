---
name: claim-evidence-verification
description: "Record exact claim, source locator, access and support status; distinguish topical relevance from actual support. DO NOT use when no reference text or local locator exists (mark CANNOT_VERIFY instead of verifying blindly)."
metadata:
  version: "0.2.0-dev"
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

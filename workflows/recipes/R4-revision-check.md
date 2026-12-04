# Recipe R4: Post-Edit Verification & Revision Diff Gate

## Purpose
Verify whether revised manuscripts actually closed prior review/committee findings via real line/paragraph diffs.

## Workflow Steps
1. Compute SHA-256 and extract paragraph diff against prior baseline snapshot.
2. Mark issue `VERIFIED_ADDRESSED` ONLY if matching locator text actually changed and passes re-check; keep untouched issues `NOT_ADDRESSED`.

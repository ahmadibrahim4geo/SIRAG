# Evidence and delivery

Use the [exchange schema](../schemas/review-v1.schema.json). Imported fields stay in their original representation. Independently record identity, publication and update state, access, eligibility and actual claim support. Approximate matches and version links require review. A DOI is insufficient to support a claim.

For extraction record file hash, locator, inspected passage, value status and units. Keep original and transformed values together. NR means the inspected source omits the field, NA means it does not apply and UNKNOWN means evidence is inadequate. Abstract evidence can support only a declared limited abstract statement. Include reviewers and limits.

Screening uses SIRAG's reconciliation engine. Keep one retained discovery record per report and map reports to actual studies. Save protocol versions, review dates and reasons. A report awaiting access belongs in a queue. Exclusion needs a scientific reason at the proper stage.

For a chapter, map actual text, claims and inline keys in the form [@source-id]. Match citations to bibliography and retain qualifying, null and contrary evidence with context. Report reviewed source access and unresolved limitations. Use a validated reference formatter where required. Native layout and human scientific appraisal are separate gates.

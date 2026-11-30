# Reference management and bibliometrics

`references.mjs` provides strict local record normalization and draft RIS, BibTeX and CSL JSON export. Original titles and multilingual names are retained. Missing DOI is allowed. Unverified identities are excluded unless the researcher explicitly requests a draft including them; mismatched and explicitly retracted/withdrawn records remain excluded. Review publication status, source access and actual source support before using records as evidence. Do not equate metadata matching with peer review.

The observed-record citation network uses explicit work identifiers, author IDs and citation links; no inferred links or name-only merge. `reviewLedger` reconciles explicit screening decisions, duplicate originals, exclusions, full-text confirmations and pending work. It is not a full PRISMA implementation. For APA/Harvard/Chicago/MLA/IEEE/Vancouver and venue styles, use an authorized, verified CSL processor or reference manager and check its actual rendering. No external upload is implied.

Run `node --test tests/references.test.mjs`. Four fixture tests executed in V8; native manager imports and live metadata are untested.

# Release policy — APPROVED_BY_OWNER (`OWNER-LIVE-2026-12-09-P03-AND-ADRS`; no release before P11)

- Plan version 10.0 does not change the product label 4.1.0. Use semantic product versions; separate development, RC and stable channels, source commit, package version and artifact hash.
- No final release, tag, marketplace publication or tracked package update before P11 and explicit owner approval. Development CI artifacts are not releases.
- Freeze the exact candidate commit; verify applicable gates and CI on that SHA, source rights, package bytes and all approved host checks. Record missing evidence and do not claim full acceptance. No tag reuse, force-push or bypass of branch protection. Use signed tags if a configured authorized signing identity is available; otherwise disclose unsigned status.
- Build from one candidate, bind each package SHA-256 and version to the commit; verify release/tag remote readback and checksums. A limited development release needs separate explicit owner approval and limitations; never represents full scientific acceptance.
- Rollback through a reviewed revert or a new corrected release, not rewriting a published tag. No private data or credentials in public evidence.

The preflight helper is structural only; it does not publish, sign, validate real CI independently or override gates. Remote inventory: release_refs.json. Source: V9-R22 / V9-B14 and V3 §17/21. Owner approval pending.

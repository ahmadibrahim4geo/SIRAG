# Prior-batch reconciliation — 2026-11-30

Baseline audited: `3f2b9f75f3a21191d9b322ef984ffee88dd01c92`. The original master plan is preserved, source blob `dd853a39b013f4bb06cffe40e6b3d2029bd31d3d`.

| Earlier gap | Correction | Evidence / remaining gate |
|---|---|---|
| Prior JS tests not rerun from tracked files | 50 tracked test bodies loaded and run | prior-batches-js-recheck.json; V8 harness, not Node |
| README and capability docs | English main README with approved bilingual opening; refreshed capability/usage | Main README; Arabic elsewhere in repository is intentional |
| ar/en-only routing and profile | BCP 47 languages, separate search/source/review/output, multilingual segmentation and token checks | multilingual and routing reports; host language tools unverified |
| Source registry omissions | All 178 explicit HTTP(S) links from owner plan mapped, 65 added | plan-source-coverage.json; metadata/rights still outstanding |
| External candidate documentation | All 13 §19 README excerpts and root license indications reviewed; GIS Development Skills excerpts and AAREF reviewed | external review and P0 crosswalk; no per-skill audit/installation claim |
| Reference output and bibliometrics | RIS, BibTeX, CSL JSON drafts; observed networks and screening ledger | reference-extension-evidence.json; native imports/live source support open |
| Divergent high-impact scope guard | Explicit approvals required; Crossref fixture tests | authorization-recheck-evidence.json; no live request or timeout test |
| Bundle staleness and security | Seven regenerated portable archives; explicit manifest, symlink/secret checks, staged exclusive output | package-byte and bundle-builder-native evidence; full actual checkout not built |

## Structural audit

- All 54 specialist paths present in the bundle allowlist; root and standalone guidance synchronized.
- 240 files in full manifest, all present in GitHub compare results at the audited snapshot plus this commit's manifest update.
- Root README contains Arabic only in opening lines 1, 5, 7.
- Registry has 178 entries (27 VERIFIED_METADATA, 151 CANDIDATE). All entries remain reference-only unless separately approved; no source licensed or installed merely by presence.

## Blockers

The local terminal cannot resolve github.com, so a full native checkout/CI run and actual full framework build are not confirmed. Previous native fixture reports are retained; additional three native builder fixture tests passed against a synthetic repository, not the entire project. Proprietary clients, actual external code/asset license/security audit, scientific studies, OCR, live metadata, plugin host acceptance and the final license/visual identity remain outstanding. Do not mark any acceptance scenario within-scope PASS from these component tests alone.

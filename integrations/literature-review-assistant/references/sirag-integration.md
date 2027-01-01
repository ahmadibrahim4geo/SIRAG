# SIRAG integration

The specialist modes remain literature-review and systematic-review. The extension reuses SIRAG source reading, reference export, screening and production code. The standalone bundle includes only the dependency closure needed to run independently.

Run sirag-inspect to observe the server and gather schema fingerprints. The adapter checks the locally pinned fingerprints under schemas/sirag-mcp-lock.json. Re-audit inputs and safeguards before updating a changed schema. Source and evidence IDs in SIRAG govern production. The adapter does not create a competing advisory session. Generate session-binding from the latest returned researcher session. Stale state supplied together with a newly computed fingerprint does not establish that it is the latest revision.

The integrated document command accepts one approved literature section. Inline citation numbers follow first appearance and map to the canonical source IDs. Set `include_bibliography: true` to include the ordered references within the section and run the final DOCX evidence gate. Omitting the bibliography produces a draft DOCX and returns the bibliography with the Markdown handoff. Native rendering and field refresh remain separate. Record actual roles through SIRAG using its role input fingerprint and role-execution-receipt schema.

Hosts without local execution use the methods as guidance. Only report a connected account, local file read or MCP tool call when the action was observed.

## One evidence-bound theme

Use the theme workflow for a question within one section and one objective. The workflow consumes findings and appraisal judgments from actual inspected sources. It runs offline and returns study rows, exact claim-to-source links, a proposed decision, and a cited Markdown paragraph. It checks reviewed evidence declarations and locations. A thematic decision does not establish novelty across the field.

| Entry point | Input |
| --- | --- |
| Independently installed Literature Review Assistant | `node scripts/lra.mjs theme input.json` with `{"spec": {…}}` |
| Direct `/سراج أدبيات` with local SIRAG | `sirag_audit_academic_evidence` with `spec.action: "literature_theme"` and the input in `spec.theme` |
| `/سراج باحث` | `sirag_audit_academic_evidence` with `spec.action: "research_lra_stage"`, the approved `spec.handoff`, and `spec.request: {"action":"theme","spec":{…}}` |

Theme input fields:

- Supply `question`, `objective_id`, `section_id`, `title`, and the output `locale`. The Research entry point requires an objective and section in the approved blueprint. Standalone callers use their own scoped IDs.
- Supply the evidence `ledger` with the one section, its reviewed `claims`, `studies`, `reports` and inspected `assets`. Each evidence link carries `reviewed_claim_text` with the exact adjudicated claim. For a conflicting, qualifying or null result, include a separate supported claim that describes it from the same passage. Studies awaiting full or partial source text can remain visible without contributing to the paragraph.
- Supply canonical `references` and `identity_observations` keyed by `report_id`. An observation records `title`, DOI or URL, `locator`, `checked_at`, and `update_status`. For a reference with no DOI, supply the same public HTTPS URL and matching author family name or literal (`author`) and `year`. Bind each appraisal to its study, report, file hash and locator and include `relevance_reason` on each contributing study.
- Choose `decision_kind` from `validate-locally`, `compare-methods` or `build-on-finding`. The decision is a proposal with the supporting claim IDs. Provide `draft_text` to recheck a candidate paragraph. A change requires a new reviewed claim inventory and reconstruction before delivery.

An unresolved appraisal, identity, claim, counter-finding or draft check returns `PARTIAL`, with no paragraph, decision or successful Research receipt. The independent and integrated entry points share the same implementation.

## Researcher folder

When the task authorizes a researcher folder, pass the delivery object as `package` beside the theme in direct MCP and standalone CLI calls, or as `spec.request.package` in Research. After a successful theme audit, SIRAG automatically creates a fresh `Literature_Review/review-*` subfolder. Set `package.project_root` and `package.contract.project_root` to the same existing absolute directory and grant `permissions.write`. An analysis-only request can omit the delivery object. Earlier version folders serve as separate snapshots.

Open `index.html` for study cards, source access and copy status, locators, appraisal, country filtering, map and research decision. The folder includes an evidence CSV, RIS, a readable chapter in Markdown, `review-record.json` and a manifest with file digests. If the document runtime is available, the folder also includes an editable DOCX with numbered citations. Native Word pagination and institutional formatting have their own review. Decisions export locally with the review digest and objective, on the researcher's action. Optional `context` carries a `synthesis`, `gap`, `search_coverage`, related `claim_ids` and proposed `next_steps` for the dashboard.

### Document geographic coverage

Extract study geography from the Methods, Study Area, data description or other reviewed locator. Distinguish field site, area, country, international, global and non-spatial scope. For each `package.study_locations` item, supply `study_id`, `report_id`, `file_id`, `file_sha256`, `locator`, `evidence_text`, `reviewed: true`, `basis: "study-area"`, `scope`, optional `place` and applicable two-letter `countries`. An affiliation or publisher address does not establish study coverage. Count each study once per country. Studies without inspected geographic support appear as unverified.

For exact geographic shapes, supply `geometry_reviewed: true`, `geometry_source`, `crs: "EPSG:4326"` and GeoJSON with longitude first. Use a Point for a documented site and a polygon or multipolygon for an area. Split rings at the antimeridian. The dashboard and `study-coverage.geojson` use observed shapes. A country-only record can shade that country's verified basemap feature. It has no study-site pin. The country list stays usable when geometry is unspecified or a map has no matching feature.

The installed runtime opens a full world basemap offline by default, using public-domain Natural Earth country, river and lake layers at 1:110,000,000. Its boundaries are generalized for global display. Countries without matching geometry remain available in the coverage filters.

To use local layers, set `package.basemap` with `approved_for_local_package: true`, `source`, `license`, `scale` and `crs: "EPSG:4326"`. Provide `features` of `{country, geometry}` or an authorized `path` to a local GeoJSON `FeatureCollection`; for the latter, bind `package.contract.basemap_path`, grant `permissions.read` and specify the alpha-2 `country_property` when it differs from `ISO_A2`. The display uses an equirectangular projection without external tiles. GeoJSON export contains study shapes only.

Set `initial_view: "world"` to open the full-width world map before any zoom. A context boundary with `country: null` draws without contributing to coverage counts. Optional `rivers` and `lakes` arrays contain `{geometry}` entries. Rivers use LineString or MultiLineString and lakes use Polygon or MultiPolygon. Supply data licensed for the intended local use and record the source, terms and available scales. SIRAG draws a light-blue water background, country polygons, rivers, then opaque lake polygons before documented study-site or area overlays.

### Add lawful study copies

Use discovery or a publisher/repository page to identify a direct public PDF and review the copy version and rights. List it in `package.source_copies` with `source_id`, `url`, optional `expected_sha256` and `rights` containing `license`, `version`, `evidence_url`, `locator`, `rights_checked_by`, `public_access: true` and `save_allowed: true`. After reviewing the exact binding, record the researcher's approval by putting its returned `approval_sha256` in `package.contract.approved_downloads`. Enable `network_policy: "ALLOW"`, remote or hybrid execution, `query_contains_private_data: false`, and the distinct `download` and `save_retrieved` flags. Research also inherits the blueprint's network decision. Previously turned-down or changed requests remain pending.

The downloader uses direct HTTPS PDF responses under size limits. It verifies file format and any supplied hash before retaining the bytes privately under `sources/`. The card and manifest record the file digest, exact source and review of rights. Unavailable copies leave their citation and status in the package. A public access candidate or institutional login alone does not authorize saving a copy.

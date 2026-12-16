import assert from "node:assert/strict";
import test from "node:test";
import {
  citationCardFromBibliography,
  synthesizeMultiStudyClaims,
  validateCitationCard
} from "../core/evidence/evidence-ledger-v10.mjs";
import { discoverLiteratureMulti, MOS_DISCOVERY_PROVIDERS } from "../scripts/literature_discovery.mjs";
import { callMcpTool } from "../scripts/sirag_mcp.mjs";
import { exportReferences, renderCslBibliography } from "../scripts/references.mjs";

const PUBLIC_CONTRACT = (query) => ({
  allowed_actions: ["read", "network"],
  forbidden_actions: [],
  network_policy: "ALLOW",
  action_approvals: ["network"],
  approved_public_search_query: query,
  query_contains_private_data: false
});

test("MOS multi-provider discovery parses arXiv Atom, HAL ETD, Zenodo, DataCite, OpenAIRE, ERIC and Europe PMC cleanly", async () => {
  assert.ok(MOS_DISCOVERY_PROVIDERS.includes("hal"));
  assert.ok(MOS_DISCOVERY_PROVIDERS.includes("arxiv"));
  assert.ok(MOS_DISCOVERY_PROVIDERS.includes("eric"));

  const query = "hydrologie aquifère";
  const fetcher = async (url) => {
    const u = String(url);
    if (u.startsWith("https://export.arxiv.org/api/query")) {
      return new Response(
        `<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>https://arxiv.org/abs/2501.00001</id>
            <title>Remote Sensing Aquifer Recharge</title>
            <published>2025-01-03T00:00:00Z</published>
            <summary>Groundwater recharge assessment using GRACE.</summary>
            <author><name>Amina Mansour</name></author>
          </entry>
        </feed>`,
        { status: 200 }
      );
    }
    if (u.startsWith("https://api.archives-ouvertes.fr/search/")) {
      return Response.json({
        response: {
          numFound: 1,
          docs: [
            {
              halId_s: "tel-04000001",
              title_s: ["Hydrologie des nappes alluviales"],
              authFullName_s: ["Nabil Mansour"],
              producedDateY_i: 2023,
              docType_s: "THESE",
              language_s: ["fr"],
              uri_s: "https://theses.hal.science/tel-04000001",
              licence_s: ["https://creativecommons.org/licenses/by/4.0/"]
            }
          ]
        }
      });
    }
    if (u.startsWith("https://zenodo.org/api/records")) {
      return Response.json({
        hits: {
          total: 1,
          hits: [
            {
              id: 99001,
              doi: "10.5281/zenodo.99001",
              links: { self_html: "https://zenodo.org/records/99001" },
              metadata: {
                title: "Recharge Dataset",
                publication_date: "2024-02-01",
                access_right: "open",
                license: { id: "cc-by-4.0" },
                creators: [{ name: "Laila Farouk" }],
                resource_type: { type: "dataset" }
              }
            }
          ]
        }
      });
    }
    if (u.startsWith("https://api.datacite.org/dois")) {
      return Response.json({
        meta: { total: 1 },
        data: [
          {
            attributes: {
              doi: "10.1594/PANGAEA.0001",
              titles: [{ title: "Aquifer Balance Grid" }],
              publicationYear: 2022,
              creators: [{ name: "Hans Weber" }],
              publisher: "PANGAEA",
              language: "de",
              types: { resourceTypeGeneral: "Dataset" },
              rightsList: [{ rightsUri: "https://creativecommons.org/licenses/by/4.0/" }],
              url: "https://doi.pangaea.de/10.1594/PANGAEA.0001"
            }
          }
        ]
      });
    }
    if (u.startsWith("https://api.openaire.eu/graph/v4/research-products")) {
      return Response.json({
        header: { numFound: 1 },
        results: [
          {
            id: "doi_dedup___::1",
            mainTitle: "European Groundwater Open Index",
            publicationDate: "2023-05-01",
            type: "publication",
            language: { code: "en" },
            pids: [{ scheme: "doi", value: "10.1000/openaire-1" }],
            instances: [{ urls: ["https://example.org/oa"] }]
          }
        ]
      });
    }
    if (u.startsWith("https://api.ies.ed.gov/eric/")) {
      return Response.json({
        response: {
          numFound: 1,
          docs: [
            {
              id: "ED650001",
              title: "Spatial Literacy Thesis",
              author: ["Samira Nasser"],
              publicationdateyear: 2024,
              description: "Curriculum evaluation.",
              url: "https://eric.ed.gov/?id=ED650001"
            }
          ]
        }
      });
    }
    if (u.startsWith("https://www.ebi.ac.uk/europepmc/webservices/rest/search")) {
      return Response.json({
        hitCount: 1,
        resultList: {
          result: [
            {
              pmcid: "PMC900001",
              doi: "10.1000/epmc-1",
              title: "Well Water Study",
              pubYear: "2024",
              isOpenAccess: "Y",
              journalTitle: "Env Health",
              authorString: "A. Author"
            }
          ]
        }
      });
    }
    return new Response("Not Found", { status: 404 });
  };

  const multi = await discoverLiteratureMulti(query, PUBLIC_CONTRACT(query), {
    providers: ["arxiv", "hal", "zenodo", "datacite", "openaire", "eric", "europe_pmc"],
    rows: 2,
    fetcher
  });
  assert.equal(multi.status, "METADATA_CANDIDATES");
  assert.equal(multi.coverage_status, "ALL_REQUESTED_PROVIDERS_RESPONDED");
  assert.equal(multi.records.length, 7);
  assert.equal(multi.full_text_review, "NOT_RUN");

  const halEtd = await discoverLiteratureMulti(query, PUBLIC_CONTRACT(query), {
    providers: ["hal", "eric"],
    workType: "dissertation",
    fetcher: async (url) => {
      const u = String(url);
      if (u.includes("archives-ouvertes.fr")) {
        assert.match(u, /docType_s%3ATHESE/);
      } else {
        assert.match(u, /Dissertations/);
      }
      return fetcher(url);
    }
  });
  assert.equal(halEtd.records.length, 2);
  assert.ok(halEtd.records.every((r) => r.type === "dissertation"));
});

test("MOS provider HTTP 429 stays UNVERIFIED without masquerading as empty coverage", async () => {
  const query = "test query rate limit";
  const res = await discoverLiteratureMulti(query, PUBLIC_CONTRACT(query), {
    providers: ["zenodo"],
    fetcher: async () => new Response("", { status: 429 })
  });
  assert.equal(res.status, "UNVERIFIED");
  assert.equal(res.coverage_status, "UNAVAILABLE");
  assert.equal(res.providers[0].http_status, 429);
});

test("Citation Card V4 validates work/edition/copy/passage hierarchy and orthogonal verification axes", () => {
  const ref = {
    id: "REF-1",
    title: "Hydrological Atlas of Egypt",
    authors: [{ family: "Kamel", given: "Tariq" }],
    year: 2024,
    doi: "10.1000/hydro-2024"
  };
  const cardOut = citationCardFromBibliography(
    ref,
    { status: "VERIFIED", provider: "crossref", matched_fields: ["doi", "title", "year"] },
    { citation_id: "CIT-V4-1", claim_ids: ["CLM-1"], schema_version: "4.0", work_id: "WORK-1", edition_id: "ED-1", calendar: "gregorian", date_precision: "year" }
  );
  assert.equal(cardOut.card.schema_version, "4.0");
  assert.equal(cardOut.card.work_id, "WORK-1");
  assert.equal(cardOut.card.verification_axes.identity_verification, "MATCHED");
  assert.equal(cardOut.audit.valid, true);
  assert.equal(cardOut.audit.support_established, false);
  assert.throws(
    () => validateCitationCard({ ...cardOut.card, work_id: "" }),
    /requires work_id/
  );
});

test("Multi-study synthesis detects unit conflicts and retains contradictions without majority voting", () => {
  const res = synthesizeMultiStudyClaims([
    {
      claim_id: "C1",
      claim_text: "Aquifer drawdown increased",
      evidence: [
        { support_status: "SUPPORTS", access_level: "FULL_TEXT", unit: "m/year", design: "cohort", scope: "Western Delta" },
        { support_status: "CONTRADICTS", access_level: "FULL_TEXT", unit: "m/year", design: "remote-sensing", scope: "Eastern Delta" }
      ]
    },
    {
      claim_id: "C2",
      claim_text: "Precipitation trend changed",
      evidence: [
        { support_status: "SUPPORTS", access_level: "FULL_TEXT", unit: "mm/year", design: "station", scope: "North" },
        { support_status: "SUPPORTS", access_level: "FULL_TEXT", unit: "mm/month", design: "grid", scope: "North" }
      ]
    },
    {
      claim_id: "C3",
      claim_text: "Metadata only candidate",
      evidence: [{ support_status: "SUPPORTS", access_level: "METADATA_ONLY" }]
    }
  ]);
  assert.equal(res.results[0].status, "CONFLICTING_EVIDENCE_RETAIN_BOTH");
  assert.equal(res.results[0].majority_vote_forbidden, true);
  assert.equal(res.results[1].status, "UNIT_OR_DENOMINATOR_MISMATCH_BLOCKED");
  assert.equal(res.results[1].unit_conflict_detected, true);
  assert.equal(res.results[2].status, "CANNOT_VERIFY");
});

test("CSL draft styles support APA, Chicago, IEEE, and Arabic Academic across works", () => {
  const records = [
    {
      id: "R1",
      title: "المياه الجوفية في الصحراء",
      authors: [{ family: "النجار", given: "كريم" }],
      year: 2024,
      venue: "المجلة الجغرافية",
      verification_status: "VERIFIED_METADATA"
    },
    {
      id: "R2",
      title: "Spatial Hydrology",
      authors: [{ family: "Smith", given: "Jane" }],
      year: 2023,
      doi: "10.1000/sp-2023",
      verification_status: "VERIFIED_METADATA"
    }
  ];
  for (const style of ["apa", "chicago", "ieee", "arabic_academic"]) {
    const out = renderCslBibliography(records, { style });
    assert.equal(out.count, 2);
    assert.ok(out.text.length > 20);
  }
  const mcpDenied = exportReferences(records, { csl_style: "ieee" });
  assert.equal(mcpDenied.rendered_bibliography.style, "ieee");
  assert.ok(callMcpTool);
});

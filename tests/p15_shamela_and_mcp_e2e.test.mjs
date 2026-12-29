import {createHash} from "node:crypto";
import {mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync} from "node:fs";
import {join} from "node:path";
import {tmpdir} from "node:os";
import {test} from "node:test";
import assert from "node:assert/strict";
import {callMcpTool, MCP_TOOLS} from "../scripts/sirag_mcp.mjs";
import {discoverLiteratureMulti} from "../scripts/literature_discovery.mjs";
import {exportReferences} from "../scripts/references.mjs";

test("P15 catalogue IDs and source scope through the existing MCP tool", async () => {
  assert.ok(MCP_TOOLS.length >= 45);
  assert.equal(new Set(MCP_TOOLS.map(t => t.name)).size, MCP_TOOLS.length);
  const allowed = await callMcpTool("sirag_lookup_knowledge", {query:{source_inventory:{text:"B007"}, permitted_source_ids:["AC06"]}});
  assert.equal(allowed.access_level, "PLAN_METADATA");
  assert.equal(allowed.matches[0].source_id, "AC06");
  assert.ok(allowed.matches[0].urls.length >= 2);
  const denied = await callMcpTool("sirag_lookup_knowledge", {query:{source_inventory:{text:"B007"}, permitted_source_ids:[]}});
  assert.equal(denied.result_count, 0);
});

test("P15 inventory exposes scoped appendix evidence without authorizing full text", async () => {
  const source_inventory = {text:"B003", kind:"entry", include_review:true};
  const observed = await callMcpTool("sirag_lookup_knowledge", {query:{source_inventory, permitted_source_ids:["MOS002"]}});
  assert.equal(observed.access_level, "PLAN_METADATA");
  const [entry] = observed.matches;
  assert.equal(entry.entry_id, "B003");
  assert.equal(entry.appendix_review.status_v14, "PARTIAL");
  assert.equal(entry.appendix_review.observations[0].id, "PLOS-XML");
  assert.equal(entry.appendix_review.observations[0].plan_rows, undefined);
  assert.equal(entry.appendix_review.endpoint_check.license_scope, "ENDPOINT_ONLY");
  assert.equal(entry.appendix_review.endpoint_check.item_reuse_verified, false);
  assert.equal(entry.appendix_review.endpoint_check.plan_rows, undefined);
  const denied = await callMcpTool("sirag_lookup_knowledge", {query:{source_inventory, permitted_source_ids:[]}});
  assert.deepEqual(denied.matches, []);
  const followup = await callMcpTool("sirag_lookup_knowledge", {query:{
    source_inventory:{...source_inventory, text:"B031"}, permitted_source_ids:["MOS022"],
  }});
  const rights = followup.matches[0].appendix_review;
  assert.equal(rights.observations[0].id, "NOAA-WATER-39083");
  assert.deepEqual(rights.item_rights_followup.item_sample_evidence_ids, ["NOAA-WATER-39083"]);
  assert.equal(rights.item_rights_followup.item_reuse_verified, false);
  const officialBook = await callMcpTool("sirag_lookup_knowledge", {query:{
    source_inventory:{...source_inventory, text:"B007"}, permitted_source_ids:["AC06"],
  }});
  const official = officialBook.matches[0].appendix_review.official_item_review;
  assert.equal(official.observations[0].id, "OAPEN-FUP-COASTAL");
  assert.equal(official.item_reuse_verified, false);
});

test("P15 reference export preserves edition details and leaves unknown thesis degrees unset", () => {
  const base = {id:"F1", title:"عنوان اختباري", authors:[{literal:"جامعة الاختبار"}],
    verification_status:"VERIFIED_METADATA", year:2024, volume:2, issue:"4", pages:"12–19", edition:"2"};
  const result = exportReferences([base, {...base,id:"F2",kind:"thesis",institution:"جامعة الاختبار"}]);
  assert.equal(result.csl[0].page,"12–19");
  assert.equal(result.csl[0].edition,"2");
  assert.equal(result.csl[1].publisher,"جامعة الاختبار");
  assert.match(result.ris,/SP  - 12\nEP  - 19/u);
  assert.match(result.bibtex,/@misc\{F2,/u);
});

test("P15 authorized read-only local Shamela lookup through the Python bridge", async () => {
  const dir = realpathSync(mkdtempSync(join(tmpdir(), "sirag-p15-shamela-")));
  try {
    const source = join(dir, "fixture.jsonl");
    writeFileSync(source, JSON.stringify({book_id:"f1", title:"عنوان افتراضي", author:"مؤلف", edition:"fixture",
      part:"1", page:"2", track:"grammar_morphology", text:"عبارة اختبارية"}));
    const contract = {permissions_v10:{read_authorized_local:true, run:true},
      allowed_actions:["read", "run"], forbidden_actions:[], action_approvals:["run"], input_paths:[source]};
    const args = {allow_temp:true, contract, query:{shamela:{query:"عنوان", source_path:source, read_approved:true}}};
    await assert.rejects(callMcpTool("sirag_lookup_knowledge", {...args, contract:undefined}), /explicit local read authorization/);
    const receipt = await callMcpTool("sirag_lookup_knowledge", args);
    assert.equal(receipt.matches[0].source_locator.page, "2");
    assert.equal(receipt.matches[0].excerpt, undefined);
    assert.equal(receipt.source_sha256, createHash("sha256").update(readFileSync(source)).digest("hex"));
  } finally {
    rmSync(dir, {recursive:true, force:true});
  }
});

test("P15 dissertation leads preserve repository provenance and require network consent", async () => {
  const query = "watershed studies";
  const options = {workType:"dissertation", fetcher:async request => {
    assert.equal(new URL(request).searchParams.get("filter"), "type:dissertation");
    return new Response(JSON.stringify({results:[{id:"https://openalex.org/W1", type:"dissertation", title:"Fixture thesis",
      locations:[{source:{type:"repository", display_name:"University archive"}, landing_page_url:"https://example.org/1", version:"submittedVersion"}]},
    {id:"https://openalex.org/W2", type:"article", title:"Unrelated result"}]}));
  }};
  assert.equal((await discoverLiteratureMulti(query, {}, options)).status, "BLOCKED");
  const contract = {allowed_actions:["read", "network"], forbidden_actions:[], network_policy:"ALLOW",
    action_approvals:["network"], approved_public_search_query:query, query_contains_private_data:false};
  const receipt = await discoverLiteratureMulti(query, contract, options);
  const [reference] = receipt.records;
  assert.equal(receipt.records.length, 1);
  assert.equal(reference.access_level, "METADATA_ONLY");
  assert.equal(reference.repository_candidates[0].access_status, "LINK_ONLY");
  assert.equal(reference.degree, null);
});

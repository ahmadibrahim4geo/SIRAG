import assert from "node:assert/strict";
import test from "node:test";
import {callMcpTool} from "../../scripts/sirag_mcp.mjs";

const hash = "a".repeat(64);
const contract = {
  task_id: "fixture", allowed_actions: ["read", "analyze"], forbidden_actions: [],
  network_policy: "DENY", data_policy: "LOCAL_ONLY"
};
const oldOutline = [{id:"m", title:"المنهج", level:1}];
const changedOutline = [{id:"m", title:"المواد وطرائق البحث", level:1}];
const act = (action, payload, session_state) => callMcpTool("sirag_advisory_session", {action, payload, session_state});

test("researcher decisions and functional roles bind to the current outline", async () => {
  let session = await act("start", {
    id:"fixture", entry:"proposal", mode:"create", contract, categories:["science","statistics","data","maps","charts"],
    product:{kind:"masters-thesis", work:"create", outline:{sections:oldOutline,source_sha256:hash},source_policy:"provided-only"}
  });
  assert.deepEqual(session.summary.next_questions, []);
  const roles = session.summary.research_board;
  assert.ok(roles.every(role => role.status === "NOT_RUN"));
  for (const expected of ["director","data-collector","domain-specialist","statistician","gis-analyst","cartographer",
    "academic-writer","language-editor","scientific-reviewer","integrity-reviewer","document-specialist","quality-assurance"]) {
    assert.ok(roles.some(role => role.id === expected));
  }
  session = await act("propose_outline", {sections:changedOutline, reason:"Use approved department wording"}, session.session_state);
  assert.deepEqual(session.summary.academic_product.effective_outline, oldOutline);
  const revision = session.summary.academic_product.outline_proposal.revision;
  session = await act("record_role", {id:"director",status:"PASS",evidence:"Fixture check before final decision"}, session.session_state);
  assert.equal(session.summary.research_board[0].status, "PASS");
  session = await act("decide_outline", {revision,decision:"accepted"}, session.session_state);
  assert.deepEqual(session.summary.academic_product.effective_outline, changedOutline);
  assert.equal(session.summary.research_board[0].status, "NOT_RUN");
  session = await act("academic_product", {kind:"book",work:"create"}, session.session_state);
  await assert.rejects(act("decide_outline", {revision,decision:"accepted"}, session.session_state), /Current outline proposal/);
  assert.equal(session.summary.next_questions[0].key, "guidelines");
  session = await act("mark_intake_asked", {keys:["guidelines"]}, session.session_state);
  assert.deepEqual(session.summary.next_questions, []);
});

test("narrow Arabic review only activates applicable board roles", async () => {
  const input = {id:"fixture",entry:"manuscript",mode:"review-only",contract,categories:["grammar"],
    document:{id:"draft",sha256:hash},locations:["body paragraph 3"],
    product:{kind:"research-paper",work:"review",extent:"part"}};
  const {summary,session_state} = await act("start", input);
  assert.deepEqual(summary.research_board.map(role => role.id), ["director","language-editor","quality-assurance"]);
  assert.deepEqual(summary.next_questions, []);
  await assert.rejects(act("record_role", {id:"data-collector",status:"PASS",evidence:"outside scope"}, session_state), /Scoped role/);
  const revised = await act("attach_document", {id:"draft-revision",sha256:"b".repeat(64)}, session_state);
  assert.equal(revised.summary.academic_product, null);
});

test("source table and final site index preserve distinct products, cost and use rights", async () => {
  const base = {name:"Fixture mapping authority", url:"https://example.invalid/datasets", role:"PRODUCER", producer:"Fixture",
    subdomain:"ارتفاع", tier:"FREE_NO_FEE", commercial_use:"PROHIBITED", verification_status:"DOCUMENTATION_REVIEWED",
    coverage:"Synthetic area", data_nature:"terrain model", formats:"GeoTIFF", license:"Noncommercial use", caveats:"Test products only"};
  const sources = [{...base,product:"Terrain 30"},{...base,product:"Terrain 90"},
    {...base,product:"Terrain 30",subdomain:"تضاريس"}];
  const request = {topic:"نماذج الارتفاع",locale:"ar",methodology_text:"مراجعة دليل المنتج التجريبي",
    limitations_text:"البيانات اصطناعية",subdomains_covered:["ارتفاع","تضاريس"],sources};
  const table = await callMcpTool("sirag_data_source_product", {spec:{...request,mode:"table"}});
  assert.deepEqual(table.rows.map(row=>row.number), [1,2]);
  assert.match(table.markdown, /متاح دون رسوم.*غير مسموح/u);
  const report = await callMcpTool("sirag_data_source_product", {spec:{...request,mode:"report"}});
  assert.equal(report.status, "REPORT_ASSEMBLED");
  assert.deepEqual(report.rows, table.rows);
  assert.match(report.markdown.split("## ").at(-1), /^فهرس مواقع ومصادر البيانات[\s\S]*Terrain 30[\s\S]*Terrain 90/u);
  assert.doesNotMatch(report.markdown, /SIRAG|سِراج/iu);
  const discovery = await callMcpTool("sirag_discover_data_sources", {spec:{topics:["elevation","مناخ"]}});
  assert.equal(discovery.status, "REVIEW_SOURCES");
  assert.deepEqual(discovery.local.map(group=>group.topic), ["elevation","مناخ"]);
  assert.deepEqual(discovery.providers, []);
});

import assert from "node:assert/strict";
import test from "node:test";
import {callMcpTool} from "../../scripts/sirag_mcp.mjs";

const document = {id:"synthetic-document",sha256:"a".repeat(64)};
const outline = {source_sha256:"b".repeat(64),sections:[{id:"method",title:"المنهج",level:1}]};
const contract = {
  task_id:"v41-routing-fixture",
  allowed_actions:["read","analyze"],
  forbidden_actions:["network","download","overwrite","publish"],
  network_policy:"DENY",data_policy:"LOCAL_ONLY"
};
const review = {entry:"manuscript",mode:"review-only",document};
const production = {entry:"proposal",mode:"create"};

const cases = [
  {id:"R01 grammar with a listed folder",input:review,locale:"ar-EG",categories:["grammar"],
    product:{kind:"research-paper",work:"review",source_folder:"tests/fixtures"},
    expected:["language-editor"],excluded:["data-collector","source-verifier","scientific-reviewer"]},
  {id:"R02 spelling in one passage",input:{...review,locations:["paragraph:1"]},locale:"en",categories:["spelling"],
    product:{kind:"thesis-chapter",work:"review"},expected:["language-editor"],excluded:["academic-writer","scientific-reviewer"]},
  {id:"R03 method and statistics",input:review,locale:"en",categories:["methodology","statistics"],
    product:{kind:"technical-report",work:"review"},expected:["methods-specialist","statistician","scientific-reviewer"],excluded:["data-collector"]},
  {id:"R04 reference and claim support",input:review,locale:"ar",categories:["sources","claims"],
    product:{kind:"scientific-review",work:"review"},expected:["source-verifier","integrity-reviewer"],excluded:["academic-writer"]},
  {id:"R05 map and chart review",input:review,locale:"ar-EG",categories:["maps","charts"],
    product:{kind:"technical-report",work:"review"},expected:["cartographer","visualization-specialist"],excluded:["academic-writer"]},
  {id:"R06 numbering only",input:{...review,mode:"edit"},locale:"ar",categories:["numbering"],
    product:{kind:"masters-thesis",work:"format"},expected:["document-specialist"],excluded:["language-editor","source-verifier"]},
  {id:"P01 source table",input:production,locale:"en",categories:["discovery"],
    product:{kind:"source-table",work:"create"},expected:["data-collector","source-verifier"],excluded:["academic-writer"]},
  {id:"P02 expanded source report",input:production,locale:"ar-EG",categories:["discovery"],
    product:{kind:"source-report",work:"create"},expected:["data-collector","academic-writer","scientific-reviewer"],excluded:["statistician"]},
  {id:"P03 approved paper section",input:{...production,locations:["section:method"]},locale:"ar",categories:["science"],
    product:{kind:"research-paper",work:"create",outline,extent:"part"},expected:["academic-writer","scientific-reviewer"],excluded:["cartographer"]},
  {id:"P04 thesis chapter",input:production,locale:"en",categories:["science","structure"],
    product:{kind:"thesis-chapter",work:"create",outline},expected:["academic-writer","document-specialist"],excluded:["cartographer"]},
  {id:"P05 geographic technical report",input:production,locale:"ar-EG",categories:["maps","statistics","data"],
    product:{kind:"technical-report",work:"create"},expected:["gis-analyst","cartographer","statistician","data-collector"],excluded:[]},
  {id:"P06 research proposal",input:production,locale:"en-GB",categories:["idea"],
    product:{kind:"research-proposal",work:"create"},expected:["methods-specialist","literature-researcher"],excluded:["gis-analyst"]}
];

for (const {id,input,locale,categories,product,expected,excluded} of cases) {
  test("V4.1 structured scope " + id, async () => {
    const result = await callMcpTool("sirag_advisory_session",{
      action:"start",payload:{id,...input,locale,categories,product,contract}
    });
    const {summary,session_state:session} = result;
    const plannedRoles = summary.research_board.map(role=>role.id);
    for (const role of expected) assert.ok(plannedRoles.includes(role),role);
    for (const role of excluded) assert.ok(!plannedRoles.includes(role),role);
    assert.ok(summary.research_board.every(role=>role.status==="NOT_RUN"));
    assert.ok(summary.next_questions.length<=1);
    assert.deepEqual(session.contract,contract);
    assert.deepEqual(summary.categories,categories);
    assert.equal(summary.active,input.document?.sha256??null);
    assert.deepEqual(session.locations,input.locations??[]);
  });
}

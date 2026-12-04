import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {createHash} from "node:crypto";
import {existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import os from "node:os";
import path from "node:path";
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
const python = process.env.SIRAG_PYTHON || (process.platform === "win32" ? "python" : "python3");
const hasDocx = () => spawnSync(python, ["-c","import docx, lxml"]).status === 0;
const fingerprint = file => createHash("sha256").update(readFileSync(file)).digest("hex");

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
  session = await act("record_role", {id:"director",status:"PASS",evidence:"missing-fixture.json#/report"}, session.session_state);
  assert.equal(session.summary.research_board[0].status, "PARTIAL");
  session = await act("decide_outline", {revision,decision:"accepted"}, session.session_state);
  assert.deepEqual(session.summary.academic_product.effective_outline, changedOutline);
  assert.equal(session.summary.research_board[0].status, "NOT_RUN");
  session = await act("propose_outline", {sections:oldOutline, reason:"A later optional revision"}, session.session_state);
  assert.deepEqual(session.summary.academic_product.effective_outline, changedOutline);
  session = await act("decide_outline", {revision:session.session_state.revision,decision:"rejected"}, session.session_state);
  assert.deepEqual(session.summary.academic_product.effective_outline, changedOutline);
  session = await act("academic_product", {kind:"book",work:"create"}, session.session_state);
  await assert.rejects(act("decide_outline", {revision,decision:"accepted"}, session.session_state), /Current outline proposal/);
  assert.equal(session.summary.next_questions[0].key, "guidelines");
  session = await act("mark_intake_asked", {keys:["guidelines"]}, session.session_state);
  assert.deepEqual(session.summary.next_questions, []);
});

test("narrow Arabic review only activates applicable board roles", async () => {
  const input = {id:"fixture",entry:"manuscript",mode:"review-only",contract,categories:["grammar"],
    document:{id:"draft",sha256:hash},locations:["body paragraph 3"],
    product:{kind:"research-paper",work:"review",extent:"part",source_folder:"tests/fixtures"}};
  const {summary,session_state} = await act("start", input);
  assert.deepEqual(summary.research_board.map(role => role.id), ["director","language-editor","quality-assurance"]);
  assert.deepEqual(summary.next_questions, []);
  await assert.rejects(act("record_role", {id:"data-collector",status:"PASS",evidence:"outside scope"}, session_state), /Scoped role/);
  await assert.rejects(callMcpTool("sirag_read_source_folder", {
    folder:"tests/fixtures",read_authorized:true,session_state
  }), /exceeds the current session scope/);
  const revised = await act("attach_document", {id:"draft-revision",sha256:"b".repeat(64)}, session_state);
  assert.equal(revised.summary.academic_product, null);
});

test("role PASS requires readable, hash-bound evidence for the current scope", async t => {
  const dir = mkdtempSync(path.join(os.tmpdir(),"sirag-role-proof-"));
  t.after(() => rmSync(dir,{recursive:true,force:true}));
  const pathToEvidence = path.join(dir,"run.json");
  const session = await act("start", {
    id:"role-proof",entry:"manuscript",mode:"review-only",contract,categories:["grammar"],
    document:{id:"synthetic",sha256:hash},locations:["paragraph:0"]
  });
  const role = session.summary.research_board.find(entry => entry.id === "language-editor");
  const result = {role_id:role.id,input_sha256:role.input_sha256,run_id:"grammar-review-fixture",status:"PASS"};
  writeFileSync(pathToEvidence,JSON.stringify({"review/result":result}));
  const evidence = {kind:"local-json-result",path:pathToEvidence,locator:"/review~1result",
    input_sha256:role.input_sha256,sha256:fingerprint(pathToEvidence)};
  const record = (proof,state=session.session_state) => callMcpTool("sirag_advisory_session",{
    action:"record_role",allow_temp:true,session_state:state,payload:{id:role.id,status:"PASS",evidence:proof}
  });
  await assert.rejects(record({...evidence,path:path.join(dir,"missing.json")}),/ENOENT/);
  await assert.rejects(record({...evidence,locator:"/missing"}),/Pointer does not exist/);
  await assert.rejects(record({...evidence,sha256:"e".repeat(64)}),/SHA-256 mismatch/);
  await assert.rejects(act("record_role",{id:role.id,status:"PASS",evidence},session.session_state),/escapes authorized/);
  const verified = await record(evidence);
  assert.equal(verified.summary.research_board.find(entry=>entry.id===role.id).status,"PASS");
  const revised = await act("attach_document",{id:"revision",sha256:"b".repeat(64)},verified.session_state);
  await assert.rejects(record(evidence,revised.session_state),/current local JSON result/);
  writeFileSync(pathToEvidence,"{}");
  const readback = await callMcpTool("sirag_advisory_session",{
    action:"summary",allow_temp:true,session_state:verified.session_state
  });
  assert.equal(readback.summary.research_board.find(entry=>entry.id===role.id).status,"PARTIAL");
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

test("source discovery and delivery honor the current researcher product and network scope", async () => {
  const input = {
    id:"source-handoff", entry:"idea", mode:"create", categories:["discovery"],
    contract:{...contract,allowed_actions:["read","analyze","draft"]},
    product:{kind:"source-table",work:"create"}
  };
  let session = await act("start", input);
  const topics = ["elevation","مناخ"];
  const discover = spec => callMcpTool("sirag_discover_data_sources", {spec,session_state:session.session_state});
  const deliver = spec => callMcpTool("sirag_data_source_product", {spec,session_state:session.session_state});
  const discovery = await discover({topics});
  assert.deepEqual(discovery.local.map(group=>group.topic), topics);
  await assert.rejects(discover({topics,provider_queries:[{}]}), /local catalog discovery only/);
  const planned=await discover({topics,plan_only:true,provider_queries:[{topic:"elevation",request:{provider:"datacite",keyword:"digital elevation",limit:5}}]});
  assert.equal(planned.status,"PLAN_ONLY");
  assert.equal(planned.providers[0].network_performed,false);
  const networkRestricted = await act("start", {...input,contract:{...input.contract,data_policy:"SUGGEST_MISSING"}});
  await assert.rejects(callMcpTool("sirag_discover_data_sources", {
    spec:{topics,provider_queries:[{}]},session_state:networkRestricted.session_state
  }), /TaskContract denies network/);
  const supplied = await act("start", {...input,product:{...input.product,source_policy:"provided-only"}});
  await assert.rejects(callMcpTool("sirag_discover_data_sources", {
    spec:{topics},session_state:supplied.session_state
  }), /does not authorize data-source discovery/);
  const folder = await act("start", {...input,product:{...input.product,source_folder:"tests/fixtures"}});
  await assert.rejects(callMcpTool("sirag_read_source_folder", {
    folder:"docs",read_authorized:true,session_state:folder.session_state
  }), /differs from current session folder/);

  session = await act("record_role", {id:"data-collector",status:"PASS",evidence:"Two topics queried in the local fixture catalog"}, session.session_state);
  const request = {topic:"Elevation", sources:[{
    name:"Fixture producer",url:"https://example.invalid/elevation",role:"PRODUCER",product:"Terrain fixture",
    subdomain:"Elevations",tier:"FREE_NO_FEE",commercial_use:"UNKNOWN",verification_status:"UNVERIFIED_IN_SESSION"
  }]};
  await assert.rejects(deliver({...request,mode:"report"}), /differs from session product/);
  const table = await deliver({...request,mode:"table"});
  assert.equal(table.rows[0].name, request.sources[0].name);
  assert.equal(session.summary.research_board.find(role=>role.id==="data-collector").status, "PARTIAL");
});

test("evidence-gated DOCX receives the current approved outline from the dialogue", async t => {
  const dir = mkdtempSync(path.join(os.tmpdir(),"sirag-dialogue-docx-"));
  t.after(() => rmSync(dir,{recursive:true,force:true}));
  const target_path = path.join(dir,"approved.docx");
  const body = "يصف هذا القسم إجراءً مقترحًا لاختبار اتساق القياس.";
  const spec = {
    genre:"research-proposal",language:"ar",title:"مقترح بحثي تجريبي",
    delivery_mode:"final",creation_approved:true,content_approved:true,
    sections:[{id:"m",heading:changedOutline[0].title,body}],
    evidence:{
      document_type:"research-proposal",outline:changedOutline,sources:[],
      sections:[{...changedOutline[0],content_reviewed:true,objective_ids:["o"],paragraphs:[
        {id:"p",text:body,claim_ids:[],citation_ids:[],claim_inventory_reviewed:true}
      ]}],
      objectives:[{id:"o",text:"وصف طريقة اختبار اتساق القياس",method_section_ids:["m"]}],
      claims:[]
    }
  };
  const input = {
    id:"docx-handoff",entry:"proposal",mode:"create",categories:["science"],
    contract:{...contract,allowed_actions:["read","analyze","draft","create_output"]},
    product:{kind:spec.genre,work:"create"}
  };
  let session = await act("start", input);
  const build = (doc = spec, snapshot = session.session_state) => callMcpTool("sirag_build_formatted_docx", {
    spec:doc,target_path,write_approved:true,allow_temp:true,session_state:snapshot
  });
  session = await act("propose_outline", {sections:changedOutline,reason:"Researcher review of proposal structure"}, session.session_state);
  await assert.rejects(build(), /supplied or accepted outline required/);
  session = await act("decide_outline", {revision:session.session_state.revision,decision:"accepted"}, session.session_state);
  assert.deepEqual(session.summary.next_questions,[]);
  await assert.rejects(build({...spec,approved_outline:oldOutline}), /differs from current session outline/);
  await assert.rejects(build({...spec,genre:"scientific-report"}), /genre differs/);
  const advisory = await act("start", {...input,mode:"propose"});
  await assert.rejects(build(spec,advisory.session_state), /creation mode required/);
  const revised = await act("attach_document", {id:"new-version",sha256:hash}, session.session_state);
  await assert.rejects(build(spec,revised.session_state), /Current session writing product required/);
  assert.equal(existsSync(target_path), false);

  await t.test("assembles and reads back approved headings and reviewed text", async st => {
    if (!hasDocx()) return st.skip("python-docx and lxml required");
    const result = await build();
    assert.equal(result.delivery_mode,"final");
    assert.equal(result.evidence_gate.status,"DECLARATIONS_CONSISTENT");
    const opened = spawnSync(python, ["-X","utf8","-c",
      "import json, sys; from docx import Document; print(json.dumps([p.text for p in Document(sys.argv[1]).paragraphs]))",
      target_path], {encoding:"utf8"});
    assert.equal(opened.status,0,opened.stderr);
    const paragraphs = JSON.parse(opened.stdout);
    assert.ok(paragraphs.includes(changedOutline[0].title));
    assert.ok(paragraphs.includes(body));
    assert.ok(!paragraphs.includes(oldOutline[0].title));
  });

  await t.test("reads the approved formatting template and rejects a changed file", async st => {
    if (!hasDocx()) return st.skip("python-docx and lxml required");
    const template = path.join(dir,"قالب القسم.docx");
    const output = path.join(dir,"from-template.docx");
    const create = spawnSync(python,["-X","utf8","-c",[
      "import sys", "from docx import Document", "from docx.oxml import OxmlElement", "from docx.oxml.ns import qn", "from docx.shared import Cm, Pt",
      "doc = Document()", "normal = doc.styles['Normal']", "normal.font.name = 'Liberation Serif'",
      "normal.font.size = Pt(15)", "normal._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:cs'), 'Amiri')",
      "normal.paragraph_format.line_spacing = 1.6", "normal.paragraph_format.space_after = Pt(10)",
      "heading = doc.styles['Heading 1']", "heading.font.size = Pt(19)",
      "rpr = heading._element.get_or_add_rPr()", "size = rpr.find(qn('w:szCs'))",
      "if size is None:", "    size = OxmlElement('w:szCs')", "    rpr.append(size)", "size.set(qn('w:val'), '38')",
      "doc.sections[0].right_margin = Cm(3.4)", "doc.sections[0].page_width = Cm(20)",
      "doc.add_paragraph('نص من القالب لا ينتمي إلى المنتج')", "doc.save(sys.argv[1])"
    ].join("\n"),template],{encoding:"utf8"});
    assert.equal(create.status,0,create.stderr);
    const templateHash = fingerprint(template);
    const guidance = {status:"supplied",kind:"docx-template",locator:template,sha256:templateHash};
    const templated = await act("start",{...input,product:{...input.product,guidance,
      outline:{sections:changedOutline,source_sha256:hash}}});
    const render = (target_path, changes = {}) => callMcpTool("sirag_build_formatted_docx", {
      spec:{...spec,...changes},target_path,write_approved:true,allow_temp:true,session_state:templated.session_state
    });
    await assert.rejects(render(output,{format_template:{path:template,sha256:hash}}), /template differs from current session/);
    await assert.rejects(render(output,{font_overrides:{body_pt:17}}), /formatting override conflicts/);
    assert.equal(existsSync(output),false);
    const result = await render(output);
    const receipt = result.font_availability_notice.format_template;
    assert.equal(receipt.source_sha256,templateHash);
    assert.equal(receipt.applied_settings.heading_pts["1"],19);
    assert.equal(receipt.applied_settings.body_pt,15);
    assert.ok(receipt.fallback_fields.includes("caption_pt"));
    const readback = spawnSync(python,["-X","utf8","-c",[
      "import json, sys", "from docx import Document", "from docx.oxml.ns import qn",
      "doc = Document(sys.argv[1])", "section = doc.sections[0]",
      "para = next(p for p in doc.paragraphs if p.text == sys.argv[2])",
      "heading = next(p for p in doc.paragraphs if p.text == sys.argv[3])",
      "cs = para.runs[0]._r.rPr.rFonts.get(qn('w:cs'))",
      "print(json.dumps([round(section.page_width.cm, 1), round(section.right_margin.cm, 1), para.runs[0].font.size.pt, heading.runs[0].font.size.pt, cs, para.paragraph_format.line_spacing, para.paragraph_format.space_after.pt, [p.text for p in doc.paragraphs]]))"
    ].join("\n"),output,body,changedOutline[0].title],{encoding:"utf8"});
    assert.equal(readback.status,0,readback.stderr);
    const [width,margin,bodySize,headingSize,cs,lineSpacing,spaceAfter,text] = JSON.parse(readback.stdout);
    assert.deepEqual([width,margin,bodySize,headingSize,cs,lineSpacing,spaceAfter],[20,3.4,15,19,"Amiri",1.6,10]);
    assert.ok(!text.includes("نص من القالب لا ينتمي إلى المنتج"));
    assert.equal(fingerprint(template),templateHash);
    writeFileSync(template,"deliberately changed after approval");
    const staleOutput = path.join(dir,"stale.docx");
    await assert.rejects(render(staleOutput), /Formatting template differs from the approved SHA-256/);
    assert.equal(existsSync(staleOutput),false);
  });
});

test("a selected chapter uses its approved subtree without bringing other thesis sections into the DOCX", async t => {
  const full = [
    {id:"intro",title:"المقدمة",level:1},
    {id:"part-two",title:"الباب الثاني",level:1},
    {id:"chapter-two",title:"الفصل الثاني: منهج الدراسة",level:2},
    {id:"sampling",title:"اختيار العينة",level:3},
    {id:"validation",title:"التحقق من العينة",level:4},
    {id:"chapter-three",title:"الفصل الثالث: النتائج",level:2},
    {id:"third-sampling",title:"اختيار العينة",level:3},
    {id:"conclusion",title:"الخاتمة",level:1}
  ];
  const expected=full.slice(2,5).map(section=>({...section,level:section.level-1}));
  const input={id:"chapter-only",entry:"proposal",mode:"create",categories:["science"],
    locations:["section-tree:chapter-two", "section:sampling"],
    contract:{...contract,allowed_actions:["read","analyze","draft","create_output"]},
    product:{kind:"thesis-chapter",work:"continue",extent:"part",outline:{sections:full,source_sha256:hash}}};
  const session=await act("start",input);
  assert.deepEqual(session.summary.academic_product.effective_outline,full);
  assert.deepEqual(session.summary.academic_product.production_scope,{status:"READY",outline:expected});

  const selected=await act("start",{...input,locations:["section:validation","section:chapter-two"]});
  assert.deepEqual(selected.summary.academic_product.production_scope.outline,[expected[0],{...expected[2],level:2}]);
  const exact=await act("start",{...input,locations:["section:chapter-two"]});
  assert.deepEqual(exact.summary.academic_product.production_scope.outline,[expected[0]]);

  const dir=mkdtempSync(path.join(os.tmpdir(),"sirag-partial-chapter-"));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const target_path=path.join(dir,"chapter-two.docx");
  const contents=["يشرح الفصل منهج الدراسة المقترح.","يحدد هذا القسم طريقة اختيار العينة.","يوضح هذا القسم طريقة التحقق من العينة."];
  const spec={genre:"thesis-chapter",language:"ar",title:expected[0].title,delivery_mode:"final",
    title_page:false,toc:false,creation_approved:true,content_approved:true,
    sections:expected.map(({id,title,level},i)=>({id,heading:title,level,body:contents[i]})),
    evidence:{document_type:"standalone-chapter",outline:expected,sources:[],claims:[],
      objectives:[{id:"objective",text:"وصف منهج الدراسة",method_section_ids:[expected[0].id],result_section_ids:["chapter-three"]}],
      sections:expected.map((section,i)=>({...section,content_reviewed:true,objective_ids:["objective"],paragraphs:[
        {id:"p"+i,text:contents[i],claim_ids:[],citation_ids:[],claim_inventory_reviewed:true}
      ]}))}};
  const build=(session_state,doc=spec)=>callMcpTool("sirag_build_formatted_docx",{spec:doc,target_path,
    write_approved:true,allow_temp:true,session_state});
  const unknown=await act("start",{...input,locations:["section-tree:chapter-two","الفصل الثالث"]});
  assert.deepEqual(unknown.summary.academic_product.production_scope.unresolved_locations,["الفصل الثالث"]);
  await assert.rejects(build(unknown.session_state),/requires authorized section/);
  const whole=await act("start",{...input,product:{...input.product,extent:"whole"}});
  await assert.rejects(build(whole.session_state),/Whole-document production conflicts/);
  await assert.rejects(build(session.session_state,{...spec,approved_outline:full}),/differs from current session outline/);
  await assert.rejects(build(session.session_state,{...spec,approved_project_outline:full}),/comes from the current session/);
  assert.equal(existsSync(target_path),false);

  const proposal=await act("propose_outline",{reason:"Restructure the chapter after the agreed draft",
    sections:full.map(section=>section.id==="chapter-two"?{...section,id:"revised-chapter"}:section)},session.session_state);
  assert.deepEqual(proposal.summary.academic_product.production_scope.outline,expected);
  const accepted=await act("decide_outline",{revision:proposal.session_state.revision,decision:"accepted"},proposal.session_state);
  assert.equal(accepted.summary.academic_product.production_scope.status,"SECTION_SELECTION_REQUIRED");
  await assert.rejects(build(accepted.session_state),/requires authorized section/);

  await t.test("final assembly preserves approved titles and levels and excludes duplicate titles outside scope", async st=>{
    if(!hasDocx())return st.skip("python-docx and lxml required");
    const outside={id:"chapter-three",heading:full[5].title,level:1,body:"مادة غير مأذون بها."};
    await assert.rejects(build(session.session_state,{...spec,sections:[...spec.sections,outside]}),/section headings or order/);
    await assert.rejects(build(session.session_state,{...spec,sections:[...spec.sections].reverse()}),/section headings or order/);
    const stale=await build(session.session_state,{...spec,evidence:{...spec.evidence,
      objectives:[{...spec.evidence.objectives[0],result_section_ids:["invented-result-chapter"]}]}});
    assert.equal(stale.status,"BLOCKED");
    assert.ok(stale.evidence_gate.issues.some(issue=>issue.code==="OBJECTIVE_CHAIN"));
    assert.equal(existsSync(target_path),false);
    const result=await build(session.session_state);
    assert.equal(result.delivery_mode,"final",JSON.stringify(result));
    assert.deepEqual(result.evidence_gate.external_objective_links,[{
      objective_id:"objective",method_section_ids:[],outcome_section_ids:["chapter-three"],status:"OUTSIDE_DELIVERY_SCOPE"
    }]);
    const readback=spawnSync(python,["-X","utf8","-c",[
      "import json, sys", "from docx import Document", "doc=Document(sys.argv[1])",
      "print(json.dumps([[p.text,p.style.style_id] for p in doc.paragraphs]))"
    ].join("\n"),target_path],{encoding:"utf8"});
    assert.equal(readback.status,0,readback.stderr);
    const paragraphs=JSON.parse(readback.stdout);
    assert.deepEqual(paragraphs.filter(([,style])=>style.startsWith("Heading")),expected.map(row=>[row.title,"Heading"+row.level]));
    assert.ok(contents.every(body=>paragraphs.some(([text])=>text===body)));
    assert.ok(!paragraphs.some(([text])=>text===full[5].title));
  });
});

test("the same advisory session limits manuscript review to its version, category and paragraph", async t => {
  const dir = mkdtempSync(path.join(os.tmpdir(),"sirag-dialogue-review-"));
  t.after(() => rmSync(dir,{recursive:true,force:true}));
  const source_path = path.join(dir,"source.docx");
  const target_path = path.join(dir,"reviewed.docx");
  const input = {
    id:"review-handoff",entry:"manuscript",mode:"review-only",
    contract:{...contract,allowed_actions:["read","analyze","create_copy"]},
    categories:["grammar"],locations:["paragraph:1"],document:{id:"manuscript",sha256:hash},
    product:{kind:"research-paper",work:"review"}
  };
  let session = await act("start", input);
  const review = (args = {}) => callMcpTool("sirag_review_manuscript", {
    source_path,allow_temp:true,session_state:session.session_state,...args
  });
  await assert.rejects(review({categories:["spelling"]}), /categories exceed session scope/);
  await assert.rejects(review({paragraph_indices:[0,1]}), /paragraphs exceed session scope/);
  await assert.rejects(review({expected_sha256:"b".repeat(64)}), /current session document version/);
  await assert.rejects(review({mode:"corrected-copy",target_path,write_approved:true,edits_approved:true}), /Session edit mode required/);
  assert.equal(existsSync(target_path), false);

  const edits = {mode:"corrected-copy",target_path,write_approved:true,edits_approved:true};
  session = await act("start", {...input,mode:"edit",locations:["paragraph:1:12:18"],
    product:{...input.product,work:"edit"}});
  session = await act("record_issue", {
    id:"grammar-1",category:"grammar",classification:"confirmed",severity:"MINOR",
    locator:session.session_state.locations[0],original:"يحللان",proposed:"يحللا",explanation:"حذف النون بعد لم"
  }, session.session_state);
  await assert.rejects(act("approved_edits", {sha256:hash,ids:["grammar-1"]}, session.session_state), /Unapproved/);
  session = await act("decision", {id:"grammar-1",decision:"accepted"}, session.session_state);
  const plan = await act("approved_edits", {sha256:hash,ids:["grammar-1"]}, session.session_state);
  assert.equal(plan.approved_edits[0].replacement,"يحللا");
  assert.equal(plan.approved_edits[0].source_sha256,hash);
  await assert.rejects(review(edits), /exact approved issue export/);

  await t.test("audits and corrects selected Arabic grammar in a new local copy", async st => {
    if (!hasDocx()) return st.skip("python-docx and lxml required");
    const before = ["المحللون لم يستخدمون القيم المقدَّرة في الفحص الأول.",
      "قال الباحث أن النتائج أولية. لن يراجعونها الآن، ولن يراجعو الجداول قبل التحقق من 12 قيمة. ونقلوا «لم يفحصونها» كما وردت."];
    const created = spawnSync(python, ["-X","utf8","-c",
      "from docx import Document; import sys; d=Document(); [d.add_paragraph(p) for p in sys.argv[2:]]; d.save(sys.argv[1])",
      source_path,...before], {encoding:"utf8"});
    assert.equal(created.status,0,created.stderr);
    const sha256 = fingerprint(source_path);
    session = await act("start", {...input,document:{...input.document,sha256}});
    const audit = await review();
    assert.deepEqual(audit.authorized_paragraph_indices,[1]);
    assert.equal(audit.findings_count,2);
    assert.ok(audit.findings.every(finding=>finding.category==="grammar"));
    session = await act("start", {...input,mode:"edit",document:{...input.document,sha256},
      product:{...input.product,work:"edit"}});
    const corrected = await review({mode:"corrected-copy",target_path,write_approved:true,edits_approved:true});
    assert.equal(corrected.applied_count,2);
    const opened = spawnSync(python, ["-X","utf8","-c",
      "import json, sys; from docx import Document; print(json.dumps([p.text for p in Document(sys.argv[1]).paragraphs]))",
      target_path], {encoding:"utf8"});
    assert.equal(opened.status,0,opened.stderr);
    assert.deepEqual(JSON.parse(opened.stdout),[before[0],before[1].replace("أن النتائج","إن النتائج").replace("يراجعونها","يراجعوها")]);
    assert.equal(fingerprint(source_path),sha256);
  });
});

test("a pasted Arabic excerpt keeps its advisory scope without a Word document", async () => {
  const text = "راجعنا أربعة خرائط، وعلى الباحثين أن يكونون حذرين.";
  const sha256 = createHash("sha256").update(text,"utf8").digest("hex");
  const {session_state} = await act("start", {
    id:"excerpt-review",entry:"manuscript",mode:"review-only",contract,categories:["grammar"],
    locations:["excerpt"],document:{id:"pasted-excerpt",sha256},
    product:{kind:"research-paper",work:"review",extent:"part"}
  });
  const review = args => callMcpTool("sirag_review_manuscript", {text,session_state,...args});
  const result = await review({});
  assert.deepEqual(result.categories,["grammar"]);
  assert.deepEqual(result.rhetoric_alerts.flatMap(alert=>alert.matches),["أربعة خرائط","يكونون"]);
  assert.deepEqual(result.rhetoric_alerts.flatMap(alert=>alert.proposed_edits.map(edit=>edit.replacement)),["أربع خرائط","يكونوا"]);
  await assert.rejects(review({text:text+" فقرة جديدة."}), /differs from the current session excerpt/);
  await assert.rejects(review({categories:["spelling"]}), /categories exceed session scope/);
  await assert.rejects(review({paragraph_indices:[0]}), /apply to DOCX inputs/);
});

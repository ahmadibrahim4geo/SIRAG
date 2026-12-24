import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import { createResearchBlueprint, draftPlannedMethodologySection } from "../core/role-router/research-blueprint.mjs";
import { buildDocumentMap } from "../core/role-router/document-map.mjs";
import { detectWeakParagraphs, weakParagraphLayer } from "../core/role-router/weak-paragraph-detector.mjs";
import { runExaminerCritique, reconcileReviewAndExaminer, severityToReviewIssue } from "../core/role-router/examiner.mjs";
import {
  CANONICAL_STUDY_METHOD_IDS,
  buildMethodLedgerFromAnalysisRuns,
  lookupLiveMethodStatus,
  resolveCanonicalGeolexConcept,
} from "../core/role-router/method-ledger.mjs";
import { MCP_TOOLS, callMcpTool } from "../scripts/sirag_mcp.mjs";

const REVIEW_ISSUE_SEVERITIES = new Set(["CRITICAL", "MAJOR", "MINOR", "INFO"]);
const REVIEW_ISSUE_STATUSES = new Set(["PASS", "FAIL", "PARTIAL", "BLOCKED", "NOT_RUN", "NOT_APPLICABLE"]);

test("A1/A2/A6: blueprint preserves 5-tier fields, resolves live GeoLex/method registries, and drafts future-tense methodology", () => {
  const bp = createResearchBlueprint({
    title: "خطة تمدد عمراني في كوم أمبو 2015-2025",
    kind: "thesis-proposal",
    locale: "ar",
    data_strategy: "local_only",
    objectives: [
      {
        id: "OBJ-01",
        text: "رصد اتجاهات التمدد العمراني بين 2015 و2025",
        study_design: "تصميم وصفي مقارن",
        methodology: "المنهج الوصفي المقارن",
        method: "descriptive comparative",
        techniques: ["كشف التغير", "الأسلوب الإحصائي الوصفي", "mgwr-gam-backfitting"],
        data_instruments: ["مرئيات Landsat 8", "الاستبيان", "المقابلة"],
        software_tools: ["ArcGIS Pro", "MS Excel"],
        data_source: null,
        period: "2015-2025",
        aoi: "مركز كوم أمبو",
        expected_output: "خريطة تغير زمنية وجدول مساحات",
        validation: "مصفوفة الالتباس وعينة تحقق مستقلة",
      },
    ],
  });

  const row = bp.objective_matrix[0];
  assert.equal(row.method, "descriptive comparative");
  assert.equal(row.study_design, "تصميم وصفي مقارن");
  assert.equal(row.methodology, "المنهج الوصفي المقارن");
  assert.deepEqual(row.techniques, ["كشف التغير", "الأسلوب الإحصائي الوصفي", "mgwr-gam-backfitting"]);
  assert.deepEqual(row.data_instruments, ["مرئيات Landsat 8", "الاستبيان", "المقابلة"]);
  assert.deepEqual(row.software_tools, ["ArcGIS Pro", "MS Excel"]);

  const drafted = draftPlannedMethodologySection(bp);
  assert.equal(drafted.heading, "مناهج وأساليب وأدوات الدراسة");
  assert.equal(drafted.tense, "FUTURE_PLANNED");
  assert.equal(drafted.executed_claimed, false);
  assert.match(drafted.text, /ستعتمد|ومن المتوقع|وستُطبَّق|ومن المقرر/u);
  assert.match(drafted.text, /OBJ-01/u);
  assert.equal(drafted.missing_data_sources.length, 1);
  assert.ok(drafted.method_ledger.every(entry => entry.status === "مخطط"));
  assert.ok(drafted.method_ledger.some(e => e.level === "data_instrument" && e.geolex_concept_id === "sirag:geolex:questionnaire"));
  assert.ok(drafted.method_ledger.some(e => e.level === "data_instrument" && e.geolex_concept_id === "sirag:geolex:interview"));
  assert.ok(drafted.method_ledger.some(e => e.level === "software_tool" && e.canonical_label === "ArcGIS Pro"));

  const mgwrEntry = drafted.method_ledger.find(e => e.user_term === "mgwr-gam-backfitting");
  assert.equal(mgwrEntry?.method_id, "mgwr-gam-backfitting");
  assert.equal(mgwrEntry?.implementation_status, "PYTHON_NODE_VERIFIED");
  assert.equal(mgwrEntry?.evidence_tier, "E3");

  // Without instruments, default heading omits "وأدوات"
  const bpNoInst = createResearchBlueprint({
    title: "دراسة تحليلية نظرية",
    data_strategy: "literature_only",
    objectives: [{ id: "OBJ-01", text: "تحليل الأدبيات", method: "تحليل المضمون", expected_output: "مصفوفة مقارنة" }],
  });
  assert.equal(draftPlannedMethodologySection(bpNoInst).heading, "مناهج وأساليب الدراسة");

  // A6: Non-geographic discipline preserves institutional heading with zero Kom Ombo leakage
  const bpLaw = createResearchBlueprint({
    title: "دراسة مقارنة في القانون الإداري",
    data_strategy: "literature_only",
    objectives: [{ id: "OBJ-01", text: "مقارنة اللوائح التنظيمية", methodology: "المنهج المقارن", techniques: ["تحليل المضمون"], expected_output: "جدول مقارن" }],
  });
  const draftedLaw = draftPlannedMethodologySection(bpLaw, { institutional_heading: "منهجية البحث وخطته", discipline: "law" });
  assert.equal(draftedLaw.heading, "منهجية البحث وخطته");
  assert.ok(!/كوم أمبو|Landsat/iu.test(draftedLaw.text));
});

test("A5: dual handling of 'الأصولي' in geography vs. non-geography disciplines", () => {
  const geo = resolveCanonicalGeolexConcept("المنهج الأصولي", { discipline: "geography" });
  assert.equal(geo.geolex_concept_id, "sirag:geolex:systematic-approach");
  assert.equal(geo.requires_definition, false);

  const nonGeoMissing = resolveCanonicalGeolexConcept("المنهج الأصولي", { discipline: "law" });
  assert.equal(nonGeoMissing.geolex_concept_id, null);
  assert.equal(nonGeoMissing.requires_definition, true);

  const nonGeoDefined = resolveCanonicalGeolexConcept("المنهج الأصولي", {
    discipline: "islamic-studies",
    explicit_definition: "استنباط الأحكام من مصادرها الشرعية المعتمدة.",
  });
  assert.equal(nonGeoDefined.requires_definition, false);

  const doc = "## مناهج الدراسة\nاعتمدت الدراسة على المنهج الأصولي في تحليل النصوص.\n## النتائج\nتباينت الآراء الفقهية حول المسألة.";
  const rGeo = runExaminerCritique(doc, { discipline: "geography" });
  assert.ok(!rGeo.method_reverse_match.suggested_removals_or_qualifications.some(x => x.label === "المنهج الأصولي"));

  const rLaw = runExaminerCritique(doc, { discipline: "law" });
  assert.ok(rLaw.method_reverse_match.suggested_removals_or_qualifications.some(x => x.label === "المنهج الأصولي" && x.requires_definition === true));
});

test("A6/A8: document-map detects diverse AR/EN methodology headings and examiner recovers draft when missing", () => {
  const headings = [
    "## أساليب الدراسة",
    "## إجراءات الدراسة",
    "## أدوات الدراسة",
    "## طرق البحث",
    "## البيانات والمنهج",
    "## المواد والطرق",
    "## Materials and Methods",
    "## Research Design",
  ];
  for (const h of headings) {
    const dm = buildDocumentMap(`${h}\nنص تجريبي يوضح الإجراءات.\n## النتائج\nنتيجة.`);
    assert.equal(dm.paragraphs[0].section, "methodology", `Failed to classify Markdown heading: ${h}`);
  }

  const structured = buildDocumentMap({
    title: "Sample",
    sections: [
      { title: "أساليب وإجراءات الدراسة", paragraphs: ["اعتمدت الدراسة على التحليل المكاني."] },
      { title: "النتائج", paragraphs: ["بلغت المساحة 120 كم²."] },
    ],
  });
  assert.equal(structured.paragraphs[0].section, "methodology");
  assert.equal(structured.paragraphs[1].section, "results");

  // A8: Missing methodology section triggers EX-STRUCT-NO-METHOD + body-grounded suggested_methodology_draft
  const noMethod = runExaminerCritique(
    "## المقدمة\nموضوع البحث.\n## النتائج\nأظهرت مرئيات Landsat 8 وكشف التغير ارتفاع النسبة المئوية بنسبة 14% باستخدام ArcGIS وبيانات التعدادات الرسمية (خريطة 1)."
  );
  assert.ok(noMethod.major_objections.some(o => o.source_finding_id === "EX-STRUCT-NO-METHOD"));
  assert.equal(noMethod.suggested_methodology_draft?.status, "PROPOSED_FROM_BODY_EVIDENCE");
  assert.match(noMethod.suggested_methodology_draft?.text || "", /paragraph:\d+/u);
  assert.ok(noMethod.suggested_methodology_draft?.method_ledger.some(e => e.level === "software_tool"));
  assert.ok(noMethod.suggested_methodology_draft?.method_ledger.some(e => e.level === "data_instrument"));
});

test("A7/A10: weak-paragraph-detector routes methodology boilerplate to WP-07 (L2) and software/sample issues to WP-10 (L3)", () => {
  const res = detectWeakParagraphs([
    { section: "methodology", text: "اعتمدت الدراسة على الأسلوب الإحصائي لتحويل البيانات الرقمية إلى معلومات مبوبة." },
    { section: "methodology", text: "تم تطبيق منهج ArcGIS لتحليل التوسع العمراني في منطقة الدراسة." },
    { section: "methodology", text: "استُخدم الاستبيان والمقابلات ضمن المنهج السلوكي لرصد إدراك السكان للتغيرات العمرانية." },
  ]);

  const wp07 = res.findings.find(f => f.location.locator === "paragraph:0" && f.subtype === "WP-07");
  assert.ok(wp07, "Expected WP-07 for textbook methodology boilerplate");
  assert.equal(weakParagraphLayer("WP-07"), "L2");

  const wp10Software = res.findings.find(f => f.location.locator === "paragraph:1" && f.subtype === "WP-10");
  assert.ok(wp10Software, "Expected WP-10 for software-as-method conflation");
  assert.equal(weakParagraphLayer("WP-10"), "L3");

  const wp10Sample = res.findings.find(f => f.location.locator === "paragraph:2" && f.subtype === "WP-10");
  assert.ok(wp10Sample, "Expected WP-10 for missing questionnaire sample size");
});

test("A3/A4/A7/A9: examiner reverse-match covers ALL §3.1-3.3 rules with strict review-issue records and zero silent deletion", () => {
  // (1) Unsupported methodology claims (Kom Ombo-like descriptive body only)
  const unsupportedCase = [
    "## مناهج وأساليب الدراسة",
    "اعتمدت الدراسة على المنهج السببي التأثيري، والمنهج السلوكي، والمنهج التاريخي، والمنهج التجريبي، وشبه التجريبي، والبنائي، والنظمي، والإيكولوجي، والمختلط، والكيفي.",
    "## النتائج",
    "أظهرت المقارنة الزمنية وكشف التغير لمرئيات Landsat 8 بين 2010 و2020 ارتفاع النسبة المئوية للزحف العمراني ومعدل التغير السنوي، مع التحقق عبر زيارة ميدانية.",
  ].join("\n");

  const r1 = runExaminerCritique(unsupportedCase);
  assert.ok(r1.method_reverse_match, "Expected method_reverse_match summary");
  assert.equal(r1.method_reverse_match.silent_deletion, false);
  assert.ok(r1.method_reverse_match.audit_table_markdown.includes("| البند | الإجراء المقترح |"));

  const remLabels = r1.method_reverse_match.suggested_removals_or_qualifications.map(x => x.label);
  for (const expected of ["السببي", "السلوكي", "التاريخي", "التجريبي", "شبه التجريبي", "البنائي", "النُظمي", "الإيكولوجي", "المختلط", "الكيفي"]) {
    assert.ok(remLabels.some(l => l.includes(expected)), `Expected removal/qualification for ${expected}, got ${remLabels.join(", ")}`);
  }

  // (2) Undocumented body techniques across all §3.3 categories
  const undocumentedCase = [
    "## مناهج وأساليب الدراسة",
    "اعتمدت الدراسة على المنهج الوصفي.",
    "## النتائج",
    "أظهرت المقارنة الزمنية وكشف التغير لمرئيات Landsat 8 بين 2010 و2020 ارتفاع النسبة المئوية ومعدل التغير السنوي، كما رُسمت خريطة 1 ونُفذ تحليل طبقي في ArcGIS واختبار انحدار regression (p = 0.01) ونموذج AHP لملاءمة مكانية، ومراجعة تشريعات وخطط عمرانية، مع التحقق عبر زيارة ميدانية.",
  ].join("\n");

  const report = runExaminerCritique(undocumentedCase);
  const addLabels = report.method_reverse_match.suggested_additions.map(x => x.label);
  for (const expected of ["المقارنة الزمنية", "الإحصائي الوصفي", "الاستشعار عن بُعد", "الميداني", "الكارتوجرافي", "نظم المعلومات الجغرافية", "الاستدلالي", "تحليل المضمون", "النمذجة"]) {
    assert.ok(addLabels.some(l => l.includes(expected)), `Expected addition for ${expected}, got ${addLabels.join(", ")}`);
  }

  // Strict review-issue.schema.json compliance
  for (const issue of [...r1.method_reverse_match.review_issues, ...report.method_reverse_match.review_issues]) {
    assert.ok(issue.issue_id && issue.category === "methodology" && issue.locator);
    assert.ok(REVIEW_ISSUE_SEVERITIES.has(issue.severity), `Bad severity: ${issue.severity}`);
    assert.ok(REVIEW_ISSUE_STATUSES.has(issue.status), `Bad status: ${issue.status}`);
    assert.equal(issue.requires_author_approval, true);
  }

  const expObj = r1.major_objections.find(o => o.source_finding_id === "EX-METH-UNSUPPORTED-CLAIM" && o.quote.includes("التجريبي"));
  assert.equal(expObj?.severity, "BLOCKING");
  assert.equal(expObj?.review_issue_severity, "CRITICAL");
  assert.equal(severityToReviewIssue("BLOCKING"), "CRITICAL");

  // Reconcile R+E keeps canonical families cleanly
  const rec = reconcileReviewAndExaminer({ all_findings: [] }, r1);
  assert.ok(rec.findings.some(f => f.defect_family === "METHOD_UNSUPPORTED_CLAIM"));
  assert.ok(rec.findings.some(f => f.defect_family === "METHOD_UNDOCUMENTED_TECHNIQUE"));
});

test("A11: live 128-method registries, 32 canonical SGD concepts, al-* aliases, analysis-run ledger, and MCP/CLI provenance parity", async () => {
  // Live registries
  const v2Hit = lookupLiveMethodStatus("mgwr-gam-backfitting");
  assert.equal(v2Hit.implementation_status, "PYTHON_NODE_VERIFIED");
  assert.equal(v2Hit.evidence_tier, "E3");
  assert.equal(v2Hit.human_expert_e5_status, "DEFERRED_ROADMAP");

  const baseHit = lookupLiveMethodStatus("buffer");
  assert.equal(baseHit.source_registry, "knowledge/methodologies/plan-method-index.json");

  // Legacy al-* alias disambiguation
  assert.equal(resolveCanonicalGeolexConcept("sirag:geolex:al-behavioural-geography").geolex_concept_id, "sirag:geolex:behavioral-approach");
  assert.equal(resolveCanonicalGeolexConcept("sirag:geolex:al-inductive-method").geolex_concept_id, "sirag:geolex:inductive-deductive-reasoning");
  assert.equal(resolveCanonicalGeolexConcept("sirag:geolex:al-quantitative-methods").geolex_concept_id, "sirag:geolex:quantitative-method");

  // analysis-run -> method_ledger honest status mapping
  const runLedger = buildMethodLedgerFromAnalysisRuns([
    { run_id: "ar-1", method_id: "mgwr-gam-backfitting", label: "الانحدار الجغرافي الموزون", status: "PASS", inputs: ["dem.tif"] },
    { run_id: "ar-2", method_id: "custom-survey", label: "الاستبيان", status: "USER_REPORTED", inputs: ["n=120"] },
    { run_id: "ar-3", method_id: "buffer", label: "حرم مكاني", status: "BLOCKED", inputs: [] },
  ]);
  assert.equal(runLedger[0].status, "مثبت من المواد");
  assert.equal(runLedger[0].implementation_status, "PYTHON_NODE_VERIFIED");
  assert.equal(runLedger[1].status, "أفاد الباحث بتنفيذه");
  assert.equal(runLedger[1].geolex_concept_id, "sirag:geolex:questionnaire");
  assert.equal(runLedger[2].status, "غير كافٍ");

  // MCP + CLI provenance parity
  const tool = MCP_TOOLS.find(t => t.name === "sirag_export_provenance");
  assert.ok(tool.inputSchema.properties.run_spec.properties.method_ledger);

  const bare = await callMcpTool("sirag_export_provenance", { run_spec: { run_id: "r0", method: "descriptive", inputs: ["a"], outputs: ["b"] } });
  assert.equal(bare.w3c_prov.method_ledger, undefined);

  const mcpOut = await callMcpTool("sirag_export_provenance", {
    run_spec: { run_id: "r1", method: "mgwr-gam-backfitting", inputs: ["dem.tif"], outputs: ["map"], method_ledger: runLedger },
  });
  assert.equal(mcpOut.w3c_prov.method_ledger.length, 3);
  assert.equal(mcpOut.ro_crate.method_ledger.length, 3);

  const cliRaw = execFileSync(
    process.execPath,
    ["scripts/sirag_cli.mjs", "sirag_export_provenance", "--json", JSON.stringify({ run_spec: { run_id: "r1", method: "mgwr-gam-backfitting", inputs: ["dem.tif"], outputs: ["map"], method_ledger: runLedger } }), "--raw"],
    { encoding: "utf8" }
  );
  const cliOut = JSON.parse(cliRaw);
  const cliResult = cliOut.result || cliOut;
  assert.deepEqual(cliResult.ro_crate.method_ledger, mcpOut.ro_crate.method_ledger);

  // ALL 32 canonical SGD/GeoLex study-method/instrument concepts exist across 23,261 concepts
  const lines = fs.readFileSync("knowledge/geolex/concepts.jsonl", "utf8").trim().split("\n");
  assert.equal(lines.length, 23261);
  const ids = new Set(lines.map(l => JSON.parse(l).concept_id));
  assert.equal(CANONICAL_STUDY_METHOD_IDS.length, 32);
  for (const id of CANONICAL_STUDY_METHOD_IDS) {
    assert.ok(ids.has(id), `Missing canonical SGD concept: ${id}`);
  }

  // Verify 3 explicit canonical alias edges in relations.json
  const rel = JSON.parse(fs.readFileSync("knowledge/geolex/relations.json", "utf8"));
  assert.ok(rel.edges.some(e => e.from === "sirag:geolex:al-behavioural-geography" && e.to === "sirag:geolex:behavioral-approach"));
  assert.ok(rel.edges.some(e => e.from === "sirag:geolex:al-inductive-method" && e.to === "sirag:geolex:inductive-deductive-reasoning"));
  assert.ok(rel.edges.some(e => e.from === "sirag:geolex:al-quantitative-methods" && e.to === "sirag:geolex:quantitative-method"));
});

test("Track D gap closures: live base status (buffer=NATIVE_FIXTURE_TESTED), R+E non-collapse, Research A2/A4, WP-10 multi-defect, and Mix<->Advisory bridge", async () => {
  const { draftExecutedMethodologySection, approveResearchBlueprint, createResearchBlueprint, handOffBlueprintToResearch } = await import("../core/role-router/research-blueprint.mjs");
  const { lookupLiveMethodStatus, importMethodReviewIssuesToSession } = await import("../core/role-router/method-ledger.mjs");
  const { buildDocumentMap, runMultiLayerReview } = await import("../core/role-router/document-map.mjs");
  const { runExaminerCritique, reconcileReviewAndExaminer } = await import("../core/role-router/examiner.mjs");
  const { detectWeakParagraphs } = await import("../core/role-router/weak-paragraph-detector.mjs");
  const { startSession, recordIssue } = await import("../core/role-router/advisory-session.mjs");

  // 1) Critical bug fix: base 101 methods report real implementation_status (NOT always PARTIAL_COMPOSITION)
  assert.equal(lookupLiveMethodStatus("buffer").implementation_status, "NATIVE_FIXTURE_TESTED");
  assert.equal(lookupLiveMethodStatus("mgwr-gam-backfitting").implementation_status, "PYTHON_NODE_VERIFIED");

  // 2) Research executed methodology section (A2/A3): verified vs user-reported vs unexecuted kept strictly separate
  const bp = createResearchBlueprint({
    title: "تغير الغطاء الأرضي في كوم أمبو",
    kind: "paper",
    locale: "ar",
    objectives: [{ text: "قياس المساحات العمرانية", study_design: "دراسة حالة", methodology: "المنهج الوصفي المقارن", techniques: ["كشف التغير"], data_instruments: ["مرئيات Landsat 8"], software_tools: ["QGIS"] }],
  });
  const approved = approveResearchBlueprint(bp, { approved_by: "researcher" });
  const handoff = handOffBlueprintToResearch(approved);
  assert.ok(Array.isArray(handoff.objective_matrix) && handoff.objective_matrix.length === 1);
  assert.ok(Array.isArray(handoff.planned_method_ledger) && handoff.planned_method_ledger.length >= 1);

  const executed = draftExecutedMethodologySection(bp, [
    { run_id: "run-cd-1", method_id: "buffer", label: "كشف التغير", status: "PASS", inputs: ["Landsat_2015.tif", "Landsat_2025.tif"] },
    { run_id: "run-blk-2", method_id: "mgwr-gam-backfitting", label: "الانحدار الجغرافي الموزون", status: "BLOCKED", inputs: [] },
  ]);
  assert.equal(executed.tense, "PAST_EXECUTED_VERIFIED");
  assert.equal(executed.verified_count, 1);
  assert.equal(executed.unexecuted_count, 1);
  assert.ok(executed.text.includes("run-cd-1") && executed.text.includes("خارج المنهج المنفَّذ"));

  // 3) Critical R+E bug fix + A4 inferential stats: multiple EX-METH-* objections in one paragraph must NOT collapse!
  const komOmbo = [
    "# أساليب البحث",
    "اعتمدت الدراسة على المنهج السببي التأثيري والمنهج السلوكي والمنهج البنائي والإحصاء الاستدلالي والمنهج الإقليمي، كما طُبق أسلوب ArcGIS واستبيان ميداني.",
    "# النتائج",
    "بلغت النسب المئوية للزحف العمراني 14.3% في 2010–2020 وفق مرئيات Landsat 8 وكشف التغير ومقارنة زمنية وزيارة ميدانية.",
  ].join("\n");
  const rOut = runMultiLayerReview(komOmbo);
  const eOut = runExaminerCritique(komOmbo);
  const recon = reconcileReviewAndExaminer(rOut, eOut);
  const methRecon = recon.findings.filter(f => f.defect_family === "METHOD_UNSUPPORTED_CLAIM" || f.defect_family === "METHOD_UNDOCUMENTED_TECHNIQUE");
  assert.ok(methRecon.length >= 5, `Expected >=5 distinct reconciled method findings (zero collapse), got ${methRecon.length}`);
  assert.ok(eOut.method_reverse_match.suggested_removals_or_qualifications.some(x => x.label.includes("الاستدلالي")), "A4: unsupported inferential statistics must be flagged");

  // 4) WP-10 simultaneous multi-defect detection (software-as-method + missing survey sample size in SAME paragraph)
  const dm = buildDocumentMap({ sections: [{ role: "methods", title: "أساليب البحث", paragraphs: ["اعتمدت الدراسة على منهج ArcGIS واستبيان ميداني دون تحديد العدد."] }] });
  assert.equal(dm.paragraphs[0].section, "methodology");
  const wp10 = detectWeakParagraphs(dm.paragraphs).findings.filter(f => f.subtype === "WP-10");
  assert.equal(wp10.length, 2, `Expected both software-as-method AND missing sample size WP-10 flags, got ${wp10.length}`);

  // 5) Mix (science) <-> Advisory Session (methodology) zero-silent-deletion bridge
  const sess = startSession({
    id: "meth-bridge-1",
    contract: { task_id: "t-meth", allowed_actions: ["read", "analyze"], forbidden_actions: [], network_policy: "DENY", data_policy: "LOCAL_ONLY" },
    mode: "review-only",
    dialogue_mode: "mix",
    categories: ["science", "methodology"],
    entry: "manuscript",
    document: { id: "doc1", sha256: "a".repeat(64) },
  });
  const bridged = importMethodReviewIssuesToSession(sess, eOut.method_reverse_match.review_issues, recordIssue);
  assert.equal(bridged.silent_deletion, false);
  assert.ok(bridged.imported_count >= 5);

  // 6) GeoLex summary.json parity (23,261) + lookup.py canonical alias disambiguation
  const summary = JSON.parse(fs.readFileSync("knowledge/geolex/summary.json", "utf8"));
  assert.equal(summary.sqlite_index.concepts_indexed, 23261);
  const pyOut = execFileSync(
    "python",
    ["-c", "import json; from scripts.geolex.lookup import lookup_geolex; print(json.dumps(lookup_geolex('behavioural geography', include_context=True), ensure_ascii=False))"],
    { encoding: "utf8", env: { ...process.env, PYTHONUTF8: "1", PYTHONIOENCODING: "utf-8" } }
  );
  const lookupRes = JSON.parse(pyOut);
  const aliasRec = lookupRes.results.find(r => r.concept_id === "sirag:geolex:al-behavioural-geography");
  assert.equal(aliasRec?.canonical_preferred_id, "sirag:geolex:behavioral-approach");
});

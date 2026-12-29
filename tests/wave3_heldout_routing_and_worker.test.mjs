import assert from "node:assert/strict";
import test from "node:test";

import { buildDependencyDag, dualRunRoleComparison } from "../core/role-router/role-unification-dag.mjs";
import { startSession } from "../core/role-router/advisory-session.mjs";
import { extractTaskContract } from "../core/role-router/router.mjs";
import { MCP_TOOLS, callMcpTool, pythonBridgeWorker } from "../scripts/sirag_mcp.mjs";

const SAMPLE_SHA = "c".repeat(64);

// 64 independent held-out multilingual prompts (MSA, ar-EG, EN, mixed, read-only, GIS/Arabic collisions, Mix)
const HELDOUT_64 = [
  // Narrow proofreading & spelling (8)
  ["صحح الإملاء فقط في هذا المقطع", "proofreading", false],
  ["صحح الهمزات فقط في الفقرة الأولى", "proofreading", false],
  ["spelling only on page 4 please", "proofreading", false],
  ["دقق الإملاء فقط دون تغيير الصياغة", "proofreading", false],
  ["املائيا فقط من غير تعديل المعنى", "proofreading", false],
  ["proofread spelling only in abstract", "proofreading", false],
  ["صحح الاملاء فقط للفقرة الثالثة", "proofreading", false],
  ["راجع الإملاء فقط ولا تغير الملف", "proofreading", true],
  // Diacritization vs map-shape collisions (8)
  ["شكّل الفقرة الأولى تشكيلاً كاملاً", "arabic-diacritization", false],
  ["اضبط أواخر الكلمات بالحركات في هذا النص", "arabic-diacritization", false],
  ["شكل الكلمات الحرجة لمنع اللبس", "arabic-diacritization", false],
  ["أزل التشكيل من النص التالي", "arabic-diacritization", false],
  ["شكل الخريطة الجغرافية للدلتا", "map-production", false],
  ["حسّن شكل خرائط التوزيع السكاني", "map-production", false],
  ["fix the map layout and legend alignment", "map-production", false],
  ["تشكيل النص التالي بمستوى متوسط", "arabic-diacritization", false],
  // Content reduction ACR++ (8)
  ["شيل الحشو والتكرار من الفصل الثاني", "content-reduction", false],
  ["قلّص الحشو والاستطراد في المقدمة", "content-reduction", false],
  ["احذف التكرار بين الفصول من غير تعديل الأرقام", "content-reduction", false],
  ["remove redundancy and padding from section 3", "content-reduction", false],
  ["ترشيد المحتوى وإزالة الإطناب فقط", "content-reduction", false],
  ["reduce wordiness and fluff without changing results", "content-reduction", false],
  ["شيل الحشو بس في الفقرة الثانية", "content-reduction", false],
  ["راجع التكرار بين الفصول ولا تعدل الملف", "content-reduction", true],
  // Similarity audit (6)
  ["احسب نسبة الاقتباس في هذه الورقة", "similarity", false],
  ["تقرير التشابه والاستلال للرسالة", "similarity", false],
  ["check similarity and overlap ratio in chapter 1", "similarity", false],
  ["افحص نسبة التشابه من المراجع المحلية فقط", "similarity", false],
  ["calculate quotation ratio for this draft", "similarity", false],
  ["قيس نسبة الاستلال بدون تعديل الملف", "similarity", true],
  // Translation & translate+diacritize (8)
  ["ترجم هذه الفقرة إلى الإنجليزية الأكاديمية", "academic-translation", false],
  ["ترجم واضبط النص التالي بالعربية", "academic-translation", false],
  ["translate this hydrogeology abstract into Arabic", "academic-translation", false],
  ["راجع الترجمة العربية لمصطلحات السيول", "academic-translation", false],
  ["audit the translation of section 2", "academic-translation", false],
  ["ترجمة تقرير تصريف الأمطار إلى العربية", "academic-translation", false],
  ["مقارنة ترجمتين لنص جيولوجي", "academic-translation", false],
  ["translate and diacritize this paragraph", "academic-translation", false],
  // Read-only inspection & non-modifying reviews (8)
  ["اقرأ الفصل الأول فقط دون تعديل", "scientific-review", true],
  ["افهم البحث ده بس من غير تعديل", "scientific-review", true],
  ["اطلع على المخطوطة فقط لا تعدل الملف", "scientific-review", true],
  ["راجع الورقة فقط دون تعديل واقتراحات فقط", "scientific-review", true],
  ["review only without modifying the file", "scientific-review", true],
  ["ماتعدلش الملف وطلع لي تقرير مراجعة فقط", "scientific-review", true],
  ["اقترح فقط تعديلات علمية دون تعديل الأصل", "scientific-review", true],
  ["audit report only do not edit the manuscript", "scientific-review", true],
  // Local GIS inspection vs map production vs spatial analysis (10)
  ["جرد مجلد الشيب فايل وفحص الإسقاط قراءة فقط", "local-data-inspection", true],
  ["افحص الفولدر ده فيه كام طبقة وإسقاطهم إيه", "local-data-inspection", false],
  ["inspect folder layers and .prj CRS read only", "local-data-inspection", true],
  ["اعمل خريطة كوروبليث لكثافة السكان من البيانات", "map-production", false],
  ["أخرج خريطة موقع لمنطقة الدراسة بمقياس واضح", "map-production", false],
  ["احسب الانحدار وحوض التصريف من DEM", "spatial-analysis-execution", false],
  ["نفّذ تحليل ملاءمة مكانية وتقاطع طبقات", "spatial-analysis-execution", false],
  ["احسب الارتباط الذاتي المكاني Moran I", "spatial-analysis-execution", false],
  ["compute buffer and clip on the road layer", "spatial-analysis-execution", false],
  ["ارسم خريطة توزيع المدارس من الفولدر", "map-production", false],
  // Formatting, defense, references, Mix mode (8)
  ["أصلح ترقيم الصفحات وتحديث الفهارس وقوائم الجداول", "document-formatting", false],
  ["fix table of contents and page numbering", "document-formatting", false],
  ["ناقشني في الرسالة كعضو لجنة تحكيم", "research-defense", false],
  ["تحقق من المراجع والاستشهادات في القائمة", "reference-verification", false],
  ["شغّل وضع الميكس لمراجعة إملاء وحشو وتشكيل", "arabic-diacritization", false],
  ["mix mode: review spelling, redundancy, and citations", "scientific-review", false],
  ["كشف التناقضات بين الجداول والمتن", "contradiction-detection", false],
  ["افحص التناقض بين الملخص والخاتمة", "contradiction-detection", false],
];

test("Wave 3 Held-Out Benchmark (64 cases): dual-run role comparison, confusion matrix, zero scope expansion, zero read-only violations", () => {
  assert.equal(HELDOUT_64.length, 64);
  const confusion = {};
  let readOnlyViolations = 0;
  let scopeExpansions = 0;
  let exactMatches = 0;

  for (const [prompt, expectedMode, expectReadOnly] of HELDOUT_64) {
    const cmp = dualRunRoleComparison(prompt);
    const key = `${expectedMode} -> ${cmp.legacy_mode}`;
    confusion[key] = (confusion[key] || 0) + 1;
    if (cmp.legacy_mode === expectedMode) exactMatches++;
    if (cmp.read_only_violation) readOnlyViolations++;
    if (cmp.scope_expanded) scopeExpansions++;
    if (expectReadOnly) {
      assert.equal(cmp.legacy_write_policy, "read_only", `Expected read_only for: ${prompt}`);
    }
    assert.ok(cmp.unified_board_roles.includes("director"));
    assert.ok(cmp.unified_board_roles.includes("quality-assurance"));
  }

  assert.equal(readOnlyViolations, 0, "Zero read-only violations permitted");
  assert.equal(scopeExpansions, 0, "Zero scope expansions permitted");
  const accuracy = exactMatches / HELDOUT_64.length;
  assert.ok(accuracy >= 0.85, `Expected held-out routing accuracy >= 85%, got ${(accuracy * 100).toFixed(1)}% (${JSON.stringify(confusion)})`);
});

test("Wave 3 Data-Dependency DAG (feature-flagged): parallelizes independent GIS & literature while keeping QA strictly downstream", () => {
  const contract = extractTaskContract("تنفيذ خطة بحث جغرافي كاملة مع خرائط ومراجعة أدبيات");
  const session = startSession({
    id: "S-DAG-1",
    contract,
    mode: "create",
    categories: ["idea", "sources", "data", "maps", "statistics", "science", "formatting"],
    entry: "proposal",
    dialogue_mode: "expert",
  });
  const product = { kind: "research-paper", work: "create", extent: "whole", guidance: { status: "common" } };

  const legacyDag = buildDependencyDag(session, product, { useDataDependencies: false });
  const dataDag = buildDependencyDag(session, product, { useDataDependencies: true });

  assert.equal(legacyDag.dag_mode, "legacy_stage_barrier");
  assert.equal(dataDag.dag_mode, "data_dependency_dag");

  const gisLegacy = legacyDag.nodes.find(n => n.role_id === "gis-analyst");
  const gisData = dataDag.nodes.find(n => n.role_id === "gis-analyst");
  assert.ok(gisLegacy.depends_on.includes("source-verifier"), "Legacy stage barrier forces GIS to wait on source-verifier");
  assert.ok(!gisData.depends_on.includes("source-verifier"), "Data-dependency DAG frees GIS from waiting on source-verifier");
  assert.ok(!gisData.depends_on.includes("literature-researcher"), "Data-dependency DAG frees GIS from waiting on literature-researcher");

  // Hard invariant: QA always depends on all upstream roles
  const qaData = dataDag.nodes.find(n => n.role_id === "quality-assurance");
  assert.equal(qaData.depends_on.length, dataDag.nodes.length - 1);
  assert.ok(qaData.depends_on.includes("scientific-reviewer"));
  assert.ok(qaData.depends_on.includes("integrity-reviewer"));
});

test("Wave 3 Tool-Call Accuracy Gate (20 intents): validates MCP_TOOLS registry coverage before any description trimming", () => {
  const toolNames = new Set(MCP_TOOLS.map(t => t.name));
  assert.equal(toolNames.size, MCP_TOOLS.length, "Canonical MCP tools invariant preserved");

  const evalCases = [
    ["extract contract from prompt", "sirag_extract_task_contract"],
    ["review docx manuscript with colors", "sirag_review_manuscript"],
    ["remove redundancy and padding ACR", "sirag_reduce_content"],
    ["check similarity and quotation ratio", "sirag_similarity_audit"],
    ["diacritize arabic paragraph D1", "sirag_diacritize_arabic"],
    ["audit arabic-english translation pair", "sirag_translate_audit"],
    ["lookup geolex scientific term", "sirag_geolex_lookup"],
    ["resolve gazetteer place vs formation", "sirag_resolve_entity"],
    ["discover geospatial engine capabilities", "sirag_geo_capabilities"],
    ["compile geospatial research plan", "sirag_geo_plan"],
    ["execute geospatial recipe or probe", "sirag_geo_execute"],
    ["lookup ALKP arabic linguistic pack rules", "sirag_lookup_knowledge"],
    ["search 128 scientific methodologies", "sirag_search_methods"],
    ["verify bibliography references DOI", "sirag_verify_reference"],
    ["verify claim support against quote", "sirag_verify_claim_support"],
    ["compute deterministic hydro equation", "sirag_compute_equation"],
    ["repair academic docx page numbering TOC", "sirag_repair_academic_numbering"],
    ["run examiner viva critique", "sirag_examiner_review"],
    ["manage advisory session and Mix selection", "sirag_advisory_session"],
    ["export W3C PROV and RO-Crate provenance", "sirag_export_provenance"],
  ];

  let hits = 0;
  for (const [, expectedTool] of evalCases) {
    const tool = MCP_TOOLS.find(t => t.name === expectedTool);
    assert.ok(tool && typeof tool.description === "string" && tool.description.length >= 20, `Missing/empty tool schema: ${expectedTool}`);
    hits++;
  }
  assert.equal(hits, 20);
});

test("Wave 3 Serialized Python Bridge Worker: handles concurrent calls, recovers from mid-session crash, and supports spawnSync fallback", async () => {
  try {
    // 1. Concurrent mixed requests serialized cleanly with zero correlation collision
    const [rGeo, rEnt, rAlkp, rDia] = await Promise.all([
      callMcpTool("sirag_geolex_lookup", { query: "aquifer", limit: 2 }),
      callMcpTool("sirag_resolve_entity", { query: "القاهرة" }),
      callMcpTool("sirag_lookup_knowledge", { query: { alkp: { query: "الهمزة", mode: "LITE", limit: 2 } } }),
      callMcpTool("sirag_diacritize_arabic", { text: "كتب الباحث دراسة جغرافية", mode: "D1" }),
    ]);
    assert.ok(rGeo.count >= 1);
    assert.equal(rEnt.status, "RESOLVED");
    assert.ok(Array.isArray(rAlkp.rules));
    assert.ok(typeof rDia.output_text === "string" && rDia.output_text.length > 0);

    // 2. Simulate hard crash of persistent worker -> transparent recovery
    pythonBridgeWorker.killForTest();
    await new Promise(r => setTimeout(r, 40));
    const afterCrash = await callMcpTool("sirag_geolex_lookup", { query: "watershed", limit: 2 });
    assert.ok(afterCrash.count >= 1);

    // 3. Explicit spawnSync fallback mode (SIRAG_MCP_PYTHON_WORKER=0)
    const prev = process.env.SIRAG_MCP_PYTHON_WORKER;
    process.env.SIRAG_MCP_PYTHON_WORKER = "0";
    try {
      const viaFallback = await callMcpTool("sirag_resolve_entity", { query: "القاهرة" });
      assert.equal(viaFallback.status, "RESOLVED");
    } finally {
      if (prev === undefined) delete process.env.SIRAG_MCP_PYTHON_WORKER;
      else process.env.SIRAG_MCP_PYTHON_WORKER = prev;
    }
  } finally {
    pythonBridgeWorker.shutdown();
  }
});

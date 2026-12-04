import test from "node:test";
import assert from "node:assert/strict";
import { classifyNaturalIntent } from "../../core/role-router/router.mjs";
import {
  startSession,
  setSessionCharter,
  getSessionCharter,
  recordDelegatedAssumption,
  checkDelegatedStopGate
} from "../../core/role-router/advisory-session.mjs";
import { callMcpTool } from "../../scripts/sirag_mcp.mjs";

const BASE_CONTRACT = {
  task_id: "p12-behav",
  allowed_actions: ["read", "analyze", "draft"],
  forbidden_actions: [],
  network_policy: "DENY",
  data_policy: "LOCAL_ONLY"
};

test("Phase 12 T5.1.6: 20 behavioral scenarios (10 R + 10 P/D) enforce charter, Delegated stop gates, <=2 questions, and scope lock", async () => {
  const scenarios = [
    // 10 R-side scenarios
    { id: "BEH-R01", prompt: "راجع الفصل الثاني لغويًا دون المساس بالأصل", locale: "ar", expectRole: "R", expectQuestionsMax: 2 },
    { id: "BEH-R02", prompt: "صحح الهمزات فقط في الفقرة الأولى", locale: "ar-EG", expectRole: "R", expectAutonomy: "Quick" },
    { id: "BEH-R03", prompt: "Review weak paragraphs and logic leaps in chapter 3", locale: "en", expectRole: "R", expectMode: "scientific-review" },
    { id: "BEH-R04", prompt: "Verify DOIs via Crossref without fabricating missing references", locale: "en", expectRole: "R", expectMode: "reference-verification" },
    { id: "BEH-R05", prompt: "Check p-values and GRIM consistency across table 2", locale: "en", expectRole: "R", expectMode: "statistical-review" },
    { id: "BEH-R06", prompt: "ناقشني في الرسالة كعضو لجنة تحكيم", locale: "ar", expectRole: "E", expectMode: "research-defense" },
    { id: "BEH-R07", prompt: "Audit this existing QGIS map PDF for CRS and MAUP errors", locale: "en", expectRole: "R", expectGri: "REVIEW_EXISTING" },
    { id: "BEH-R08", prompt: "قارنلي بين الجملتين دول من ناحية الدقة العلمية", locale: "ar-EG", expectRole: "A", expectMode: "academic-editing" },
    { id: "BEH-R09", prompt: "اتأكدلي إن الأرقام في الملخص مطابقة للجدول الخامس", locale: "ar-EG", expectRole: "R", expectMode: "contradiction-detection" },
    { id: "BEH-R10", prompt: "راجع الـ track changes مع الحفاظ على SHA-256", locale: "ar-en", expectRole: "R", expectMode: "proofreading" },
    // 10 P/D-side scenarios
    { id: "BEH-P01", prompt: "اعمل خريطة موقع لمنطقة الدراسة من ملف الحدود في الفولدر", locale: "ar", expectRole: "D", expectGri: "MAP_ONLY" },
    { id: "BEH-P02", prompt: "Join census Excel to GeoPackage and map population density", locale: "en", expectRole: "D", expectGri: "MAP_FROM_DATA" },
    { id: "BEH-P03", prompt: "Compute slope and drainage catchments on DEM without generating maps", locale: "en", expectRole: "D", expectGri: "ANALYSIS_ONLY" },
    { id: "BEH-P04", prompt: "حلل بياناتي المكانية وطلع الخرائط على QGIS", locale: "ar-EG", expectRole: "D", expectGri: "ANALYSIS_AND_MAPS" },
    { id: "BEH-P05", prompt: "Build a seasonal NDVI map atlas across 4 years", locale: "en", expectRole: "D", expectGri: "ATLAS" },
    { id: "BEH-P06", prompt: "اشرح لي خطوات تحليل السيول في ArcMap فقط دون تشغيل", locale: "ar", expectRole: "A", expectGri: "GUIDE_ONLY" },
    { id: "BEH-P07", prompt: "ساعدني في خطة بحث ماجستير حول الجزر الحرارية", locale: "ar", expectRole: "P", expectGri: "RESEARCH_PLAN" },
    { id: "BEH-P08", prompt: "Execute approved full research plan end to end with execution guide", locale: "en", expectRole: "P", expectGri: "RESEARCH_EXECUTION" },
    { id: "BEH-P09", prompt: "كمّل باجتهادك في تصميم البحث مع تسجيل الافتراضات", locale: "ar-EG", expectRole: "P", expectAutonomy: "Delegated" },
    { id: "BEH-P10", prompt: "لدي مشروع طالب على شهرين ونريد فتح سجل متابعة للجولات", locale: "ar", expectRole: "S", expectMode: "research-assistant" }
  ];

  let passed = 0;
  for (const sc of scenarios) {
    const res = classifyNaturalIntent(sc.prompt, { locale: sc.locale });
    assert.ok(res.max_clarifying_questions <= 2);
    const okRole = res.primary_role === sc.expectRole || res.roles.includes(sc.expectRole);
    const okMode = !sc.expectMode || res.mode === sc.expectMode;
    const okGri = !sc.expectGri || res.gri_intent === sc.expectGri;
    const okAuto = !sc.expectAutonomy || res.autonomy === sc.expectAutonomy;
    if (okRole && okMode && okGri && okAuto) passed++;
  }
  assert.ok(passed / scenarios.length >= 0.90, `Expected >=90% scenario pass rate, got ${passed}/${scenarios.length}`);

  // Test SessionCharter creation, Delegated assumption logging, stop gates, and MCP handler
  let sess = startSession({ id: "behav-charter", contract: BASE_CONTRACT, mode: "create", entry: "idea", categories: ["idea", "data"], locations: ["data/raw"] });
  sess = setSessionCharter(sess, {
    allowed_read_dirs: ["data/raw"],
    allowed_write_dirs: ["output/"],
    network_mode: "OFF",
    write_mode: "NEW_COPY_ONLY",
    autonomy_mode: "Delegated",
    max_download_mb: 25
  });
  const ch = getSessionCharter(sess);
  assert.match(ch.charter.charter_sha256, /^[a-f0-9]{64}$/);

  sess = recordDelegatedAssumption(sess, { assumption: "Equal-area metric CRS EPSG:32636 used for basin area", rationale: "AOI lies cleanly inside UTM 36N" });
  assert.equal(getSessionCharter(sess).assumptions.length, 1);

  const safeProceed = checkDelegatedStopGate(sess, { target_dir: "data/raw/basin.shp" });
  assert.equal(safeProceed.status, "PROCEED_WITH_ASSUMPTIONS_LOGGED");

  const halted = checkDelegatedStopGate(sess, { unclear_license: true, requires_network: true, target_dir: "secret/private.docx" });
  assert.equal(halted.status, "STOP_GATE_TRIGGERED");
  assert.equal(halted.requires_user_decision, true);
  assert.ok(halted.reasons.includes("unclear_license") && halted.reasons.includes("network_disallowed") && halted.reasons.includes("outside_charter_dir"));

  // MCP round-trip
  const mcpSet = await callMcpTool("sirag_session_charter", {
    action: "set",
    session_state: sess,
    payload: { network_mode: "METADATA_ONLY", autonomy_mode: "Guided", allowed_read_dirs: ["data/raw"] }
  });
  assert.equal(mcpSet.charter.network_mode, "METADATA_ONLY");
});

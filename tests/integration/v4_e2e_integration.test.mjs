import { existsSync, readdirSync } from "node:fs";
import path from "node:path";
import test from "node:test";
import assert from "node:assert/strict";
import { classifyNaturalIntent, routing } from "../../core/role-router/router.mjs";
import { queryAcademicAndGeoKnowledge } from "../../core/knowledge-router/lookup.mjs";
import { auditAcademicText } from "../../scripts/academic_rigor.mjs";
import { callMcpTool, MCP_TOOLS } from "../../scripts/sirag_mcp.mjs";

const skillDirs = readdirSync(path.join(process.cwd(), "skills"), { withFileTypes: true }).filter(
  (d) => d.isDirectory() && existsSync(path.join(process.cwd(), "skills", d.name, "SKILL.md"))
);

test("P6/G5/H5 Router keeps 61 skills and lazily matches colloquial, MSA & English DP/Geoscience queries (H-A23)", () => {
  assert.equal(skillDirs.length, 61);
  assert.equal(Object.keys(routing).length, 32);

  const egMed = classifyNaturalIntent("عايز أحلل خريطة توزيع المستشفيات والوفيات في المحافظات", { locale: "ar-EG" });
  assert.ok(egMed.matched_domain_packs?.includes("DP-01"));
  assert.equal(egMed.lazy_domain_loading, true);

  const egTrans = classifyNaturalIntent("حلل الزحمة والطرق والمطارات في مصر", { locale: "ar-EG" });
  assert.ok(egTrans.matched_domain_packs?.includes("DP-10"));

  const geoStruct = classifyNaturalIntent("قياس strike و dip للصدوع والفوالق واستخراج المعالم الخطية", { locale: "ar" });
  assert.ok(geoStruct.matched_geoscience_tracks?.includes("G-03"));
  assert.ok(geoStruct.matched_geoscience_tracks?.includes("G-14"));

  // Lazy lookup loads only the requested DP-05 pack without bulk-loading all 10 packs
  const lookup = queryAcademicAndGeoKnowledge({
    query_id: "V4-LAZY-01",
    language: "ar",
    rhetorical_function: "reporting_results",
    section: "results",
    claim_form: "observation",
    evidence_state: "VERIFIED_ANALYSIS",
    permitted_source_ids: ["GRB-05"],
    domain_pack: "DP-05",
    geology_track: "G-13",
  });
  assert.equal(lookup.lazy_loaded_pack_id, "DP-05");
  assert.equal(lookup.domain_pack_guidance.primary_domain, "marine_coastal_geography");
  assert.equal(lookup.geoscience_track_guidance.track_id, "G-13");
});

test("Academic rigor rejects environmental determinism (H-A22) and ecological fallacy (H-A03)", () => {
  const res = auditAcademicText({
    genre: "thesis-chapter",
    title: "اختبار قيود المنهجية الجغرافية",
    sections: [
      { id: "s1", heading: "مقدمة", role: "introduction", body: "دراسة مقارنة حديثة للتباين المكاني دون تعميم." },
      { id: "s2", heading: "تحليل", role: "analysis", body: "تزعم بعض الكتابات أن المناخ هو السبب الحتمي لتخلف الإقليم مع مغالطة بيئية في تعميم الأحياء." },
      { id: "s3", heading: "خاتمة", role: "conclusion", body: "تلتزم النتائج بحدود البيانات المتاحة." }
    ]
  });
  const codes = new Set(res.issues.map((i) => i.code));
  assert.ok(codes.has("H-A22_ENVIRONMENTAL_DETERMINISM"));
  assert.ok(codes.has("H-A03_ECOLOGICAL_FALLACY"));
});

test("MCP server exposes 44 tools including V4 GeoLex, Entity Resolver, Equations, Domain QA, TaskContract, Provenance, P14 ACR/Similarity & P16 SGME", async () => {
  assert.ok(MCP_TOOLS.length >= 45);
  assert.equal(new Set(MCP_TOOLS.map(t => t.name)).size, MCP_TOOLS.length);

  const g = await callMcpTool("sirag_geolex_lookup", { query: "الاستبانة المكانية", limit: 3 });
  assert.ok(g.count >= 1);

  const dp = await callMcpTool("sirag_geolex_lookup", { sub_action: "domain_pack", domain_pack: "DP-01" });
  assert.equal(dp.lazy_loaded, true);
  assert.equal(dp.domain_pack.pack_id, "DP-01");

  const ent = await callMcpTool("sirag_resolve_entity", { query: "Esna Shale", text_context: "Paleocene stratigraphy" });
  assert.equal(ent.status, "RESOLVED");
  assert.equal(ent.registry, "geoscience_entities");
  assert.equal(ent.g_a04_registry_separated, true);

  const eq = await callMcpTool("sirag_compute_equation", {
    equation_id: "smr-standardized-mortality",
    variables: { observed_cases: 5, expected_cases: 2 },
  });
  assert.equal(eq.value, 2.5);
  assert.ok(eq.warning.includes("H-A02"));

  const qa = await callMcpTool("sirag_domain_qa", { mode: "circular_mean", angles_deg: [359, 1] });
  assert.ok(qa.circular_mean_deg < 0.001);
});

/**
 * Phase 10 fixture evaluator for sentence-level screening (G1 & G2).
 * Runs current unmodified deterministic Arabic grammar/orthography rules and geospatial lookup
 * against the strictly frozen 300-item geographic held-out corpus and 20-scenario GIS visual/method suite.
 * Never edits holdout-corpus.jsonl. Outputs observed metrics to reports/KNOWLEDGE_GATE_METRICS.json.
 */

import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { detectRhetoricAndSyntaxAlerts } from "../scripts/academic_rigor.mjs";
import { queryAcademicAndGeoKnowledge } from "../core/knowledge-router/lookup.mjs";
import { detectWeakParagraphs } from "../core/role-router/weak-paragraph-detector.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function screeningMetrics(tp, fp, fn, tn) {
  const rate = (num, den) => den ? Number((num / den).toFixed(4)) : null;
  return {
    tp, fp, fn, tn,
    precision: rate(tp, tp + fp),
    recall: rate(tp, tp + fn),
    f0_5: rate(1.25 * tp, 1.25 * tp + fp + 0.25 * fn),
    false_alarm_rate: rate(fp, fp + tn)
  };
}

export function runKnowledgeGateEvaluation({ writeReport = false } = {}) {
  const holdoutPath = path.join(ROOT, "knowledge/arabic-academic/evaluation/holdout-corpus.jsonl");
  const manifestPath = path.join(ROOT, "knowledge/arabic-academic/evaluation/holdout-manifest.json");
  const holdoutRaw = readFileSync(holdoutPath, "utf8").replaceAll("\r\n", "\n");
  const holdoutSha = createHash("sha256").update(holdoutRaw, "utf8").digest("hex");
  const manifest = JSON.parse(readFileSync(manifestPath, "utf8"));
  if (holdoutSha !== manifest.sha256) {
    throw new Error(`Frozen holdout integrity failure: expected ${manifest.sha256}, got ${holdoutSha}`);
  }

  const rows = holdoutRaw.split(/\r?\n/u).filter(l => l.trim()).map(l => JSON.parse(l));

  // Batch run Python arabic_proofread.py via inline JSON check for spelling rules on the same holdout items
  const pyBin = process.env.SIRAG_PYTHON || (process.platform === "win32" ? "python" : "python3");
  const pyCheck = spawnSync(
    pyBin,
    ["-B", "-X", "utf8", "-c",
      "import sys,json; sys.path.insert(0,'scripts'); from arabic_proofread import detect; " +
      "items=json.load(sys.stdin); print(json.dumps([detect(x['text'],['spelling','grammar'])['issues'] for x in items], ensure_ascii=False))"],
    { cwd: ROOT, input: JSON.stringify(rows), encoding: "utf8", maxBuffer: 20 * 1024 * 1024 }
  );
  if (pyCheck.status !== 0) {
    throw new Error(`Python arabic_proofread failed: ${pyCheck.error?.message || pyCheck.stderr || pyCheck.signal || pyCheck.status}`);
  }
  const pyFindingsPerRow = JSON.parse(pyCheck.stdout);
  if (!Array.isArray(pyFindingsPerRow) || pyFindingsPerRow.length !== rows.length || !pyFindingsPerRow.every(Array.isArray)) {
    throw new Error("Python result must contain one array of findings for each frozen input sentence");
  }

  const l1Errors = rows.filter(r => r.gold_label === "CONFIRMED_ERROR");
  const validControls = rows.filter(r => ["VALID_CORRECT", "PERMISSIBLE_VARIANT", "VALID_COUNTEREXAMPLE", "VALID_PROTECTED"].includes(r.gold_label));
  const sciItems = rows.filter(r => r.gold_label === "SCIENTIFIC_REVIEW");

  let tpL1 = 0, fnL1 = 0;
  let fpL1 = 0, tnL1 = 0;
  let protectedViolations = 0;
  let sciFlagged = 0;

  const ruleStats = {}; // rule_id -> { tp, fp }
  const demotedRules = [];
  const sampleFailures = [];
  const byGoldCategory = new Map();

  for (let i = 0; i < rows.length; i++) {
    const item = rows[i];
    const jsAlerts = detectRhetoricAndSyntaxAlerts(item.text);
    const wpOut = detectWeakParagraphs([{ locator: `hld:${i}`, section: "results", text: item.text }]);
    const pyFindings = pyFindingsPerRow[i];

    const l1Js = jsAlerts.filter(a => a.category === "grammar" || a.category === "spelling");
    const l1Py = pyFindings.filter(f => f.category === "spelling" || f.category === "grammar");
    const detectedL1Codes = [...new Set([...l1Js.map(a => a.code), ...l1Py.map(f => f.rule_id || f.code || "PY_SPELL")])];
    const anyL1Hit = detectedL1Codes.length > 0;
    const anySciHit = jsAlerts.some(a => a.category === "scientific" || a.classification === "SCIENTIFIC_REVIEW")
      || wpOut.findings.some(finding => finding.layer === "L3");

    if (item.gold_label !== "SCIENTIFIC_REVIEW") {
      const group = byGoldCategory.get(item.gold_category) ?? { tp: 0, fp: 0, fn: 0, tn: 0 };
      const confirmed = item.gold_label === "CONFIRMED_ERROR";
      const outcome = confirmed ? (anyL1Hit ? "tp" : "fn") : (anyL1Hit ? "fp" : "tn");
      group[outcome]++;
      byGoldCategory.set(item.gold_category, group);
    }

    if (item.gold_label === "CONFIRMED_ERROR") {
      if (anyL1Hit) {
        tpL1++;
        for (const c of detectedL1Codes) {
          ruleStats[c] = ruleStats[c] || { tp: 0, fp: 0 };
          ruleStats[c].tp++;
        }
      } else {
        fnL1++;
        if (sampleFailures.length < 15) sampleFailures.push({ id: item.holdout_id, kind: "L1_MISSED", text: item.text, reason: item.reason });
      }
    } else if (["VALID_CORRECT", "PERMISSIBLE_VARIANT", "VALID_COUNTEREXAMPLE", "VALID_PROTECTED"].includes(item.gold_label)) {
      if (anyL1Hit) {
        fpL1++;
        if (item.gold_label === "VALID_PROTECTED") protectedViolations++;
        for (const c of detectedL1Codes) {
          ruleStats[c] = ruleStats[c] || { tp: 0, fp: 0 };
          ruleStats[c].fp++;
        }
        if (sampleFailures.length < 20) sampleFailures.push({ id: item.holdout_id, kind: "FALSE_ALARM_VALID", codes: detectedL1Codes, text: item.text });
      } else {
        tnL1++;
      }
    } else if (item.gold_label === "SCIENTIFIC_REVIEW") {
      if (anySciHit) sciFlagged++;
    }
  }

  for (const [code, st] of Object.entries(ruleStats)) {
    const total = st.tp + st.fp;
    const prec = total > 0 ? st.tp / total : 1;
    if (prec < 0.95) demotedRules.push({ code, tp: st.tp, fp: st.fp, precision: Number(prec.toFixed(4)), action: "FLAG_FOR_REFINEMENT" });
  }

  // Evaluate 20-scenario geospatial map & method lookup accuracy
  const geoScenarios = [
    { id: "G-01", q: { geospatial_task: "choropleth", visual_data_type: "polygon-with-rates" }, expectMap: "MAP-02", expectCrsSub: "Equal-area" },
    { id: "G-02", q: { geospatial_task: "proportional", visual_data_type: "point-or-centroid-counts" }, expectMap: "MAP-03", expectCrsSub: "Equal-area" },
    { id: "G-03", q: { geospatial_task: "hotspot", visual_data_type: "spatial-stat-significance", method_id: "getis_ord_gi_star" }, expectMap: "MAP-06", expectMethod: "Detecting local high/low" },
    { id: "G-04", q: { geospatial_task: "kde", visual_data_type: "event-points", method_id: "kde" }, expectMap: "MAP-07", expectMethod: "Continuous point-event" },
    { id: "G-05", q: { geospatial_task: "land", visual_data_type: "categorical-raster-or-polygon" }, expectMap: "MAP-09" },
    { id: "G-06", q: { geospatial_task: "elevation", visual_data_type: "continuous-elevation-raster" }, expectMap: "MAP-10" },
    { id: "G-07", q: { geospatial_task: "watershed", visual_data_type: "hydro-dem-vector", method_id: "d8_catchment" }, expectMap: "MAP-12" },
    { id: "G-08", q: { geospatial_task: "interpolation", visual_data_type: "station-measurements", method_id: "kriging" }, expectMap: "MAP-13" },
    { id: "G-09", q: { geospatial_task: "service", visual_data_type: "road-network-impedance", method_id: "nearest_school" }, expectMap: "MAP-15" },
    { id: "G-10", q: { geospatial_task: "thermal", visual_data_type: "thermal-rs-product" }, expectMap: "MAP-17" },
    { id: "G-11", q: { geospatial_task: "temporal", visual_data_type: "temporal-series" }, expectMap: "CHART-01" },
    { id: "G-12", q: { geospatial_task: "regression", visual_data_type: "bivariate-continuous" }, expectMap: "CHART-02" },
    { id: "G-13", q: { geospatial_task: "grouped", visual_data_type: "grouped-continuous" }, expectMap: "CHART-03" },
    { id: "G-14", q: { geospatial_task: "validation", visual_data_type: "validation-matrix" }, expectMap: "CHART-05" },
    { id: "G-15", q: { geospatial_task: "climograph", visual_data_type: "monthly-precip-temp" }, expectMap: "CHART-07" },
    { id: "G-16", q: { geospatial_task: "sensitivity", visual_data_type: "mca-sensitivity" }, expectMap: "CHART-10" },
    { id: "G-17", q: { geospatial_task: "buffer", method_id: "buffer" }, expectMethod: "Fixed planar" },
    { id: "G-18", q: { geospatial_task: "moran", method_id: "moran_i" }, expectMethod: "Global spatial autocorrelation" },
    { id: "G-19", q: { geospatial_task: "susceptibility", method_id: "landslide_susceptibility" }, expectMethod: "Relative spatial terrain" },
    { id: "G-20", q: { geospatial_task: "erosion", method_id: "rusle" }, expectMethod: "Relative sheet/rill" },
  ];

  let geoPass = 0;
  for (const gs of geoScenarios) {
    const res = queryAcademicAndGeoKnowledge({ query_id: gs.id, language: "ar", rhetorical_function: "describe-spatial-pattern", section: "results", claim_form: "spatial-reading", evidence_state: "reviewed", permitted_source_scope: ["GRB-06"], ...gs.q });
    const g = res.geospatial;
    const mapOk = !gs.expectMap || (g?.visual_candidates?.some(v => v.type_id === gs.expectMap));
    const methOk = !gs.expectMethod || (g?.method_guidance?.use_for?.includes(gs.expectMethod));
    const palOk = g?.recommended_palette?.colorblind_safe === true && g?.recommended_palette?.kind !== "anti_pattern";
    if (mapOk && methOk && palOk) geoPass++;
  }

  const l1 = screeningMetrics(tpL1, fpL1, fnL1, tnL1);
  const sciDetectionRate = sciItems.length > 0 ? sciFlagged / sciItems.length : 0;
  const geoSelectionAccuracy = geoPass / geoScenarios.length;

  const metrics = {
    version: "v4.1-phase10-gate",
    holdout_sha256: holdoutSha,
    total_holdout_items: rows.length,
    l1_error_total: l1Errors.length,
    l1_true_positives: tpL1,
    l1_false_negatives: fnL1,
    valid_controls_total: validControls.length,
    l1_false_positives: fpL1,
    l1_true_negatives: tnL1,
    protected_span_violations: protectedViolations,
    l1_precision: l1.precision,
    l1_recall: l1.recall,
    l1_f0_5: l1.f0_5,
    l1_by_gold_category: Object.fromEntries([...byGoldCategory].map(([category, m]) =>
      [category, screeningMetrics(m.tp, m.fp, m.fn, m.tn)])),
    valid_false_alarm_rate: l1.false_alarm_rate,
    scientific_caution_total: sciItems.length,
    scientific_caution_rule_hits: sciFlagged,
    scientific_caution_rule_rate: Number(sciDetectionRate.toFixed(4)),
    geospatial_scenarios_total: geoScenarios.length,
    geospatial_selection_passed: geoPass,
    geospatial_selection_accuracy: Number(geoSelectionAccuracy.toFixed(4)),
    demoted_rules: demotedRules,
    gate_g1_g2_thresholds: {
      l1_precision_target: 0.95,
      valid_false_alarm_max: 0.05,
      protected_span_violations_max: 0,
      geospatial_selection_target: 0.90,
      l1_precision_passed: tpL1 > 0 && tpL1 / (tpL1 + fpL1) >= 0.95,
      false_alarm_passed: validControls.length > 0 && fpL1 / validControls.length <= 0.05,
      protected_spans_passed: protectedViolations === 0,
      geospatial_passed: geoSelectionAccuracy >= 0.90
    },
    sample_failures: sampleFailures,
    honest_disclosure: "L1 scores classify whole sentences by any language alert. Exact edit spans, semantic adequacy and independent language review are unmeasured. L3 counts scientific caution flags."
  };

  if (writeReport) {
    writeFileSync(path.join(ROOT, "reports/KNOWLEDGE_GATE_METRICS.json"), JSON.stringify(metrics, null, 2) + "\n", "utf8");
  }
  return metrics;
}

if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url))) {
  console.log(JSON.stringify(runKnowledgeGateEvaluation({ writeReport: true }), null, 2));
}

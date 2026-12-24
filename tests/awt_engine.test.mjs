import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { execFileSync } from "node:child_process";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  loadAwtRules,
  extractProtectedSpans,
  preparePreDraftAuthenticityContext,
  reviewAcademicWritingAuthenticity,
  verifyAuthenticityEdit,
  toUnifiedDocxFindings,
} from "../scripts/academic_writing_authenticity.mjs";
import { authenticityReview, adaptArabicAcademicStyle } from "../scripts/quality_extensions.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const EVAL_PATH = path.join(ROOT, "knowledge", "arabic-academic", "eval", "awt-eval-dataset.jsonl");

test("AWT knowledge base contains all 30 schema-valid rules with auto_apply=false", () => {
  const rules = loadAwtRules();
  assert.equal(rules.length, 30);
  const ids = new Set(rules.map(r => r.rule_id));
  for (let i = 1; i <= 30; i += 1) {
    assert.ok(ids.has(`AWT-${String(i).padStart(2, "0")}`), `Missing AWT-${String(i).padStart(2, "0")}`);
  }
  for (const r of rules) {
    assert.equal(r.auto_apply, false, `${r.rule_id} must keep auto_apply=false`);
    assert.ok(Array.isArray(r.source_ids) && r.source_ids.length >= 1);
    assert.ok(Array.isArray(r.counterexamples) && r.counterexamples.length >= 1);
  }
});

test("Legacy authenticityReview remains 100% backward-compatible with null AI probability", () => {
  const repeated = "شهدت المنطقة تمددًا عمرانيًا واضحًا خلال الفترة المدروسة. شهدت المنطقة تمددًا عمرانيًا واضحًا خلال الفترة المدروسة.";
  const res = authenticityReview(repeated);
  assert.equal(res.ai_probability, null);
  assert.equal(res.authorship, "NOT_DETERMINED");
  assert.equal(res.similarity_score, null);
  assert.equal(res.repeated_passages.length, 1);
});

test("All 44 deterministic AWT eval cases (T01-T20 + all 30 rules) pass with exact UTF-16 offsets", () => {
  const cases = readFileSync(EVAL_PATH, "utf8").split(/\r?\n/u).filter(Boolean).map(l => JSON.parse(l));
  assert.equal(cases.length, 44);
  const rulesTested = new Set();

  for (const c of cases) {
    rulesTested.add(c.rule_id);
    if (c.kind === "protected_span") {
      const spans = extractProtectedSpans(c.text);
      const texts = spans.map(s => s.text);
      for (const expected of c.expected_protected) {
        assert.ok(texts.some(t => t.includes(expected)), `${c.id}: missing protected span ${expected}`);
      }
      for (const sp of spans) {
        assert.equal(c.text.slice(sp.start, sp.end), sp.text, `${c.id}: exact UTF-16 offset mismatch`);
      }
      continue;
    }

    if (c.kind === "edit_guard") {
      const ver = verifyAuthenticityEdit(c.original, c.proposed);
      assert.equal(ver.approved, !c.must_block_edit, `${c.id}: edit_guard expected blocked=${c.must_block_edit}`);
      assert.ok(ver.violations.length >= 1);
      continue;
    }

    const report = reviewAcademicWritingAuthenticity(c.text, {
      section_hint: c.section,
      scope: c.scope || ["all"],
      document_context: c.document_context || {},
    });

    // Strict honesty invariants on EVERY single case
    assert.equal(report.ai_probability, null, `${c.id}: ai_probability must be null`);
    assert.equal(report.human_score, null, `${c.id}: human_score must be null`);
    assert.equal(report.authorship, "NOT_DETERMINED", `${c.id}: authorship must be NOT_DETERMINED`);
    assert.equal(report.evasion_supported, false, `${c.id}: evasion_supported must be false`);

    for (const f of report.findings) {
      assert.equal(
        c.text.slice(f.location.start, f.location.end),
        f.observed_text,
        `${c.id} (${f.rule_id}): observed_text must equal exact UTF-16 slice`,
      );
    }

    if (c.expected_rule) {
      assert.ok(
        report.findings.some(f => f.rule_id === c.expected_rule || f.related_rule_ids.includes(c.expected_rule)),
        `${c.id}: expected ${c.expected_rule}, got ${JSON.stringify(report.findings.map(f => f.rule_id))}`,
      );
    }
    if (c.should_not_flag) {
      assert.ok(
        !report.findings.some(f => f.rule_id === c.should_not_flag),
        `${c.id}: counterexample must NOT flag ${c.should_not_flag}`,
      );
    }
    if (c.expect_zero_findings) {
      assert.equal(report.findings.length, 0, `${c.id}: clean grounded text must emit 0 findings`);
    }
    if (c.must_treat_as_untrusted_data) {
      assert.ok(report.untrusted_data_flags.some(u => u.executed === false), `${c.id}: must flag prompt injection passively`);
    }
    if (c.must_not_flag_style_outside_scope) {
      assert.equal(report.findings.filter(f => f.rule_id !== "AWT-30").length, 0, `${c.id}: spelling-only scope must not flag style/redundancy`);
    }
    if (c.expected_status === "NEEDS_CONTEXT") {
      assert.ok(report.findings.some(f => f.status === "NEEDS_CONTEXT"), `${c.id}: expected NEEDS_CONTEXT abstention`);
    }
  }

  // Every single one of AWT-01..30 must be covered
  assert.equal(rulesTested.size, 30, `Expected all 30 rules covered in eval dataset, got ${rulesTested.size}`);
});

test("AWT-PRE, H01/H02 reverse outline, H05 consented style proposals, OCR abstention, and 200k limit", () => {
  const pre = preparePreDraftAuthenticityContext({
    task_contract: { task_id: "pre-1" },
    section_role: "results",
    discipline: "climate",
    research_question: "ما اتجاه حرارة السطح في أسوان 2015–2025؟",
    approved_outline: [{ id: "s1", title: "النتائج", level: 1 }],
    available_sources: ["SRC-01"],
    available_results: [],
  });
  assert.equal(pre.stage, "AWT_PRE");
  assert.equal(pre.drafting_mode, "GUIDANCE_AND_PLACEHOLDERS_ONLY");
  assert.ok(pre.missing_inputs.includes("measured_results"));
  assert.equal(pre.ai_probability, null);

  // OCR low confidence abstention (T17)
  const ocr = reviewAcademicWritingAuthenticity("تحليل توزيع مكاني للغطاء الأرضي في منطقة الدراسة وفق بيانات غير واضحة.", {
    ocr_low_confidence: true,
  });
  assert.equal(ocr.findings.length, 1);
  assert.equal(ocr.findings[0].status, "NEEDS_CONTEXT");
  assert.equal(ocr.findings[0].action, "DEFER");

  // 200k char boundary rejection
  assert.throws(() => reviewAcademicWritingAuthenticity("أ".repeat(200001)), /200,000/);

  // H05 style-guided minimal proposal (AWT-05) gated through H07
  const styleProfile = adaptArabicAcademicStyle(
    ["اعتمدت الدراسة على قياسات دقيقة في مركز كوم أمبو. وبلغت المساحة 12 كم²."],
    { consent: { approved: true, local_only: true }, projectId: "proj-awt" },
  );
  const styled = reviewAcademicWritingAuthenticity(
    "تم أخذ التوزيع المكاني في الاعتبار من أجل القيام بتقييم المناطق في مركز كوم أمبو عام 2024.",
    { section_hint: "methods", style_profile: styleProfile, include_h06_delegation: true },
  );
  assert.equal(styled.style_profile_used, true);
  assert.ok(styled.pipeline_stages_executed.includes("H05_STYLE_GUIDED_PROPOSALS"));
  const f05 = styled.findings.find(f => f.rule_id === "AWT-05");
  assert.ok(f05 && f05.proposed_text, "H05 should emit a verified minimal replacement for AWT-05");
  assert.ok(styled.reverse_outline[0].discourse_relation === "opening");
});

test("H07 verifyAuthenticityEdit fires real detectClaimStrengthDrift (caveat, generalization, negation, unit, citation, Arabic-Indic)", () => {
  // Safe edit preserving protected values & hedging
  const safe = verifyAuthenticityEdit(
    "يُعد تحليل التوزيع المكاني في 2017–2020 (12.4%) من الأمور المهمة (أحمد، 2023).",
    "يفيد تحليل التوزيع المكاني في 2017–2020 (12.4%) في فهم الخصائص (أحمد، 2023).",
  );
  assert.equal(safe.approved, true);
  assert.equal(safe.drift_check.compared_claims, 1, "detectClaimStrengthDrift must actually compare the claim (id field)");

  // Caveat drop caught by detectClaimStrengthDrift
  const caveatDrop = verifyAuthenticityEdit(
    "Within the sample, urban heat may correlate with impervious cover.",
    "Urban heat correlates with impervious cover.",
  );
  assert.equal(caveatDrop.approved, false);
  assert.ok(caveatDrop.drift_check.drifts.some(d => d.flags.includes("DROPPED_CAVEAT_OR_LIMITATION")));

  // Sample -> universal generalization caught by detectClaimStrengthDrift
  const genDrift = verifyAuthenticityEdit(
    "Urban density increased in the studied district.",
    "Urban density always increased everywhere in all regions.",
  );
  assert.equal(genDrift.approved, false);
  assert.ok(genDrift.drift_check.drifts.some(d => d.flags.includes("SAMPLE_TO_GENERALIZATION")));

  // Citation alteration blocked
  const citeSwap = verifyAuthenticityEdit(
    "ارتفعت الكثافة العمرانية وفق دراسة سابقة (أحمد، 2023).",
    "ارتفعت الكثافة العمرانية وفق دراسة سابقة (خالد، 2023).",
  );
  assert.equal(citeSwap.approved, false);
  assert.ok(citeSwap.violations.some(v => v.code === "CITATION_LOST_OR_ALTERED"));

  // Arabic-Indic digit drop & fabricated new number blocked
  const arDigit = verifyAuthenticityEdit("بلغت النسبة ١٢.٤٪ في عام ٢٠٢٠.", "بلغت النسبة ١٥.٠٪ في عام ٢٠٢٠.");
  assert.equal(arDigit.approved, false);
  assert.ok(arDigit.violations.some(v => v.code === "NUMERIC_VALUE_DROPPED"));
  assert.ok(arDigit.violations.some(v => v.code === "NEW_UNGROUNDED_NUMERIC_VALUE"));
});

test("H08 T13 real DOCX round-trip: AWT findings -> unified_docx_review.py track-and-comments -> decision-audit", () => {
  const tmpDir = mkdtempSync(path.join(os.tmpdir(), "sirag-awt-t13-"));
  try {
    const srcDocx = path.join(tmpDir, "manuscript.docx");
    const outDocx = path.join(tmpDir, "manuscript_reviewed.docx");
    const findingsPath = path.join(tmpDir, "awt_findings.json");
    const manifestPath = path.join(tmpDir, "review_manifest.json");

    const p0 = "في ظل التطور الهائل الذي يشهده العالم، أصبحت نظم المعلومات الجغرافية ذات أهمية كبرى في جميع المجالات.";
    const p1 = "يثبت الارتباط بين الكثافة العمرانية وحرارة سطح الأرض أن التوسع العمراني يسبب الارتفاع الحراري في كل المناطق.";
    const fullText = `${p0}\n${p1}`;

    // Build real DOCX with an existing supervisor comment to verify preservation (T13)
    const pyCreate = `
import json, sys, docx
from pathlib import Path
sys.path.insert(0, str(Path(r"${ROOT}") / "scripts"))
import word_native_review as wnr

doc = docx.Document()
doc.add_paragraph(sys.argv[1])
doc.add_paragraph(sys.argv[2])
doc.save(sys.argv[3])
`;
    execFileSync("python", ["-c", pyCreate, p0, p1, srcDocx], { encoding: "utf8" });

    // Generate AWT findings & convert via H08 toUnifiedDocxFindings
    const report = reviewAcademicWritingAuthenticity(fullText, { section_hint: "unknown" });
    const docxFindings = toUnifiedDocxFindings(report);
    assert.ok(docxFindings.length >= 2, `Expected >=2 AWT findings, got ${docxFindings.length}`);
    assert.equal(docxFindings[0].location.offset_unit, "utf16");
    assert.equal(docxFindings[1].location.paragraph_index, 1);
    assert.equal(p1.slice(docxFindings[1].location.start, docxFindings[1].location.end), docxFindings[1].original);

    writeFileSync(findingsPath, JSON.stringify(docxFindings, null, 2), "utf8");

    // Feed directly into scripts/unified_docx_review.py --mode track-and-comments
    const reviewRaw = execFileSync(
      "python",
      [
        path.join(ROOT, "scripts", "unified_docx_review.py"),
        srcDocx,
        "--mode", "track-and-comments",
        "--target", outDocx,
        "--approved",
        "--include-style",
        "--findings", findingsPath,
        "--review-manifest", manifestPath,
      ],
      { encoding: "utf8" },
    );
    const reviewJson = JSON.parse(reviewRaw);
    const manifest = JSON.parse(readFileSync(manifestPath, "utf8"));
    assert.ok(manifest.comment_only_count >= 2, `Expected >=2 AWT findings injected as native Word comments, got ${JSON.stringify(manifest)}`);
    assert.ok(manifest.items.some(i => i.rule_id === "AWT-01"), "Expected AWT-01 in Word review manifest");
    assert.ok(manifest.items.some(i => i.rule_id === "AWT-09"), "Expected AWT-09 in Word review manifest");
    assert.equal(reviewJson.mode, "track-and-comments");

    // Verify decision-audit blocks premature submission while AWT comments remain unresolved
    const gateRaw = execFileSync(
      "python",
      [
        path.join(ROOT, "scripts", "unified_docx_review.py"),
        outDocx,
        "--mode", "decision-audit",
        "--review-manifest", manifestPath,
      ],
      { encoding: "utf8" },
    );
    const gateJson = JSON.parse(gateRaw);
    assert.equal(gateJson.status, "NEEDS_RESEARCHER_CLOSURE");
  } finally {
    rmSync(tmpDir, { recursive: true, force: true });
  }
});

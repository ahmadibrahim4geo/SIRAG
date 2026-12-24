/**
 * Multi-Layer Document Map & Review Orchestrator (SIRAG V4.1 Phase 13 / T5.2.1 & T5.2.4).
 * Builds structural paragraph/heading/table/figure/citation index, executes L1-L5 checks,
 * limits review rounds to <=10 findings, and computes verified post-edit deltas.
 */

import { createHash } from "node:crypto";
import { detectRhetoricAndSyntaxAlerts } from "../../scripts/academic_rigor.mjs";
import { checkTermConsistency } from "../../scripts/multilingual.mjs";
import { detectRepetitionAndCliches } from "../knowledge-router/adaptive-profile.mjs";
import { detectWeakParagraphs, weakParagraphLayer } from "./weak-paragraph-detector.mjs";

function classifySectionHeading(rawHeading) {
  const low = String(rawHeading || "")
    .replace(/[\u064b-\u065f\u0670]/gu, "")
    .replace(/[أإآ]/gu, "ا")
    .toLowerCase();
  if (/مقدمة|intro/u.test(low)) return "introduction";
  if (/ادبيات|دراسات\s*سابقة|دراسات|literature/u.test(low)) return "literature";
  if (/منهج|مناهج|المواد\s+والطرق|اساليب\s+(?:الدراسة|البحث)|الاساليب\s+الاحصائية|اجراءات\s+(?:الدراسة|البحث|العمل\s+الميداني)|الطريقة\s+والاجراءات|ادوات\s+(?:الدراسة|البحث|جمع\s+البيانات)|طرق\s+البحث|البيانات\s+و(?:المنهج|طرق\s+التحليل)|study\s+design|research\s+design|materials?\s+and\s+methods?|methods?\s+and\s+materials?|methodology|method/u.test(low)) return "methodology";
  if (/نتائج|result/u.test(low)) return "results";
  if (/مناقشة|discuss/u.test(low)) return "discussion";
  if (/خاتمة|توصيات|conclu/u.test(low)) return "conclusion";
  if (/مراجع|reference/u.test(low)) return "references";
  return null;
}

/**
 * Build an immutable document map with SHA-256 and stable `paragraph:N` locators.
 */
export function buildDocumentMap(rawOrDoc) {
  let rawText = "";
  let paragraphs = [];
  let title = null;
  let objectives = [];

  if (typeof rawOrDoc === "string") {
    rawText = rawOrDoc;
    const chunks = rawOrDoc.split(/\r?\n/u);
    let currentSection = "body";
    chunks.forEach((line, idx) => {
      const trimmed = line.trim();
      if (!trimmed) return;
      if (/^#{1,4}\s+/u.test(trimmed)) {
        const h = trimmed.replace(/^#{1,4}\s+/u, "");
        if (!title) title = h;
        const classified = classifySectionHeading(h);
        if (classified) currentSection = classified;
      }
      paragraphs.push({
        locator: `paragraph:${paragraphs.length}`,
        line_index: idx,
        section: currentSection,
        text: trimmed,
        is_heading: /^#{1,4}\s+/u.test(trimmed),
        direction: /[\u0600-\u06FF]/u.test(trimmed) ? "rtl" : "ltr"
      });
    });
  } else if (rawOrDoc && typeof rawOrDoc === "object") {
    title = rawOrDoc.title || null;
    objectives = Array.isArray(rawOrDoc.objectives) ? rawOrDoc.objectives : [];
    const secs = Array.isArray(rawOrDoc.sections) ? rawOrDoc.sections : [];
    for (const sec of secs) {
      const sName = classifySectionHeading(sec.role) || sec.role || classifySectionHeading(sec.title) || sec.title || "section";
      const sParas = Array.isArray(sec.paragraphs) ? sec.paragraphs : [sec.text || ""];
      for (const p of sParas) {
        if (typeof p === "string" && p.trim()) {
          paragraphs.push({
            locator: `paragraph:${paragraphs.length}`,
            section: sName,
            text: p.trim(),
            is_heading: false,
            direction: /[\u0600-\u06FF]/u.test(p) ? "rtl" : "ltr"
          });
        }
      }
    }
    rawText = paragraphs.map(p => p.text).join("\n");
  } else {
    throw new Error("String or structured document object required");
  }

  const documentSha256 = createHash("sha256").update(rawText, "utf8").digest("hex");
  const tables = paragraphs.filter(p => /(?:جدول|table)\s*\d+/iu.test(p.text)).map(p => p.locator);
  const figures = paragraphs.filter(p => /(?:شكل|خريطة|fig(?:ure)?|map)\s*\d+/iu.test(p.text)).map(p => p.locator);
  const headings = paragraphs.filter(p => p.is_heading).map(p => ({ locator: p.locator, text: p.text, section: p.section }));

  return {
    document_sha256: documentSha256,
    title,
    objectives,
    paragraph_count: paragraphs.length,
    headings,
    table_mentions: tables,
    figure_mentions: figures,
    paragraphs
  };
}

/**
 * Run integrated L1-L5 review across document map and slice batched findings (<=10 per round).
 */
export function runMultiLayerReview(input, { layers = ["L1", "L2", "L3", "L4", "L5"], preferred_terms = {}, round = 1, max_per_round = 10, citation_results = null, numeric_results = null } = {}) {
  const docMap = buildDocumentMap(input);
  const findings = [];

  for (const p of docMap.paragraphs) {
    if (p.is_heading) continue;
    // L1 & partial L2/L3 regex rules
    if (layers.includes("L1") || layers.includes("L2") || layers.includes("L3")) {
      const alerts = detectRhetoricAndSyntaxAlerts(p.text);
      for (const a of alerts) {
        const layer = a.category === "grammar" || a.category === "spelling" || a.category === "punctuation" ? "L1" : (a.classification === "SCIENTIFIC_REVIEW" ? "L3" : "L2");
        if (!layers.includes(layer)) continue;
        findings.push({
          id: `${layer}-${p.locator}-${a.code}`,
          layer,
          category: a.classification || a.category,
          subtype: a.code,
          location: { document_sha256: docMap.document_sha256, locator: p.locator, section: p.section },
          quote: p.text.slice(0, 120),
          severity: layer === "L1" ? "MAJOR" : "MINOR",
          confidence: a.confidence === "high" ? "HIGH" : "MEDIUM",
          basis: layer === "L1" ? "FACT_CHECKED" : "STYLE_PREFERENCE",
          rule: a.rule_reference || a.code,
          proposal: {
            type: a.proposed_edits ? "PROPOSED_SPAN_EDIT" : "STYLE_OPTION",
            text: a.suggestion,
            edits: a.proposed_edits || null,
            requires_author_input: false
          },
          auto_apply: false,
          status: "OPEN",
          round
        });
      }
    }

    // L1 N14 Term Consistency per paragraph/document
    if (layers.includes("L1") || layers.includes("L3")) {
      const tRes = checkTermConsistency(p.text, preferred_terms);
      for (const ti of tRes.issues) {
        const layer = ti.classification === "SCIENTIFIC_REVIEW" ? "L3" : "L1";
        if (!layers.includes(layer)) continue;
        findings.push({
          id: `L1-TERM-${p.locator}-${ti.issue_id}`,
          layer,
          category: ti.classification,
          subtype: ti.issue_id,
          location: { document_sha256: docMap.document_sha256, locator: p.locator, section: p.section },
          quote: p.text.slice(0, 120),
          severity: "MINOR",
          confidence: "HIGH",
          basis: ti.classification === "SCIENTIFIC_REVIEW" ? "METHOD_JUDGMENT" : "STYLE_PREFERENCE",
          proposal: { type: "TERM_CHECK", text: ti.reason, requires_author_input: false },
          auto_apply: false,
          status: "OPEN",
          round
        });
      }
    }
  }

  // L2 Document-level Repetition & Anti-cliche scan (§15.3)
  let repetitionReport = { status: "NOT_RUN", alerts: [] };
  if (layers.includes("L2")) {
    repetitionReport = detectRepetitionAndCliches(docMap.paragraphs.map(p => p.text));
    for (const ra of repetitionReport.alerts) {
      findings.push({
        id: `L2-${ra.code}-${ra.opener || "rhythm"}`,
        layer: "L2",
        category: "STYLE_SUGGESTION",
        subtype: ra.code,
        location: { document_sha256: docMap.document_sha256, locator: ra.paragraph_indices ? `paragraph:${ra.paragraph_indices[0]}` : "document", section: "global" },
        quote: ra.opener || "Sentence rhythm uniformity",
        severity: "MINOR",
        confidence: "MEDIUM",
        basis: "STYLE_PREFERENCE",
        proposal: { type: "STYLE_VARIATION", text: ra.suggestion, requires_author_input: false },
        auto_apply: false,
        status: "OPEN",
        round
      });
    }
  }

  // L3 Weak Paragraphs WP-01..WP-10
  let wpResult = { paragraph_health_map: [], findings: [] };
  if (layers.includes("L2") || layers.includes("L3")) {
    wpResult = detectWeakParagraphs(docMap.paragraphs.filter(p => !p.is_heading), { objectives: docMap.objectives });
    for (const wf of wpResult.findings) {
      if (!layers.includes(wf.layer)) continue;
      findings.push({ ...wf, round, location: { ...wf.location, document_sha256: docMap.document_sha256 } });
    }
    wpResult.paragraph_health_map = wpResult.paragraph_health_map.flatMap(entry => {
      const flags = entry.flags.filter(flag => layers.includes(weakParagraphLayer(flag)));
      return flags.length ? [{ ...entry, flags, flag_count: flags.length }] : [];
    });
  }

  // L4 Structural alignment check (Introduction <-> Objectives <-> Methods <-> Results <-> Conclusion)
  if (layers.includes("L4") && docMap.paragraphs.length >= 3) {
    const presentSections = new Set(docMap.paragraphs.map(p => p.section));
    if (presentSections.has("results") && !presentSections.has("methodology")) {
      findings.push({
        id: "L4-MISSING-METHODOLOGY",
        layer: "L4",
        category: "STRUCTURE",
        subtype: "MISSING_METHOD_SECTION",
        location: { document_sha256: docMap.document_sha256, locator: "document", section: "global" },
        quote: docMap.title || docMap.paragraphs[0].text.slice(0, 80),
        severity: "MAJOR",
        confidence: "HIGH",
        basis: "METHOD_JUDGMENT",
        proposal: { type: "QUESTION_TO_AUTHOR", text: "تظهر نتائج دون قسم منهجية واضح؛ أين توثق المصادر والخطوات؟", requires_author_input: true },
        auto_apply: false,
        status: "OPEN",
        round
      });
    }
  }

  // L5 Citations & deterministic Numeric integration if supplied
  if (layers.includes("L5") && Array.isArray(citation_results)) {
    for (const cr of citation_results) {
      if (["MISMATCH", "NOT_FOUND", "RETRACTED", "EXPRESSION_OF_CONCERN"].some(st => String(cr.status).startsWith(st))) {
        findings.push({
          id: `L5-CIT-${cr.ref_id || "ref"}`,
          layer: "L5",
          category: "CITATION",
          subtype: cr.status,
          location: { document_sha256: docMap.document_sha256, locator: cr.locator || "references", section: "references" },
          quote: String(cr.title || cr.raw || "").slice(0, 120),
          severity: cr.status === "RETRACTED" ? "BLOCKING" : "MAJOR",
          confidence: "HIGH",
          basis: "FACT_CHECKED",
          proposal: { type: "QUESTION_TO_AUTHOR", text: cr.note || "تحقق من بيانات المرجع مع المؤلف.", requires_author_input: true },
          auto_apply: false,
          status: "OPEN",
          round
        });
      }
    }
  }
  if (layers.includes("L3") && Array.isArray(numeric_results)) {
    for (const nr of numeric_results) {
      if (nr.status === "CONFIRMED_INCONSISTENCY") {
        findings.push({
          id: `L3-NUM-${nr.check_id || "stat"}`,
          layer: "L3",
          category: "SCIENTIFIC_REVIEW",
          subtype: "NUMERIC_INCONSISTENCY",
          location: { document_sha256: docMap.document_sha256, locator: nr.locator || "results", section: "results" },
          quote: String(nr.raw || "").slice(0, 120),
          severity: "BLOCKING",
          confidence: "HIGH",
          basis: "FACT_CHECKED",
          proposal: { type: "QUESTION_TO_AUTHOR", text: nr.reason || "تعارض عددي محسوس بالمحرك الحتمي؛ تحقق من الأصل.", requires_author_input: true },
          auto_apply: false,
          status: "OPEN",
          round
        });
      }
    }
  }

  const countsByLayer = { L1: 0, L2: 0, L3: 0, L4: 0, L5: 0 };
  for (const f of findings) countsByLayer[f.layer] = (countsByLayer[f.layer] || 0) + 1;

  const limit = Math.min(Number(max_per_round) || 10, 10);
  const startIdx = (Math.max(Number(round) || 1, 1) - 1) * limit;
  const roundFindings = findings.slice(startIdx, startIdx + limit);

  return {
    status: findings.length ? "REVIEW_FINDINGS_READY" : "CLEAN_NO_FLAGS",
    document_sha256: docMap.document_sha256,
    reviewed_layers: [...layers],
    paragraph_count: docMap.paragraph_count,
    counts_by_layer: countsByLayer,
    total_findings: findings.length,
    round,
    round_findings: roundFindings,
    all_findings: findings,
    paragraph_health_map: wpResult.paragraph_health_map,
    top_5_risks: findings.slice(0, 5).map(f => ({ id: f.id, layer: f.layer, subtype: f.subtype, locator: f.location.locator }))
  };
}

/**
 * Re-check a revised document against a previous review snapshot, requiring real text diff
 * before marking prior findings VERIFIED_RESOLVED (Phase 13 / T5.2.4).
 */
export function verifyPostEditDelta(previousReview, revisedInput, options = {}) {
  const afterReview = runMultiLayerReview(revisedInput, options);
  const findingKey = f => `${f.layer}:${f.subtype}@${f.location.locator}`;
  const findingContent = f => JSON.stringify([f.layer, f.subtype, f.quote]);
  const afterKeys = new Set(afterReview.all_findings.map(findingKey));
  const afterContent = new Set(afterReview.all_findings.map(findingContent));
  const prevDocChanged = previousReview.document_sha256 !== afterReview.document_sha256;

  const resolved = [];
  const remaining = [];
  const unverified = [];
  const prevKeys = new Set();
  const prevContent = new Set();

  for (const f of previousReview.all_findings) {
    const key = findingKey(f);
    prevKeys.add(key);
    prevContent.add(findingContent(f));
    const noRetest = !afterReview.reviewed_layers.includes(f.layer)
      || f.layer === "L5" || f.subtype === "NUMERIC_INCONSISTENCY";
    if (afterKeys.has(key) || afterContent.has(findingContent(f))) {
      remaining.push({ id: f.id, locator: f.location.locator, status: "REMAINING" });
    } else if (noRetest) {
      unverified.push({ id: f.id, locator: f.location.locator, status: "RECHECK_REQUIRED" });
    } else if (prevDocChanged) {
      resolved.push({ id: f.id, locator: f.location.locator, status: "VERIFIED_RESOLVED" });
    } else {
      remaining.push({ id: f.id, locator: f.location.locator, status: "REMAINING" });
    }
  }

  const newFindings = afterReview.all_findings
    .filter(f => !prevKeys.has(findingKey(f)) && !prevContent.has(findingContent(f)))
    .map(f => ({ id: f.id, locator: f.location.locator, status: "NEW_FINDING" }));

  return {
    previous_sha256: previousReview.document_sha256,
    revised_sha256: afterReview.document_sha256,
    document_changed: prevDocChanged,
    resolved_count: resolved.length,
    remaining_count: remaining.length,
    unverified_count: unverified.length,
    new_count: newFindings.length,
    resolved,
    remaining,
    unverified,
    new_findings: newFindings
  };
}

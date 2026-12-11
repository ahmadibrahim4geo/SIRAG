/**
 * SIRAG Phase 14 (P14.02 / F-07 / G14-11 / G14-15) — Mandatory Context-First Gate.
 *
 * Enforces the 5-pass "Understand Before Editing" contract:
 *   Pass 1: Project/Document-level context (document_context + coverage_map)
 *   Pass 2: Paragraph-level context (paragraph_context: discourse function, main idea, claims, evidence)
 *   Pass 3: Horizontal & vertical context (prev/next full paragraphs + long-range dependencies + similar paragraphs)
 *   Pass 4: Counterfactual decision gate (SUFFICIENT_FOR_SCOPE | LOCAL_ONLY_SAFE | INSUFFICIENT_CONTEXT | BLOCKED_UNREADABLE)
 *   Pass 5: Post-edit integrity verification (facts, numbers, units, negation, hedging, pronouns, cross-refs, neighbors)
 */

import crypto from "node:crypto";

export const CONTEXT_GATE_STATES = Object.freeze([
  "SUFFICIENT_FOR_SCOPE",
  "LOCAL_ONLY_SAFE",
  "INSUFFICIENT_CONTEXT",
  "BLOCKED_UNREADABLE",
]);

export const STRUCTURAL_ACTIONS = new Set(["DELETE", "MERGE", "RELOCATE", "APPENDIX", "SPLIT"]);

const SHA256_RE = /^[a-f0-9]{64}$/i;

function sha256(text) {
  return crypto.createHash("sha256").update(String(text ?? ""), "utf8").digest("hex");
}

function normAr(text) {
  return String(text ?? "")
    .replace(/[\u0640\u064B-\u065F\u0670]/gu, "")
    .replace(/[أإآٱ]/gu, "ا")
    .replace(/ى/gu, "ي")
    .replace(/[٠-٩]/gu, (d) => String(d.charCodeAt(0) - 0x0660))
    .toLowerCase();
}

function tokenizeContent(text) {
  const stop = new Set([
    "في", "من", "الي", "على", "عن", "مع", "ان", "انها", "انه", "هذا", "هذه", "التي", "الذي", "التي",
    "كما", "حيث", "قد", "تم", "بين", "خلال", "وفق", "عند", "بعد", "قبل", "كل", "اي", "او", "و", "ف",
    "the", "and", "for", "with", "that", "this", "from", "into", "are", "was", "were", "has", "have", "been",
  ]);
  return normAr(text)
    .replace(/[^\p{L}\p{N}\s]/gu, " ")
    .split(/\s+/u)
    .filter((t) => t.length >= 2 && !stop.has(t));
}

export function extractFactualSignatures(text) {
  const src = String(text ?? "");
  const normalizedDigits = src.replace(/[٠-٩]/gu, (d) => String(d.charCodeAt(0) - 0x0660));
  const numbers = normalizedDigits.match(/\b\d+(?:[.,]\d+)?%?/g) || [];
  const years = normalizedDigits.match(/\b(?:19|20)\d{2}\b/g) || [];
  const crs = normalizedDigits.match(/\b(?:EPSG:\d{4,5}|WGS\s*84|UTM\s*\d+[NS]?|EGM(?:96|2008)|NAD83)\b/gi) || [];
  const units = normalizedDigits.match(/(?:كم²|كم2|كم|م²|م³\/ث|م\/يوم|م\/ث|مم\/سنة|مم|هكتار|ملغم\/لتر|°[CF]|%|km²|km2|m\/day|m\/s|mm\/yr|mg\/L|ha|ppm|ppb)/giu) || [];
  const citations = src.match(/\([^)]*(?:19|20)\d{2}[^)]*\)|\[[0-9,\s–-]+\]|جدول\s*\(?\d+\)?|الشكل\s*\(?\d+\)?|خريطة\s*\(?\d+\)?|Table\s*\d+|Fig(?:ure)?\.?\s*\d+|Map\s*\d+/giu) || [];
  const quotes = src.match(/﴿[^﴾]+﴾|«[^»]+»|"[^"]{8,}"/gu) || [];
  const negHedge = [];
  for (const [id, re] of [
    ["NEG_LAM", /(?<!\p{L})لم(?!\p{L})/u],
    ["NEG_LA", /(?<!\p{L})لا(?!\p{L})/u],
    ["NEG_LAN", /(?<!\p{L})لن(?!\p{L})/u],
    ["NEG_GHAYR", /غير\s+دال|عدم\s+وجود/u],
    ["EXCEPT_AR", /إلا\s+أن|غير\s+أن|بيد\s+أن|باستثناء|شريطة|بشرط|على\s+الرغم/u],
    ["HEDGE_AR", /(?<!\p{L})(?:قد|ربما|يحتمل|محتمل)(?!\p{L})/u],
    ["NEG_EN", /\b(?:not|no\s+significant|did\s+not|never|except|unless|however|although|may|might|possibly)\b/i],
  ]) {
    if (re.test(src)) negHedge.push(id);
  }
  return {
    numbers: [...new Set(numbers)].sort(),
    years: [...new Set(years)].sort(),
    crs: [...new Set(crs.map((c) => c.toUpperCase()))].sort(),
    units: [...new Set(units.map((u) => u.toLowerCase()))].sort(),
    citations: [...new Set(citations)],
    quotes,
    neg_hedge: negHedge,
  };
}

function inferDiscourseFunction(text, section) {
  const n = normAr(text);
  const sec = String(section ?? "").toLowerCase();
  if (/يعرف\s+.+?\s+بانه|يقصد\s+ب|is defined as|refers to/iu.test(n)) return "definition";
  if (/تهدف\s+هذه\s+الدراسة|الهدف\s+الرئيس|تتمثل\s+مشكلة|this study aims|objective/iu.test(n)) return "objective";
  if (/تم\s+استخدام|اعتمدت\s+الدراسة\s+على\s+منهج|الخطوات\s+المنهجية|معايرة|methodology|we applied|equation/iu.test(n)) return "method";
  if (/اوضحت\s+النتائج|سجلت\s+القياسات|بلغت\s+قيمة|results\s+showed|observed/iu.test(n)) return "result";
  if (/يعزى\s+ذلك|يفسر\s+هذا|بالمقارنة\s+مع|على\s+النقيض|in contrast|consistent with|can be explained/iu.test(n)) return "interpretation";
  if (/تقتصر\s+الدراسة|من\s+قيود|لا\s+تعكس|limitation|caveat|however|except/iu.test(n)) return "caveat";
  if (/يوصي\s+البحث|توصي\s+الدراسة|recommend/iu.test(n)) return "recommendation";
  if (/خلاصة\s+القول|نستنتج|في\s+الختام|in conclusion|summary/iu.test(n) || sec.includes("abstract") || sec.includes("summary") || sec.includes("conclusion")) return "summary";
  if (/ينتقل\s+المبحث|فيما\s+يلي|استنادا\s+الي\s+ما\s+سبق|next section|as shown above/iu.test(n)) return "transition";
  return "analysis";
}

function jaccard(setA, setB) {
  if (!setA.size || !setB.size) return 0;
  let inter = 0;
  for (const x of setA) if (setB.has(x)) inter += 1;
  return inter / (setA.size + setB.size - inter);
}

/**
 * Pass 1: Build project/document-level context (document_context).
 */
export function buildDocumentContext(paragraphs, meta = {}) {
  const normalized = (paragraphs || []).map((p, idx) => {
    const obj = typeof p === "string" ? { text: p } : (p || {});
    const text = String(obj.text ?? "");
    const paragraph_id = obj.paragraph_id || obj.locator || `P-${String(idx).padStart(4, "0")}`;
    const section_path = obj.section_path || obj.section || "body";
    return {
      index: idx,
      paragraph_id,
      section_path,
      text,
      sha256: sha256(text),
      readable: obj.readable !== false && text.trim().length > 0,
      unreadable_reason: obj.unreadable_reason || null,
    };
  });

  const readableCount = normalized.filter((p) => p.readable).length;
  const unreadGaps = [];
  for (const p of normalized) {
    if (!p.readable) {
      unreadGaps.push({ paragraph_id: p.paragraph_id, reason: p.unreadable_reason || "EMPTY_OR_UNREADABLE" });
    }
  }
  if (Array.isArray(meta.unread_sections)) {
    for (const u of meta.unread_sections) {
      unreadGaps.push(typeof u === "string" ? { section: u, reason: "PARTIAL_MANUSCRIPT_EXCERPT" } : u);
    }
  }

  const fullConcat = normalized.map((p) => p.text).join("\n");
  const sourceSha = SHA256_RE.test(String(meta.source_sha256 ?? "")) ? meta.source_sha256 : sha256(fullConcat);
  const sectionIds = [...new Set(normalized.map((p) => p.section_path))];
  const claims = [];
  const results = [];
  const limitations = [];
  const definitions = new Map();

  for (const p of normalized) {
    const fn = inferDiscourseFunction(p.text, p.section_path);
    const sig = extractFactualSignatures(p.text);
    if (fn === "result" || sig.numbers.length > 0) {
      results.push({ paragraph_id: p.paragraph_id, numbers: sig.numbers, years: sig.years, units: sig.units });
    }
    if (fn === "caveat" || sig.neg_hedge.includes("EXCEPT_AR") || sig.neg_hedge.includes("NEG_GHAYR")) {
      limitations.push({ paragraph_id: p.paragraph_id, markers: sig.neg_hedge });
    }
    if (fn === "definition") {
      definitions.set(p.paragraph_id, p.text.slice(0, 140));
    }
    if (/(?:اثبت|توكد|يتضح|تشير|خلصت|يستنتج|demonstrat|conclud|proves)/iu.test(normAr(p.text))) {
      claims.push({ claim_id: `CLM-${p.paragraph_id}`, paragraph_id: p.paragraph_id, has_evidence: sig.citations.length > 0 || sig.numbers.length > 0 });
    }
  }

  const partialManuscript = Boolean(meta.is_partial_excerpt || (meta.unread_sections && meta.unread_sections.length > 0));

  return {
    schema_version: "1.0.0",
    project_id: meta.project_id || "local-project",
    source_sha256: sourceSha,
    genre: meta.genre || "academic_manuscript",
    objectives: Array.isArray(meta.objectives) ? meta.objectives : [],
    methods: Array.isArray(meta.methods) ? meta.methods : [],
    domain_bounds: meta.domain_bounds || {},
    section_ids: sectionIds,
    claims,
    results,
    limitations,
    definition_paragraph_ids: [...definitions.keys()],
    total_paragraphs: normalized.length,
    readable_paragraphs: readableCount,
    read_coverage_ratio: normalized.length ? Number((readableCount / normalized.length).toFixed(4)) : 0,
    is_partial_excerpt: partialManuscript,
    unread_gaps: unreadGaps,
    _paragraphs: normalized,
  };
}

/**
 * Pass 2 & Pass 3: Build paragraph_context with full prev/next neighbors,
 * long-range dependencies, pronoun/condition links, and cross-chapter similar paragraphs.
 */
export function buildParagraphContext(docContext, index) {
  const paras = docContext._paragraphs || [];
  if (index < 0 || index >= paras.length) {
    throw new RangeError(`Paragraph index ${index} out of bounds (0..${paras.length - 1})`);
  }
  const cur = paras[index];
  const prev = index > 0 ? paras[index - 1] : null;
  const next = index + 1 < paras.length ? paras[index + 1] : null;
  const sig = extractFactualSignatures(cur.text);
  const fn = inferDiscourseFunction(cur.text, cur.section_path);
  const curTokens = new Set(tokenizeContent(cur.text));

  const longRangeDependencies = [];
  const similarParagraphs = [];

  // Check if next paragraph starts with a pronoun, exception/negation, or supplies the citation for this paragraph
  const nextSuppliesCitation = Boolean(
    next &&
    extractFactualSignatures(next.text).citations.length > 0 &&
    /(?:ويستند\s+ذلك|وقد\s+اكد|وفقا\s+ل|كما\s+ورد\s+في|this\s+is\s+supported\s+by|according\s+to)/iu.test(normAr(next.text))
  );
  const nextHasExceptionOrNegation = Boolean(
    next && /(?:إلا\s+أن|غير\s+أن|بيد\s+أن|لكن|ومع\s+ذلك|باستثناء|however|except|unless|nevertheless)/iu.test(next.text)
  );
  const nextDependsOnThisPronoun = Boolean(
    next && /^(?:و?(?:هذا|هذه|ذلك|تلك|هو|هي|هم|وبناءً\s+عليه|واستنادًا\s+إليه|ومنه|وبالتالي)|this\b|these\b|such\b|therefore\b|consequently\b)/iu.test(next.text.trim())
  );
  const providesConditionForNext = Boolean(
    next &&
    (/(?:شريطة|بشرط|إذا\s+كان|في\s+حالة|مقيد|provided\s+that|assuming|under\s+the\s+condition)/iu.test(cur.text) ||
      nextDependsOnThisPronoun ||
      nextHasExceptionOrNegation)
  );

  if (nextSuppliesCitation) {
    longRangeDependencies.push({ kind: "NEXT_PARAGRAPH_CITATION_SCOPE", target_paragraph_id: next.paragraph_id });
  }
  if (nextHasExceptionOrNegation) {
    longRangeDependencies.push({ kind: "NEXT_PARAGRAPH_NEGATION_OR_EXCEPTION", target_paragraph_id: next.paragraph_id });
  }
  if (nextDependsOnThisPronoun) {
    longRangeDependencies.push({ kind: "NEXT_PARAGRAPH_PRONOUN_ANTECEDENT", target_paragraph_id: next.paragraph_id });
  }

  // Scan ALL paragraphs across chapters for cross-references, functional duplicates, or true duplicates
  for (const other of paras) {
    if (other.index === cur.index || !other.readable) continue;
    const otherTokens = new Set(tokenizeContent(other.text));
    const sim = jaccard(curTokens, otherTokens);
    if (sim >= 0.42) {
      const otherSig = extractFactualSignatures(other.text);
      const otherFn = inferDiscourseFunction(other.text, other.section_path);
      const yearsDiffer = JSON.stringify(sig.years) !== JSON.stringify(otherSig.years) && (sig.years.length > 0 || otherSig.years.length > 0);
      const numbersDiffer = JSON.stringify(sig.numbers) !== JSON.stringify(otherSig.numbers) && (sig.numbers.length > 0 || otherSig.numbers.length > 0);
      const unitsDiffer = JSON.stringify(sig.units) !== JSON.stringify(otherSig.units) && (sig.units.length > 0 || otherSig.units.length > 0);
      const functionalRoleDiffers =
        fn !== otherFn &&
        (["summary", "result", "interpretation", "definition"].includes(fn) ||
          ["summary", "result", "interpretation", "definition"].includes(otherFn));

      similarParagraphs.push({
        paragraph_id: other.paragraph_id,
        section_path: other.section_path,
        jaccard_similarity: Number(sim.toFixed(4)),
        other_discourse_function: otherFn,
        years_differ: yearsDiffer,
        numbers_differ: numbersDiffer,
        units_differ: unitsDiffer,
        functional_repetition: functionalRoleDiffers,
        safe_to_merge: !yearsDiffer && !numbersDiffer && !unitsDiffer && !functionalRoleDiffers,
      });
    }
    // Check explicit cross-reference to a table/figure/term introduced in cur
    for (const cit of sig.citations) {
      if (/(?:جدول|الشكل|خريطة|Table|Fig|Map)/iu.test(cit) && other.text.includes(cit)) {
        longRangeDependencies.push({ kind: "SHARED_VISUAL_REFERENCE", ref: cit, target_paragraph_id: other.paragraph_id });
      }
    }
  }

  const readLocators = [
    ...(prev ? [prev.paragraph_id] : []),
    cur.paragraph_id,
    ...(next ? [next.paragraph_id] : []),
    ...similarParagraphs.map((s) => s.paragraph_id),
  ];

  let contextSufficiency = "SUFFICIENT_FOR_SCOPE";
  if (!cur.readable) {
    contextSufficiency = "BLOCKED_UNREADABLE";
  } else if (docContext.is_partial_excerpt || docContext.unread_gaps.length > 0) {
    contextSufficiency = "LOCAL_ONLY_SAFE";
  }

  return {
    paragraph_id: cur.paragraph_id,
    index: cur.index,
    section_path: cur.section_path,
    sha256: cur.sha256,
    text: cur.text,
    discourse_function: fn,
    main_idea: cur.text.trim().slice(0, 160),
    factual_signatures: sig,
    claim_ids: docContext.claims.filter((c) => c.paragraph_id === cur.paragraph_id).map((c) => c.claim_id),
    evidence_refs: sig.citations,
    prev_paragraph_id: prev?.paragraph_id ?? null,
    next_paragraph_id: next?.paragraph_id ?? null,
    prev_text: prev?.text ?? null,
    next_text: next?.text ?? null,
    next_supplies_citation: nextSuppliesCitation,
    next_has_exception_or_negation: nextHasExceptionOrNegation,
    provides_condition_for_next: providesConditionForNext,
    long_range_dependencies: longRangeDependencies,
    similar_paragraphs: similarParagraphs,
    read_locators: [...new Set(readLocators)],
    context_sufficiency: contextSufficiency,
  };
}

/**
 * Pass 4: Enforce the mandatory Context-First Gate before any edit decision is allowed.
 * Specifically enforces:
 *   - BLOCKED_UNREADABLE: no edits allowed
 *   - LOCAL_ONLY_SAFE: local safe corrections allowed, NEVER structural DELETE/MERGE/RELOCATE across unread parts
 *   - Counterfactual loss check: blocks deleting/merging paragraphs that carry unique conditions, pronouns, quotes, or distinct periods/units
 */
export function evaluateContextGate(paragraphContext, proposedAction, docContext, { targetParagraphId = null } = {}) {
  const action = String(proposedAction ?? "KEEP").toUpperCase();
  const gate = paragraphContext.context_sufficiency;
  const counterfactualLosses = [];

  if (gate === "BLOCKED_UNREADABLE") {
    return {
      context_gate: "BLOCKED_UNREADABLE",
      allowed: false,
      safe_action: "DEFER",
      read_locators: paragraphContext.read_locators,
      counterfactual_loss: ["PARAGRAPH_UNREADABLE_OR_EMPTY"],
      reason: "Paragraph could not be read; editing or deletion is blocked.",
    };
  }

  if (gate === "LOCAL_ONLY_SAFE" && STRUCTURAL_ACTIONS.has(action)) {
    return {
      context_gate: "LOCAL_ONLY_SAFE",
      allowed: false,
      safe_action: "DEFER",
      read_locators: paragraphContext.read_locators,
      counterfactual_loss: ["UNREAD_CHAPTER_DEPENDENCIES_UNKNOWN"],
      reason: "Partial manuscript excerpt (LOCAL_ONLY_SAFE): local spelling/clarity edits are permitted, but structural DELETE/MERGE/RELOCATE across unread sections is blocked.",
    };
  }

  // Protected verbatim quotes / Quranic spans
  if (paragraphContext.factual_signatures.quotes.length > 0 && ["DELETE", "REPHRASE", "MERGE"].includes(action)) {
    counterfactualLosses.push("PROTECTED_VERBATIM_OR_QURANIC_QUOTE");
  }

  // Condition or pronoun antecedent needed by next paragraph
  if (paragraphContext.provides_condition_for_next && ["DELETE", "RELOCATE"].includes(action)) {
    counterfactualLosses.push("NEXT_PARAGRAPH_DEPENDS_ON_CONDITION_OR_ANTECEDENT");
  }

  // Unique period/number/unit differentiation against similar paragraph -> forbid destructive MERGE/DELETE
  if (["MERGE", "DELETE"].includes(action)) {
    const similar = targetParagraphId
      ? paragraphContext.similar_paragraphs.filter((s) => s.paragraph_id === targetParagraphId)
      : paragraphContext.similar_paragraphs;
    for (const s of similar) {
      if (s.years_differ || s.numbers_differ || s.units_differ) {
        counterfactualLosses.push(`DISTINCT_FACTUAL_SCOPE_WITH_${s.paragraph_id}`);
      }
      if (s.functional_repetition) {
        counterfactualLosses.push(`FUNCTIONAL_REPETITION_SERVES_DISTINCT_ROLE_${s.paragraph_id}`);
      }
    }
  }

  // Unique reproducibility parameters / negative results / caveats
  if (action === "DELETE") {
    if (paragraphContext.factual_signatures.crs.length > 0) {
      counterfactualLosses.push("UNIQUE_CRS_OR_REPRODUCIBILITY_PARAMETER");
    }
    if (paragraphContext.discourse_function === "caveat" || paragraphContext.factual_signatures.neg_hedge.includes("NEG_GHAYR")) {
      counterfactualLosses.push("PROTECTED_NEGATIVE_RESULT_OR_LIMITATION");
    }
  }

  if (counterfactualLosses.length > 0) {
    return {
      context_gate: gate,
      allowed: false,
      safe_action: action === "DELETE" ? "KEEP" : "CONDENSE",
      read_locators: paragraphContext.read_locators,
      counterfactual_loss: counterfactualLosses,
      reason: `Counterfactual loss check blocked ${action}: ${counterfactualLosses.join(", ")}`,
    };
  }

  return {
    context_gate: gate,
    allowed: true,
    safe_action: action,
    read_locators: paragraphContext.read_locators,
    counterfactual_loss: [],
    reason: "Context-first gate satisfied for requested action.",
  };
}

/**
 * Pass 5: Post-edit integrity verification comparing original vs edited paragraph with neighbors.
 * Rejects delivery (rollback_required=true) if numbers, units, CRS, citations, quotes,
 * hedging/negation, or next-paragraph pronoun/exception coherence are broken.
 */
export function verifyPostEditIntegrity(paragraphContext, editedText) {
  const violations = [];
  const origSig = paragraphContext.factual_signatures;
  const newSig = extractFactualSignatures(editedText);

  for (const num of origSig.numbers) {
    if (!newSig.numbers.includes(num)) violations.push(`FACT_NUMBER_LOST:${num}`);
  }
  for (const crs of origSig.crs) {
    if (!newSig.crs.includes(crs)) violations.push(`FACT_CRS_LOST:${crs}`);
  }
  for (const unit of origSig.units) {
    if (!newSig.units.includes(unit)) violations.push(`FACT_UNIT_LOST:${unit}`);
  }
  for (const q of origSig.quotes) {
    if (!String(editedText ?? "").includes(q)) violations.push("PROTECTED_QUOTE_ALTERED_OR_LOST");
  }
  for (const nh of origSig.neg_hedge) {
    if (!newSig.neg_hedge.includes(nh)) violations.push(`NEGATION_OR_HEDGING_LOST:${nh}`);
  }
  for (const cit of origSig.citations) {
    if (!String(editedText ?? "").includes(cit)) violations.push(`CITATION_OR_VISUAL_REF_LOST:${cit}`);
  }

  // If next paragraph starts with a demonstrative pronoun referring back, edited paragraph cannot become empty
  if (paragraphContext.provides_condition_for_next && String(editedText ?? "").trim().length === 0) {
    violations.push("DANGLING_NEXT_PARAGRAPH_REFERENCE");
  }

  return {
    passed: violations.length === 0,
    rollback_required: violations.length > 0,
    violations,
    original_sha256: paragraphContext.sha256,
    edited_sha256: sha256(editedText),
  };
}

/**
 * Chunk long documents along paragraph/section boundaries with overlapping context,
 * never splitting inside a paragraph/quote/equation, and emitting a coverage_map.
 */
export function chunkLongDocumentWithOverlap(paragraphs, { maxChunkWords = 1200, overlapParagraphs = 2 } = {}) {
  const docCtx = buildDocumentContext(paragraphs);
  const paras = docCtx._paragraphs;
  const chunks = [];
  let start = 0;
  let chunkIndex = 0;

  while (start < paras.length) {
    let words = 0;
    let end = start;
    while (end < paras.length) {
      const w = paras[end].text.trim().split(/\s+/u).filter(Boolean).length;
      if (end > start && words + w > maxChunkWords) break;
      words += w;
      end += 1;
    }
    const coreIds = paras.slice(start, end).map((p) => p.paragraph_id);
    const ctxStart = Math.max(0, start - overlapParagraphs);
    const ctxEnd = Math.min(paras.length, end + overlapParagraphs);
    const contextIds = paras.slice(ctxStart, ctxEnd).map((p) => p.paragraph_id);

    chunks.push({
      chunk_id: `CHK-${String(++chunkIndex).padStart(3, "0")}`,
      core_range: [start, end - 1],
      context_range: [ctxStart, ctxEnd - 1],
      core_paragraph_ids: coreIds,
      context_paragraph_ids: contextIds,
      word_count: words,
    });
    start = end;
  }

  const coverageMap = {
    total_paragraphs: paras.length,
    covered_paragraphs: new Set(chunks.flatMap((c) => c.core_paragraph_ids)).size,
    unread_paragraphs: docCtx.unread_gaps.length,
    chunk_count: chunks.length,
    source_sha256: docCtx.source_sha256,
  };

  return { document_context: docCtx, chunks, coverage_map: coverageMap };
}

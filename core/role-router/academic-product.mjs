import {readFileSync} from "node:fs";
const products = Object.freeze({
  book: ["scientific-writing", "scientific-document-architecture"],
  "book-chapter": ["scientific-writing", "scientific-document-architecture"],
  "masters-thesis": ["thesis-dissertation-structure", "academic-document-indexing"],
  "doctoral-dissertation": ["thesis-dissertation-structure", "academic-document-indexing"],
  "thesis-chapter": ["thesis-dissertation-structure", "scientific-writing"],
  "research-paper": ["scientific-writing", "scientific-review"],
  "conference-paper": ["scientific-writing", "scientific-review"],
  "case-study": ["scientific-writing", "scientific-review"],
  "literature-review": ["literature-review", "claim-evidence-verification"],
  "systematic-review": ["systematic-review", "claim-evidence-verification"],
  "research-proposal": ["research-planning", "research-feasibility"],
  "scientific-report": ["scientific-report-production", "academic-document-quality-assurance"],
  "technical-report": ["scientific-report-production", "academic-document-quality-assurance"],
  "scientific-review": ["scientific-review", "claim-evidence-verification"],
  "source-report": ["data-source-discovery", "source-verification", "scientific-report-production"],
  "source-table": ["data-source-discovery", "source-verification"]
});

const workModes = {
  discuss: ["advise", "propose"],
  create: ["create", "propose"],
  continue: ["create", "edit", "propose"],
  review: ["review-only", "propose"],
  edit: ["edit"],
  format: ["edit", "propose"]
};
const sha = /^[a-f0-9]{64}$/iu;
const requiredText = (value, name, limit) => {
  if (typeof value !== "string" || !value.trim() || value.length > limit || /[\u0000-\u0008\u000b\u000c\u000e-\u001f]/u.test(value)) {
    throw Error("Invalid " + name);
  }
  return value;
};

export function outlineSections(sections) {
  if (!Array.isArray(sections) || !sections.length || sections.length > 300) throw Error("Expected 1–300 outline sections");
  const ids = new Set();
  let previous = 0;
  return sections.map(section => {
    const id = requiredText(section?.id, "section ID", 100);
    const title = requiredText(section?.title, "section title", 500);
    const level = section.level;
    if (ids.has(id) || !Number.isInteger(level) || level < 1 || level > 9 || level > previous + 1) {
      throw Error("Outline needs unique IDs and a valid heading hierarchy");
    }
    ids.add(id);
    previous = level;
    return {id, title, level};
  });
}

const sectionLocation = /^(section|section-tree):(.+)$/su;

export function writingOutlineScope(sections, extent, locations) {
  if (!sections) return {status: "OUTLINE_REQUIRED", outline: null};
  if (extent !== "part") {
    return locations.length ? {status: "SECTION_SCOPE_CONFLICT", outline: null} : {status: "READY", outline: sections};
  }

  const known = new Set(sections.map(section => section.id));
  const exact = new Set();
  const trees = new Set();
  const unresolved = [];
  for (const locator of locations) {
    const match = sectionLocation.exec(locator);
    if (!match || !known.has(match[2])) {
      unresolved.push(locator);
      continue;
    }
    (match[1] === "section-tree" ? trees : exact).add(match[2]);
  }
  if (!locations.length || unresolved.length) {
    return {status: "SECTION_SELECTION_REQUIRED", outline: null, unresolved_locations: unresolved};
  }

  const outline = [];
  const ancestors = [];
  for (const section of sections) {
    while (ancestors.length && ancestors.at(-1).level >= section.level) ancestors.pop();
    const inTree = trees.has(section.id) || ancestors.some(ancestor => trees.has(ancestor.id));
    const selected = inTree || exact.has(section.id);
    if (selected) {
      const selectedDepth = ancestors.filter(ancestor => ancestor.selected).length;
      outline.push({...section, level: selectedDepth + 1});
    }
    ancestors.push({...section, selected});
  }
  return {status: "READY", outline};
}

export function captureProduct(brief, session) {
  if (!brief || !Object.hasOwn(products, brief.kind) || !Object.hasOwn(workModes, brief.work) || !workModes[brief.work].includes(session.mode)) {
    throw Error("Product and work mode must match the authorized session");
  }
  const input = brief.guidance ?? {};
  const status = input.status ?? "unknown";
  if (!["unknown", "supplied", "official", "common"].includes(status)) throw Error("Invalid guidance status");
  const guidance = {status};
  if (["supplied", "official"].includes(status)) {
    guidance.locator = requiredText(input.locator, "guide locator", 2000);
    if (status === "supplied" && !sha.test(input.sha256 ?? "")) throw Error("Supplied guide requires a SHA-256");
    guidance.sha256 = input.sha256 ?? null;
  }
  if (input.kind === "docx-template") {
    if (status !== "supplied" || !/\.docx$/iu.test(guidance.locator)) throw Error("A DOCX template needs a supplied local path and SHA-256");
    guidance.kind = input.kind;
  }
  const outline = brief.outline === undefined ? null : {
    sections: outlineSections(brief.outline.sections),
    source_sha256: brief.outline.source_sha256
  };
  if (outline && !sha.test(outline.source_sha256 ?? "")) throw Error("Supplied outline requires a SHA-256");
  const sourcePolicy = brief.source_policy ?? "as-authorized";
  if (!["as-authorized", "provided-only"].includes(sourcePolicy)) throw Error("Invalid source policy");
  if (sourcePolicy === "provided-only" && session.contract.network_policy !== "DENY") {
    throw Error("Provided-only sources require network DENY in the scoped TaskContract");
  }
  const sourceFolder = brief.source_folder === undefined ? null : requiredText(brief.source_folder, "source folder", 2000);
  const extent = brief.extent ?? (session.locations.length ? "part" : "whole");
  if (!["whole", "part"].includes(extent) || extent === "part" && !session.locations.length) {
    throw Error("A partial product requires scoped locations");
  }
  return {
    kind: brief.kind, work: brief.work, extent, guidance, outline, source_policy: sourcePolicy,
    source_folder: sourceFolder, document_version: session.active,
    scope_revision: session.scope_revision ?? 0, outline_proposal: null
  };
}

export function academicProductRoute(product, locale) {
  if (!product) return null;
  const discovery = product.kind === "source-table" || product.kind === "source-report";
  const creates = product.work === "create" || product.work === "continue";
  const hasOutline = product.outline || product.accepted_outline || product.outline_proposal?.decision === "accepted";
  const needsGuidance = creates && !discovery && product.extent === "whole" &&
    product.guidance.status === "unknown" && !hasOutline;
  const question = locale.startsWith("ar")
    ? "هل لديك قالب أو خطة معتمدة، أم أستخدم بنية مناسبة لنوع العمل وتخصصه؟"
    : "Do you have an approved template or outline, or should I use a structure suited to this product and discipline?";
  let stages = ["inspect-input", "review-scoped-content", "present-findings"];
  if (discovery && creates) {
    stages = ["define-topic", "discover-authorized-sources", "check-original-providers",
      product.kind === "source-table" ? "deliver-numbered-table" : "deliver-report-and-source-index"];
  } else if (creates) {
    stages = ["resolve-structure", "inventory-permitted-sources", "inspect-claim-evidence", "draft-approved-sections", "verify-delivery"];
  } else if (product.work === "edit" || product.work === "format") {
    stages = ["inspect-input", "apply-authorized-changes", "verify-preservation"];
  } else if (product.work === "discuss") {
    stages = ["understand-request", "compare-options", "record-researcher-direction"];
  }
  return {stages, needs_guidance: needsGuidance, question: needsGuidance ? question : null,
    skills: creates ? products[product.kind] : [], local_source_reader:product.source_folder ? "sirag_read_source_folder" : null,
    discovery_tool:discovery && creates ? "sirag_discover_data_sources" : null,
    delivery_tool:discovery && creates ? "sirag_data_source_product" : null, branding: "researcher-only"};
}

const boardResponsibilities = {
  "director": ["intake", "Lock scope, approvals, product, dependencies and researcher decisions"],
  "domain-specialist": ["review", "Check disciplinary interpretation and terminology against inspected evidence"],
  "literature-researcher": ["evidence", "Search permitted literature, screen it and record access limits"],
  "data-collector": ["evidence", "Inventory supplied data or discover authorized candidates with provenance and rights"],
  "source-verifier": ["evidence", "Verify producer or bibliographic identity, publication status, access and claim locators"],
  "methods-specialist": ["design", "Check objective–data–method relationships and reproducibility"],
  "statistician": ["analysis", "Check calculations, assumptions, denominators and uncertainty with actual data"],
  "gis-analyst": ["analysis", "Check spatial inputs, CRS, units and reproducible geoprocessing"],
  "cartographer": ["visuals", "Review relevant map design and verify the visual against approved data"],
  "visualization-specialist": ["visuals", "Check relevant figures and tables against their source values and narrative"],
  "academic-writer": ["drafting", "Write only approved sections using the agreed structure and inspected evidence"],
  "language-editor": ["language", "Review permitted language categories and inspect exact edits for meaning preservation"],
  "scientific-reviewer": ["review", "Independently revisit claim support, design, results and limitations as a separate review pass"],
  "integrity-reviewer": ["validation", "Check provenance, permissions, attribution, citations, privacy and disclosed limitations"],
  "document-specialist": ["assembly", "Apply approved document styles, labels, fields and indices"],
  "quality-assurance": ["delivery", "Read back the actual artifact and verify accepted scope and preservation"],
};

export function academicBoard(session, product) {
  const categories = new Set(session.categories);
  const creating = ["create", "continue"].includes(product?.work);
  const discovery = creating && ["source-table", "source-report"].includes(product.kind);
  const sourceReport = discovery && product.kind === "source-report";
  const writing = creating && !discovery;
  const narrowLanguage = !writing && !discovery && [...categories].every(category => ["spelling","grammar","punctuation","style","paragraph"].includes(category));
  const has = (...names) => names.some(name => categories.has(name));
  const selection = new Set(["director"]);
  if (writing || has("idea","science","claims","methodology","contradiction")) {
    selection.add("domain-specialist");
    selection.add("methods-specialist");
  }
  if (writing || !discovery && has("idea","discovery","sources")) selection.add("literature-researcher");
  const useSourceFolder = Boolean(product?.source_folder) && !narrowLanguage;
  if (discovery || useSourceFolder || has("data","discovery")) selection.add("data-collector");
  if (writing || discovery || useSourceFolder || has("sources","claims","discovery")) selection.add("source-verifier");
  if (has("statistics") || writing && product?.visual_plan?.some(v => ["table", "chart"].includes(v.kind) && v.owner !== "excluded")) selection.add("statistician");
  if (has("maps") || writing && product?.visual_plan?.some(v => v.kind === "map" && v.owner !== "excluded")) { selection.add("gis-analyst"); selection.add("cartographer"); }
  if (has("charts","tables") || writing && product?.visual_plan?.some(v => v.owner !== "excluded")) selection.add("visualization-specialist");
  if (writing || sourceReport) selection.add("academic-writer");
  if (writing || sourceReport || narrowLanguage || has("spelling","grammar","punctuation","style","paragraph")) selection.add("language-editor");
  if (writing || sourceReport || has("science","methodology","statistics","contradiction","claims")) selection.add("scientific-reviewer");
  if (writing || discovery || has("sources","claims","data","maps","science")) selection.add("integrity-reviewer");
  if (writing || product?.work === "format" || has("formatting","numbering","structure")) selection.add("document-specialist");
  selection.add("quality-assurance");
  return Object.entries(boardResponsibilities).filter(([id]) => selection.has(id)).map(([id, [stage, responsibility]]) => ({id, stage, responsibility}));
}

// V10: planning only, derived from the existing selected board.
export function researchBoardRegistry(){return Object.entries(boardResponsibilities).map(([id,[stage,responsibility]])=>({id,stage,responsibility}));}
function makePlan(selected){
 const order=["intake","design","evidence","analysis","visuals","drafting","language","review","validation","assembly","delivery"];
 const ids=new Set(selected.map(r=>r.id));if(ids.size!==selected.length||!ids.has("director")||!ids.has("quality-assurance"))throw Error("Invalid research board");
 const nodes=[];let previous=[];
 for(const stage of order){const batch=selected.filter(r=>r.stage===stage),ordinary=batch.filter(r=>r.id!=="source-verifier"),verifier=batch.filter(r=>r.id==="source-verifier");
 for(const r of ordinary)nodes.push({role_id:r.id,stage:r.stage,depends_on:[...previous],status:"NOT_RUN",execution_kind:"ROLE_PASS_PLANNED",receipt:null});
 for(const r of verifier)nodes.push({role_id:r.id,stage:r.stage,depends_on:[...new Set([...previous,...ordinary.map(x=>x.id)])],status:"NOT_RUN",execution_kind:"ROLE_PASS_PLANNED",receipt:null});
 if(batch.length)previous=verifier.length?verifier.map(r=>r.id):ordinary.map(r=>r.id);}
 if(nodes.length!==selected.length)throw Error("Unmapped role stage");
 return {schema_version:"1.0",status:"PLANNED_NOT_EXECUTED",execution_mode:"ROLE_PASSES",nodes,limitations:["Planning only; existing role receipts still require verified artifacts. No native subagent invocation."]};
}
export function planResearchBoard(session,product,options={}){const plan=makePlan(academicBoard(session,product));if(Object.hasOwn(options,"responsibility_ids"))plan.responsibilities=describeResearchResponsibilities(plan,options.responsibility_ids);return plan;}

/* Responsibility aliases are scoped labels over existing roles, not independent runs. */
let cachedResponsibilities = null;
function getResponsibilityRegistry() {
  if (!cachedResponsibilities) {
    cachedResponsibilities = JSON.parse(readFileSync(new URL("./role-capabilities.json", import.meta.url), "utf8")).responsibilities;
  }
  return cachedResponsibilities;
}
export function resolveResearchResponsibility(id){
 const exact=getResponsibilityRegistry().find(x=>x.id===id);
 if(!exact)throw Error("Unknown responsibility "+id);
 return structuredClone(exact);
}
export function describeResearchResponsibilities(plan,requestedIds){
 if(!Array.isArray(requestedIds)||new Set(requestedIds).size!==requestedIds.length)throw Error("Explicit unique responsibility IDs required");
 const selected=new Set(plan.nodes.map(x=>x.role_id));
 return requestedIds.map(id=>{const r=resolveResearchResponsibility(id);if(!selected.has(r.role_id))throw Error("Responsibility outside selected board: "+id);return {...r,execution_status:"NOT_RUN"}});
}

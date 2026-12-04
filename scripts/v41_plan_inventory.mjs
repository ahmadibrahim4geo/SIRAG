import {createHash} from "node:crypto";
import {existsSync, readFileSync, readdirSync} from "node:fs";
import {basename, join, resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {inspectAtlasCatalog} from "../integrations/repository-discovery/resolve.mjs";
import {resolveRoute, routing} from "../core/role-router/router.mjs";

// Extract traceability locators. An indexed identifier is not a reviewed requirement.
const requirementId = /(?<![\p{L}\p{N}_])(?:V41-[BG]\d{2}|GRI-(?:T\d{2}|\d{2}(?:\.\d+)?)(?!\d)|GEO-G[0-7]|EASI-0[1-5]|T[5-9](?:\.\d+){1,2}|(?:AR|WR|NLP|XAR|XWR|XEX|XGIS|XNLP|XB|GRS|GRB|WP)-?\d{2}|(?:DOC|E|N|P|M|Q|X)\d{1,2})(?![\p{L}\p{N}_])/gu;
const catalogRow = /^\|\s*(\d+)\s*\|\s*(.*?)\s*\|\s*\[([a-f\d]{24})\]\((https:\/\/agentskillsatlas\.com\/skill\/\?id=[a-f\d]{24})\)\s*\|\s*$/u;
const sectionHeading = /^#{1,6}\s+(.+)$/u;
const hash = bytes => createHash("sha256").update(bytes).digest("hex");

function normalizedName(text) {
  return text.normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
}

function readSkillNames(directory) {
  if (!directory) return [];
  return readdirSync(directory, {withFileTypes:true})
    .filter(entry => entry.isDirectory() && existsSync(join(directory, entry.name, "SKILL.md")))
    .map(entry => entry.name).sort();
}

export function planInventory(bytes, filename, {registry = [], sirag = [], gis = []} = {}) {
  const lines = new TextDecoder("utf-8", {fatal:true}).decode(bytes).split(/\r?\n/u);
  if (lines.at(-1) === "") lines.pop();
  if (!lines.slice(0, 4).some(line => line.includes("Master Integrated Development Plan v4.1"))) {
    throw Error("Expected the SIRAG V4.1 plan");
  }
  const source = {file:basename(filename), sha256:hash(bytes), lines:lines.length};
  const sections = [];
  const phases = [];
  const mentions = new Map();
  const candidates = [];
  const registryByUrl = new Map();
  for (const row of registry) {
    const ids = registryByUrl.get(row.canonical_url) ?? [];
    ids.push(row.id);
    registryByUrl.set(row.canonical_url, ids);
  }
  let topic = null;
  let inCatalog = false;
  let inPhaseTable = false;
  let inFence = false;
  for (const [index, line] of lines.entries()) {
    const lineNumber = index + 1;
    if (/^\s*```/u.test(line)) inFence = !inFence;
    const heading = !inFence && sectionHeading.exec(line)?.[1];
    if (heading) {
      if (sections.length) sections.at(-1).end = lineNumber - 1;
      sections.push({start:lineNumber, title:heading});
      if (/^EASI-Catalog\b/u.test(heading)) inCatalog = true;
      if (/^30\.\s/u.test(heading)) inCatalog = false;
      if (inCatalog && /^\d{2}_/u.test(heading)) topic = heading;
      if (/^2\.\s+مراحل التنفيذ/u.test(heading)) inPhaseTable = true;
      if (/^2\.1\s/u.test(heading)) inPhaseTable = false;
    }
    if (inPhaseTable && /^\|\s*\d{2}(?:\.\d+)?\s*\|/u.test(line)) {
      const [id, work, acceptance, prerequisites] = line.split("|").slice(1,-1).map(field=>field.trim());
      if (!work || !acceptance || !prerequisites) throw Error("Incomplete phase row at " + lineNumber);
      phases.push({id, origin_line:lineNumber, work, acceptance, prerequisites});
    }
    for (const id of new Set(line.match(requirementId) ?? [])) {
      if (!mentions.has(id)) mentions.set(id, []);
      mentions.get(id).push(lineNumber);
    }
    if (!inCatalog) continue;
    const row = catalogRow.exec(line);
    if (!row) {
      if (/^\|\s*\d+\s*\|/u.test(line)) throw Error(`Malformed Atlas row at line ${lineNumber}`);
      continue;
    }
    const [, number, displayName, atlasId, discoveryUrl] = row;
    if (!topic || Number(number) !== candidates.length + 1 || new URL(discoveryUrl).searchParams.get("id") !== atlasId) {
      throw Error(`Inconsistent Atlas index at line ${lineNumber}`);
    }
    const matches = names => names.filter(name => normalizedName(name) === normalizedName(displayName));
    candidates.push({
      atlas_id:atlasId, title:displayName, discovery_url:discoveryUrl, topic, origin_line:lineNumber,
      overlap_ids:{
        registry_same_discovery_url:registryByUrl.get(discoveryUrl) ?? [],
        sirag_same_normalized_name:matches(sirag),
        gis_same_normalized_name:matches(gis)
      }
    });
  }
  sections.at(-1).end = lines.length;
  const expectedPhases = Array.from({length:35},(_,i)=>String(i).padStart(2,"0"));
  expectedPhases.splice(23,0,"22.1","22.2","22.3");
  if (phases.map(phase=>phase.id).join(",") !== expectedPhases.join(",")) {
    throw Error("V4.1 phase sequence is missing or out of order");
  }
  const catalog = {
    format:"sirag-easi-staging-v1",
    source, comparison:"Exact discovery URL and normalized name only. No upstream identity or functional equivalence inferred.",
    attribution:{
      listing_provider:"Agent Skills Atlas",
      directory_terms:"https://agentskillsatlas.com/licenses/",
      metadata_origin:"ClaudSkills.com — Open Catalog",
      metadata_origin_url:"https://github.com/claudskills/catalog-public",
      metadata_license:"https://creativecommons.org/licenses/by/4.0/",
      selection:"The project supplied the listing selection and topic assignments. SIRAG extracted the titles, IDs, links and locators and added its own overlap and review fields."
    },
    registry_records:registry.length, sirag_names:sirag.length, gis_names:gis.length,
    defaults:{
      upstream_url:null, upstream_path:null, pinned_revision:null, source_access:"DISCOVERY_RECORD_ONLY",
      license_code:"UNVERIFIED", license_text_and_assets:"UNVERIFIED", security_review:"NOT_RUN",
      utility:null, language:null, host_dependencies:null, cost:null, decision:"REFERENCE_ONLY",
      rationale:"Catalog discovery record. Upstream identity, rights and behavior require review.",
      target_requirement:"EASI-01", extracted_knowledge_ids:[], tests:[], acceptance:"NOT_RUN", checked_at:null
    },
    candidates
  };
  const checkedCatalog = inspectAtlasCatalog(catalog);
  if (checkedCatalog.total !== 206 || Object.keys(checkedCatalog.topic_counts).length !== 10) {
    throw Error("V4.1 Atlas staging requires 206 unique IDs in 10 topics");
  }
  return {
    source,
    sections,
    phases,
    identifier_mentions:Object.fromEntries([...mentions].sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0)),
    catalog
  };
}

const skillAuditColumns = [
  "type","id","path","summary","lines","words","role","trigger_quality","overlap_with","progressive_disclosure",
  "size_flag","tools_used","evidence_status","tests","lang_parity","anti_stub","security","upstream","decision","reason"
];
// Roles describe each instruction's main use. Routing and scientific acceptance are separate findings.
const skillRoles = {
  R: new Set([
    "academic-document-indexing","academic-document-quality-assurance","academic-writing-authenticity",
    "arabic-proofreading","cartographic-quality-assurance","chart-analysis","claim-evidence-verification",
    "contradiction-detection","english-proofreading","equation-validation","geospatial-analysis-review",
    "map-analysis","peer-review","scientific-document-intelligence","scientific-review","source-verification",
    "table-analysis","thesis-consistency"
  ]),
  P: new Set([
    "academic-translation","arabic-academic-formatting","arabic-geographic-academic-writing","document-production",
    "field-research","literature-review","publication-ethics","research-feasibility","research-gap-detection",
    "research-planning","research-reproducibility","reviewer-response","scientific-document-architecture",
    "scientific-report-production","scientific-writing","systematic-review","thesis-dissertation-structure"
  ]),
  S: new Set(["research-defense","writing-style-learning"]),
  D: new Set([
    "bibliometrics","cartographic-color-science","cartographic-symbolization","data-preparation","data-source-discovery",
    "geographic-analysis","geospatial-data-inspection","geospatial-engine-selection","hydrological-analysis",
    "local-geospatial-data-discovery","multicriteria-analysis","network-analysis","remote-sensing-analysis",
    "research-tool-generation","scientific-cartography","scientific-data-quality","scientific-map-production",
    "scientific-visualization","spatial-analysis","spatial-methodology-discovery","spatial-statistics",
    "statistical-analysis","terrain-analysis"
  ])
};

function skillsRoles(skillIds) {
  const roles = Object.entries(skillRoles).filter(([,members])=>skillIds.some(id=>members.has(id)));
  return roles.map(([role])=>role).join(" ") || "NOT_REVIEWED";
}

function skillAudit(root) {
  const skills = readSkillNames(join(root,"skills"));
  const rows = [];
  const common = {evidence_status:"NOT_REVIEWED",tests:"NOT_LINKED",
    security:"NOT_REVIEWED",upstream:"NOT_REVIEWED",decision:"PENDING_FUNCTIONAL_REVIEW"};
  const memberships = new Map(skills.map(skill=>[skill,[]]));
  for (const id of Object.keys(routing).sort()) {
    const chosen = new Set(["ar-EG","en","fr"].flatMap(locale=>resolveRoute(id,locale)));
    for (const skill of chosen) {
      if (!memberships.has(skill)) throw Error("Route refers to an unknown skill: " + skill);
      memberships.get(skill).push(id);
    }
    rows.push({...common,type:"route",id,path:"core/role-router/router.mjs",role:skillsRoles([...chosen]),overlap_with:[...chosen].join(" "),
      reason:"Structured route resolves to the listed skill IDs for the three probe locales."});
  }
  for (const id of skills) {
    const path = ["skills",id,"SKILL.md"].join("/");
    const text = readFileSync(join(root,path),"utf8").trimEnd();
    const frontmatter = /^---\r?\n([\s\S]+?)\r?\n---/u.exec(text)?.[1] ?? "";
    const description = /^description:\s*(.+)$/mu.exec(frontmatter)?.[1] ?? "";
    const lines = text.split(/\r?\n/u).length;
    const toolRefs = [...new Set(text.match(/\b(?:sirag_\w+|[\w-]+\.(?:py|mjs))\b/gu) ?? [])];
    rows.push({...common,type:"skill",id,path,summary:description.replace(/^"|"$/gu,""),role:skillsRoles([id]),
      lines,words:text.split(/\s+/u).length,
      trigger_quality:description?"DESCRIPTION_PRESENT":"NO_DESCRIPTION",
      overlap_with:memberships.get(id).join(" "),
      progressive_disclosure:/\]\(\.\.\/|^##\s+Resources\b/mu.test(text)?"RESOURCE_REFS_PRESENT":"NO_REFS_DETECTED",
      size_flag:lines>500?"OVER_500":"",
      tools_used:toolRefs.join(" "),
      lang_parity:/\p{Script=Arabic}/u.test(text)?"ARABIC_SCRIPT_PRESENT":"NOT_DETECTED",
      anti_stub:/\b(?:TODO|NotImplementedError)\b/u.test(text)||!frontmatter?"MANUAL_CHECK":"NO_LITERAL_MARKER",
      reason:"Static fields only. Route memberships do not establish functional duplication."});
  }
  const quote = value=>'"'+String(value??"").replace(/"/gu,'""')+'"';
  return [skillAuditColumns.join(","),...rows.map(row=>skillAuditColumns.map(column=>quote(row[column])).join(","))].join("\n")+"\n";
}

function main([mode, filename, registryPath, siragDir, gisDir]) {
  if (mode === "skills") {
    process.stdout.write(skillAudit(resolve(filename??".")));
    return;
  }
  if (!["index", "catalog"].includes(mode) || !filename) {
    throw Error("Usage: node scripts/v41_plan_inventory.mjs skills [REPO] or index|catalog PLAN [REGISTRY SIRAG_SKILLS GIS_SKILLS]");
  }
  const analysis = planInventory(readFileSync(filename), filename, {
    registry:registryPath ? JSON.parse(readFileSync(registryPath, "utf8")) : [],
    sirag:readSkillNames(siragDir), gis:readSkillNames(gisDir)
  });
  const output = mode === "catalog" ? analysis.catalog : {
    source:analysis.source, sections:analysis.sections, phases:analysis.phases, identifier_mentions:analysis.identifier_mentions
  };
  process.stdout.write(JSON.stringify(output, null, 2) + "\n");
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main(process.argv.slice(2));
}

import {createHash} from "node:crypto";
import {auditSourceReport} from "./academic_rigor.mjs";
import {catalogCandidates, providerCatalogPlan, providerCatalogSearch} from "./geodata_discovery.mjs";

const roles = ["PRODUCER", "CATALOG", "REPOSITORY", "PLATFORM", "API"];
const tiers = ["FREE_OPEN", "FREEMIUM_CONDITIONAL", "PAID_RESTRICTED", "UNKNOWN", "FREE_NO_FEE"];
const verification = ["VERIFIED_LIVE", "DOCUMENTATION_REVIEWED", "CATALOG_RECORD", "UNVERIFIED_IN_SESSION"];
const rights = ["ALLOWED", "PROHIBITED", "CONDITIONAL", "UNKNOWN"];
const digest = /^[0-9a-f]{64}$/u;

function plain(value, label, max = 600) {
  if (typeof value !== "string" || !value.trim() || value.length > max || /[\x00-\x1f\x7f]/u.test(value)) {
    throw Error("Invalid " + label);
  }
  return value.trim();
}

function urlOf(value) {
  const url = new URL(plain(value, "source link", 2500));
  if (!["https:", "http:"].includes(url.protocol) || url.username || url.password) throw Error("Public HTTP(S) link required");
  for (const key of url.searchParams.keys()) {
    if (/token|api[-_]?key|signature|secret|credential|^sig$/i.test(key)) throw Error("Credential-bearing links are unsupported");
  }
  url.hash = "";
  return url;
}

const ar = {
  number: "الرقم", group: "الموضوع", site: "الموقع", link: "الرابط", role: "النوع", product: "البيانات",
  cost: "الإتاحة", rights: "الاستخدام التجاري", check: "حالة التحقق", notes: "حدود التحقق",
  scope: "الهدف والنطاق", methods: "منهج البحث", comparison: "مقارنة المنتجات", index: "فهرس مواقع ومصادر البيانات",
  recommendations: "التوصيات", quota: "الحصة المجانية", rightsSource: "شروط الاستخدام",
  open: "فتح صفحة البيانات", access: ["مجاني ومفتوح", "مجاني بشروط أو بحصة", "مدفوع أو مقيّد", "غير متحقق", "متاح دون رسوم"],
  roles: ["منتج", "فهرس", "مستودع", "منصة", "واجهة API"],
  rightsValues: ["مسموح وفق الرخصة", "غير مسموح", "مشروط", "غير متحقق"],
  verification: ["فُحص الوصول", "راجعت الوثائق", "سجل فهرسة", "غير متحقق في الجلسة"]
};
const en = {
  number: "No.", group: "Topic", site: "Website", link: "Link", role: "Type", product: "Data",
  cost: "Access", rights: "Commercial use", check: "Verification", notes: "Limits",
  scope: "Purpose and scope", methods: "Search method", comparison: "Product comparison", index: "Website and data-source index",
  recommendations: "Recommendations", quota: "Free quota", rightsSource: "Terms of use",
  open: "Open data page", access: ["Free and open", "Free with conditions", "Paid or restricted", "Unverified", "Available without charge"],
  roles: ["Producer", "Catalog", "Repository", "Platform", "API"],
  rightsValues: ["Allowed under license", "Prohibited", "Conditional", "Unverified"],
  verification: ["Live access checked", "Documentation reviewed", "Catalog entry", "Unverified in this session"]
};
const escapeMd = value => String(value ?? "").replace(/[\\`*_[\]<>|]/gu, c => "\\" + c).replace(/[\r\n]+/gu, " ");
const mdLink = (url, label) => `[${label}](<${url.replace(/</gu,"%3C").replace(/>/gu,"%3E").replace(/\|/gu,"%7C")}>)`;
const table = (headers, rows) => [
  "| " + headers.join(" | ") + " |",
  "| " + headers.map(() => "---").join(" | ") + " |",
  ...rows.map(row => "| " + row.join(" | ") + " |")
].join("\n");

export function dataSourceProduct(spec) {
  if (!["table", "report"].includes(spec?.mode) || !Array.isArray(spec.sources) || spec.sources.length > 500) {
    throw Error("Expected a table or report and a bounded source inventory");
  }
  const terms = spec.locale?.startsWith("ar") ? ar : en;
  const title = plain(spec.topic, "data topic");
  const inventory = new Map();
  for (const input of spec.sources) {
    const url = urlOf(input.url);
    const name = plain(input.name, "site name");
    const product = plain(input.product ?? input.data_nature, "data product");
    const topic = plain(input.subdomain ?? title, "source topic");
    const tier = input.tier ?? "UNKNOWN";
    const commercial = input.commercial_use ?? "UNKNOWN";
    const status = input.verification_status ?? "UNVERIFIED_IN_SESSION";
    let catalogRef;
    if (input.catalog_id !== undefined || input.query_sha256 !== undefined) {
      if (typeof input.query_sha256 !== "string" || !digest.test(input.query_sha256)) throw Error("Catalog reference requires a query SHA-256");
      catalogRef = {id:plain(input.catalog_id, "catalog record ID", 300), query_sha256:input.query_sha256};
    }
    const quota = input.free_quota === undefined ? null : plain(input.free_quota, "free quota");
    const termsUrl = input.terms_url === undefined ? null : urlOf(input.terms_url).href;
    if (!roles.includes(input.role) || !tiers.includes(tier) || !rights.includes(commercial) || !verification.includes(status)) throw Error("Invalid source classification");
    if (tier === "FREE_OPEN" && ["PROHIBITED", "CONDITIONAL"].includes(commercial)) throw Error("Restricted commercial rights conflict with free and open classification");
    const key = JSON.stringify([url.href, product.toLocaleLowerCase("en")]);
    const previous = inventory.get(key);
    if (previous) {
      if (previous.tier !== tier || previous.role !== input.role || previous.commercial_use !== commercial ||
        previous.free_quota !== quota || previous.terms_url !== termsUrl) throw Error("Conflicting classifications for a duplicate product");
      previous.topics.add(topic);
      if (catalogRef && !previous.catalog_refs.some(ref=>ref.id===catalogRef.id && ref.query_sha256===catalogRef.query_sha256)) {
        previous.catalog_refs.push(catalogRef);
      }
      continue;
    }
    inventory.set(key, {id:createHash("sha256").update(key).digest("hex").slice(0,16),name,
      url:url.href,site:input.site_url ? urlOf(input.site_url).origin : url.origin,product,topics:new Set([topic]),
      role:input.role,tier,commercial_use:commercial,verification_status:status,free_quota:quota,terms_url:termsUrl,
      catalog_refs:catalogRef?[catalogRef]:[],metadata:input});
  }
  const rows = [...inventory.values()].map(item => ({...item, topics:[...item.topics].sort()}));
  rows.sort((left, right) => left.topics[0].localeCompare(right.topics[0]) ||
    left.name.localeCompare(right.name) || left.product.localeCompare(right.product) || left.url.localeCompare(right.url));
  rows.forEach((row, index) => { row.number = index + 1; });
  const summary = rows.map(({metadata, catalog_refs, ...row}) => catalog_refs.length?{...row,catalog_refs}:row);
  const access = row => terms.access[tiers.indexOf(row.tier)];
  const rightsLabel = row => terms.rightsValues[rights.indexOf(row.commercial_use)];
  const check = row => terms.verification[verification.indexOf(row.verification_status)];
  const base = [terms.number, terms.group, terms.site, terms.link, terms.role, terms.product, terms.cost, terms.rights, terms.check];
  const simple = table(base, rows.map(row => [
    row.number, escapeMd(row.topics.join(" / ")), escapeMd(row.name), mdLink(row.url, terms.open),
    terms.roles[roles.indexOf(row.role)], escapeMd(row.product),
    row.free_quota ? `${access(row)} · ${terms.quota}: ${escapeMd(row.free_quota)}` : access(row),
    row.terms_url ? `${rightsLabel(row)} · ${mdLink(row.terms_url, terms.rightsSource)}` : rightsLabel(row), check(row)
  ]));
  if (spec.mode === "table") return {status:rows.length?"TABLE_READY":"NO_SOURCES_READY", rows:summary, markdown:simple};
  const audit = auditSourceReport({...spec, sources:rows.map(row => ({...row.metadata, name:row.name, url:row.url,
    product:row.product, subdomain:row.topics.join(" / "), tier:row.tier, verification_status:row.verification_status}))});
  if (audit.issues.length) return {status:"BLOCKED_REVIEW", rows:summary, audit};
  const details = rows.map(row => [
    row.number, escapeMd(row.product), escapeMd(row.metadata.coverage), escapeMd(row.metadata.formats),
    escapeMd(row.metadata.license), escapeMd(row.metadata.caveats)
  ]);
  const groups = new Map();
  for (const row of rows) {
    const key = JSON.stringify([row.site,row.name]);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(row);
  }
  const directory = [...groups.values()].map(group => [
    escapeMd(group[0].name), escapeMd([...new Set(group.flatMap(row=>row.topics))].join(" / ")),
    group.map(row=>mdLink(row.url, escapeMd(row.product))).join(" · "),
    [...new Set(group.map(access))].join(" / ")
  ]);
  return {status:"REPORT_ASSEMBLED", rows:summary, audit, markdown:[
    "# " + escapeMd(title),
    ...(spec.summary_text ? [escapeMd(spec.summary_text)] : []),
    ...(spec.scope_text ? ["## " + terms.scope + "\n\n" + escapeMd(spec.scope_text)] : []),
    "## " + terms.methods + "\n\n" + escapeMd(spec.methodology_text),
    simple,
    "## " + terms.comparison + "\n\n" + table([terms.number,terms.product,
      terms === ar ? "التغطية" : "Coverage", terms === ar ? "الصيغ" : "Formats",
      terms === ar ? "الترخيص" : "License", terms.notes], details),
    "## " + terms.notes + "\n\n" + escapeMd(spec.limitations_text),
    ...(spec.recommendations_text ? ["## " + terms.recommendations + "\n\n" + escapeMd(spec.recommendations_text)] : []),
    "## " + terms.index + "\n\n" + table([terms.site,terms.group,terms.link,terms.cost], directory)
  ].join("\n\n")};
}

export async function discoverDataSourceProduct(spec, {search = providerCatalogSearch} = {}) {
  if (!Array.isArray(spec?.topics) || !spec.topics.length || spec.topics.length > 12) throw Error("Supply 1–12 research topics");
  const topics = spec.topics.map(topic => plain(topic, "topic", 200));
  const local = topics.map(topic => ({topic,...catalogCandidates(topic,spec.limit??20)}));
  const requested = spec.provider_queries ?? [];
  if (!Array.isArray(requested) || requested.length > 12) throw Error("Expected bounded public provider queries");
  if (spec.plan_only !== undefined && typeof spec.plan_only !== "boolean") throw Error("plan_only must be Boolean");
  const providers = await Promise.all(requested.map(async (query, index) => {
    const topic = query?.topic ?? (topics.length === 1 ? topics[0] : null);
    const context = {request_index:index, topic:topics.includes(topic)?topic:null};
    if (topic !== null && !topics.includes(topic)) return {...context,status:"INVALID_QUERY",reason:"Provider topic must match an input topic",network_performed:false};
    let plan;
    try { plan=providerCatalogPlan(query?.request); }
    catch (error) { return {...context,status:"INVALID_QUERY",reason:error.message,network_performed:false}; }
    if (spec.plan_only) return {...context,...plan,status:"PLAN_ONLY"};
    try { return {...context,...await search(query.request,query.contract)}; }
    catch { return {...context,...plan,status:"FAILED_OR_BLOCKED"}; }
  }));
  const names = {cmr:"NASA Common Metadata Repository", hdx:"Humanitarian Data Exchange", datacite:"DataCite"};
  const catalogRows = providers.flatMap(provider => provider.status === "METADATA_CANDIDATES" && provider.topic
    ? provider.records.flatMap(record => {
      const title=record.title?.replace(/[\x00-\x1f\x7f]/gu," ").trim();
      return title && record.record_url ? [{name:names[provider.provider],url:record.record_url,product:title,
        subdomain:provider.topic,role:"CATALOG",tier:"UNKNOWN",commercial_use:"UNKNOWN",verification_status:"CATALOG_RECORD",
        catalog_id:record.id,query_sha256:provider.query_sha256}] : [];
    }) : []);
  return {
    status:spec.plan_only?"PLAN_ONLY":"REVIEW_SOURCES",local,providers,catalog_rows:catalogRows,
    next:spec.plan_only?"Approve the exact public query digest before executing a provider request.":
      "Verify the original data page, coverage, access and rights before recommending any dataset. Catalog rows retain unverified access and rights."
  };
}

import {createHash} from "node:crypto";
import {createRequire} from "node:module";
import {readFileSync, realpathSync, statSync} from "node:fs";
import path from "node:path";

const digest = text => createHash("sha256").update(text).digest("hex");
const idPattern = /^[A-Za-z0-9][A-Za-z0-9._:+\/-]{0,127}$/;
const localePattern = /^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$/;

function readBounded(file, maxBytes) {
  const info = statSync(file);
  if (!info.isFile() || info.size > maxBytes) throw Error("CSL profile asset exceeds file limits");
  const bytes = readFileSync(file);
  if (bytes.byteLength > maxBytes) throw Error("CSL profile asset changed while reading");
  return bytes;
}

function xmlAsset(folder, spec, root, ext) {
  if (typeof spec?.file !== "string" || spec.file !== path.basename(spec.file) || !spec.file.endsWith(ext) ||
      typeof spec.sha256 !== "string" || !/^[a-f0-9]{64}$/.test(spec.sha256) || !spec.provenance || !spec.license) {
    throw Error("CSL asset requires a pinned local file, provenance and license metadata");
  }
  const file = realpathSync(path.join(folder, spec.file));
  if (path.dirname(file) !== folder) throw Error("CSL assets must stay in the profile directory");
  const bytes = readBounded(file, 2 * 1024 * 1024);
  const xml = bytes.toString("utf8");
  if (digest(bytes) !== spec.sha256 || /<!DOCTYPE|<!ENTITY/i.test(xml) ||
      !new RegExp(`<${root}(?:\\s|>)`, "i").test(xml)) throw Error("Invalid or changed CSL XML asset");
  return xml;
}

function profileFor(file, styleId, localeId) {
  if (!path.isAbsolute(file) || /^(?:\\\\|\/\/)/.test(file)) throw Error("CSL profile must use a local absolute path");
  const resolved = realpathSync(file);
  const folder = path.dirname(resolved);
  const spec = JSON.parse(readBounded(resolved, 128 * 1024));
  const style = Object.hasOwn(spec.styles ?? {}, styleId) ? spec.styles[styleId] : null;
  if (!style || !Object.hasOwn(spec.locales ?? {}, localeId) || !Object.hasOwn(spec.locales ?? {}, "en-US")) {
    return {reason:"STYLE_OR_LOCALE_NOT_PROVISIONED"};
  }
  const local = createRequire(resolved);
  let engine, version;
  try {
    version = local("citeproc/package.json").version;
    if (version !== spec.engine_version) return {reason:"CSL_ENGINE_VERSION_MISMATCH"};
    engine = local("citeproc");
  } catch (error) {
    if (error.code !== "MODULE_NOT_FOUND") throw error;
    return {reason:"CSL_ENGINE_NOT_INSTALLED"};
  }
  const locales = new Map(Object.entries(spec.locales).map(([name, asset]) => {
    if (!localePattern.test(name)) throw Error("Invalid locale ID");
    return [name, xmlAsset(folder, asset, "locale", ".xml")];
  }));
  const styleXml = xmlAsset(folder, style, "style", ".csl");
  if (/\brel=["']independent-parent["']/i.test(styleXml)) throw Error("Provision the independent style named by the profile");
  return {engine, version, style, styleXml, locales, localeSha256:spec.locales[localeId].sha256};
}

function citationCluster(cluster, items) {
  const {id, note_index: noteIndex = 0, mode, items: entries} = cluster ?? {};
  if (typeof id !== "string" || !idPattern.test(id) || !Number.isSafeInteger(noteIndex) || noteIndex < 0 ||
      !Array.isArray(entries) || !entries.length || entries.length > 64) throw Error("Invalid CSL citation cluster");
  if (mode !== undefined && !["author-only", "suppress-author", "composite"].includes(mode)) throw Error("Invalid CSL citation mode");
  const citationItems = entries.map(entry => {
    if (!items.has(entry.id)) throw Error(`CSL item is missing or excluded: ${entry.id}`);
    const fields = {id:entry.id};
    for (const key of ["locator", "label", "prefix", "suffix"]) {
      if (entry[key] === undefined) continue;
      if (typeof entry[key] !== "string" || entry[key].length > 250 || /[<>\u0000-\u001f]/u.test(entry[key])) {
        throw Error(`Invalid CSL citation ${key}`);
      }
      fields[key] = entry[key];
    }
    return fields;
  });
  return {citationID:id, citationItems, properties:{noteIndex, ...(mode ? {mode} : {})}};
}

export function renderWithCsl(items, request, configuredProfile = process.env.SIRAG_CSL_PROFILE) {
  const {style_id:style, locale, clusters = [], include_uncited = false} = request ?? {};
  if (typeof style !== "string" || !idPattern.test(style) || typeof locale !== "string" || !localePattern.test(locale) ||
      !Array.isArray(clusters) || clusters.length > 2000 || items.length > 5000) throw Error("Invalid CSL format request");
  if (!configuredProfile) return {status:"BLOCKED_EXTERNAL", reason:"CSL_PROFILE_NOT_CONFIGURED", style_id:style, locale};
  const host = profileFor(configuredProfile, style, locale);
  if (host.reason) return {status:"BLOCKED_EXTERNAL", reason:host.reason, style_id:style, locale};

  const table = new Map(items.map(record => [record.id, record]));
  const prepared = clusters.map(cluster => citationCluster(cluster, table));
  if (new Set(prepared.map(cluster => cluster.citationID)).size !== prepared.length) throw Error("Duplicate citation cluster ID");
  const engine = new host.engine.Engine({
    retrieveLocale: tag => host.locales.get(tag) ?? false,
    retrieveItem: id => structuredClone(table.get(String(id))),
  }, host.styleXml, locale, true);
  engine.setOutputFormat("text");
  const pre = [], rendered = new Map();
  const cited = new Set(prepared.flatMap(cluster => cluster.citationItems.map(item => item.id)));
  for (const cluster of prepared) {
    const [metadata, updates] = engine.processCitationCluster(cluster, pre, []);
    if (metadata.citation_errors?.length) throw Error("The CSL engine reported a citation error");
    for (const [index, text] of updates) rendered.set(index, text);
    pre.push([cluster.citationID, cluster.properties.noteIndex]);
  }
  if (!clusters.length) engine.updateItems([...table.keys()]);
  else if (include_uncited) engine.updateUncitedItems([...table.keys()].filter(id => !cited.has(id)));
  if (rendered.size !== prepared.length || prepared.some((_, index) => !rendered.has(index))) {
    throw Error("CSL engine returned an incomplete citation cluster sequence");
  }
  const bibliography = engine.makeBibliography();
  if (bibliography?.[0]?.bibliography_errors?.length) throw Error("The CSL engine reported a bibliography error");
  return {status:"RENDERED_DRAFT_VERIFY_STYLE", engine:"citeproc-js", engine_version:host.version,
    style_id:style, locale, style_sha256:host.style.sha256, locale_sha256:host.localeSha256,
    format:"text", citations:prepared.map((cluster, index) => ({id:cluster.citationID,
      note_index:cluster.properties.noteIndex, text:rendered.get(index)})),
    bibliography:bibliography ? {entries:bibliography[1], entry_ids:bibliography[0].entry_ids} : null};
}

import {spawnSync} from 'node:child_process';
import {existsSync,lstatSync,mkdirSync,mkdtempSync,readFileSync,realpathSync,unlinkSync,writeFileSync} from 'node:fs';
import path from 'node:path';
import {authorize,digest,fingerprint,present,requireThat,runtime} from './contracts.mjs';
import {buildLiteratureTheme} from './evidence.mjs';
import {studyGeography} from './study-geography.mjs';
import {saveSourceCopies,sourceCopyPlan} from './source-copies.mjs';
import {exportReferences,matrixCsv,normalizeDoi,publicLink} from './records.mjs';

const folderName = 'Literature_Review';
const localized = (locale,ar,en) => /^ar(?:-|$)/iu.test(locale) ? ar : en;

function readBasemap(basemap, contract) {
  if (basemap == null) return JSON.parse(readFileSync(new URL('../assets/world-basemap.json',import.meta.url),'utf8'));
  if (!basemap?.path) return basemap;
  authorize(contract,'read');
  const target = basemap.path;
  requireThat(target === contract.basemap_path && path.isAbsolute(target) && !target.startsWith('\\\\') &&
    !target.split(/[\\/]/u).includes('..') && !target.slice(path.parse(target).root.length).includes(':') &&
    path.relative(path.resolve(target),realpathSync(target)) === '', 'Approve the exact local basemap file');
  const info = lstatSync(target);
  requireThat(info.isFile() && !info.isSymbolicLink() && info.size <= 20_000_000, 'Use a regular GeoJSON basemap up to 20 MB');
  const data = JSON.parse(readFileSync(target,'utf8').replace(/^\uFEFF/u,''));
  requireThat(data.type === 'FeatureCollection' && Array.isArray(data.features) && data.features.length <= 350 &&
    /^\w{1,50}$/u.test(basemap.country_property ?? 'ISO_A2'), 'Bounded GeoJSON FeatureCollection and an ISO alpha-2 field required');
  const field = basemap.country_property ?? 'ISO_A2';
  return {...basemap,features:data.features.map(feature=>({country:feature.properties?.[field],geometry:feature.geometry}))};
}

function projectDirectory(options) {
  const supplied = options.project_root;
  authorize(options.contract,'write');
  requireThat(typeof supplied === 'string' && supplied === options.contract.project_root && path.isAbsolute(supplied) &&
    !supplied.startsWith('\\\\') && !supplied.split(/[\\/]/u).includes('..') && !supplied.slice(path.parse(supplied).root.length).includes(':'),
  'Approve the exact local project directory');
  const root = path.resolve(supplied);
  requireThat(root !== path.parse(root).root && lstatSync(root).isDirectory() && path.relative(root,realpathSync(root)) === '',
    'Use an existing project directory without links');
  const destination = path.join(root,folderName);
  try { mkdirSync(destination); }
  catch (err) { if (err.code !== 'EEXIST') throw err; }
  requireThat(lstatSync(destination).isDirectory() && path.relative(destination,realpathSync(destination)) === '',
    'Literature_Review may not be a symlink or junction');
  return destination;
}

function docx(directory, spec, paragraph, bibliography, context) {
  const builder = runtime('scripts/rigor_to_docx.py');
  if (!existsSync(builder)) return 'BUILDER_UNAVAILABLE';
  const py = process.env.LRA_PYTHON ?? process.env.SIRAG_PYTHON ?? (process.platform === 'win32' ? 'python' : 'python3');
  if ((process.env.LRA_PYTHON || process.env.SIRAG_PYTHON) && !path.isAbsolute(py)) return 'PYTHON_PATH_UNAVAILABLE';
  const input = path.join(directory,'.document-input.json');
  const output = path.join(directory,'literature-review.docx');
  const language = /^ar(?:-|$)/iu.test(spec.locale ?? '') ? 'ar' : 'en';
  const rtlParagraph = text => language === 'ar' ? text.replace(/\[\d+\]|[−-]\d+(?:\.\d+)?/gu,value=>`\u2066${value}\u2069`) : text;
  const sections = [{id:'literature',heading:spec.title,level:1,content_reviewed:true,blocks:[{kind:'paragraph',text:rtlParagraph(paragraph)}]}];
  if (context) sections.push({id:'research-gap',heading:localized(language,'الفجوة وسؤال البحث المقترح','Proposed gap and research question'),level:2,
    content_reviewed:true,blocks:[{kind:'paragraph',text:context.gap},{kind:'paragraph',text:spec.question}]});
  sections.at(-1).blocks.push({kind:'ref_heading',text:localized(language,'المراجع','References')},...bibliography.map(text => ({kind:'reference',text})));
  writeFileSync(input,JSON.stringify({creation_approved:true,content_approved:true,delivery_mode:'draft',genre:'literature-review',
    title:spec.title,show_document_title:false,title_page:false,toc:false,page_number_footer:false,language,sections}),{flag:'wx',mode:0o600});
  try {
    const result = spawnSync(py,['-B',builder,input,output],{encoding:'utf8',timeout:35000,windowsHide:true});
    if (result.status === 0 && existsSync(output)) return 'CREATED';
    if (existsSync(output)) unlinkSync(output);
    return 'RUNTIME_OR_DEPENDENCIES_UNAVAILABLE';
  } finally { unlinkSync(input); }
}

export async function completeLiteratureTheme(spec, options, deps = {}) {
  const theme = buildLiteratureTheme(spec);
  if (options == null || theme.status !== 'PASS') return theme;
  const locale = spec.locale ?? 'en';
  const geography = studyGeography(options.study_locations ?? [],spec.ledger,readBasemap(options.basemap,options.contract));
  const copyPlan = sourceCopyPlan(options.source_copies,theme.references,options.contract);
  const bibliographyRecords = theme.references.map(ref => ({...ref,verification_status:'REVIEWED_SOURCE',
    publication_status:'CURRENT_NO_KNOWN_NOTICE',authors:(ref.authors ?? []).map(author=>typeof author === 'string' ? {literal:author} : author)}));
  const exports = exportReferences(bibliographyRecords,{csl_style:'ieee'});
  const bibliography = exports.rendered_bibliography.entries;
  const citationNumbers = new Map(theme.paragraph.citation_ids.map((id,i)=>[id,i+1]));
  requireThat(bibliography.length === bibliographyRecords.length,'Every reviewed citation must render');
  const paragraph = theme.paragraph.text.replace(/\[@([^\]\s]+)\]/gu,(_match,id)=>`[${citationNumbers.get(id)}]`);
  const context = options.context;
  const claimIds = new Set(theme.claims.map(row=>row.claim_id));
  if (context) requireThat([context.synthesis,context.gap,context.search_coverage].every(text=>present(text) && text.length <= 4000) &&
    Array.isArray(context.claim_ids) && context.claim_ids.length > 0 && context.claim_ids.every(id=>claimIds.has(id)) &&
    Array.isArray(context.next_steps) && context.next_steps.length <= 8 && context.next_steps.every(text=>present(text) && text.length <= 600),
    'Research context requires scoped synthesis, gap, coverage, reviewed claim IDs and a bounded list of proposed steps');
  const directory = mkdtempSync(path.join(projectDirectory(options),'review-'));
  const files = {};
  const save = (name,data) => {
    const full = path.join(directory,name);
    if (files[name]) { requireThat(files[name] === digest(data),'File digest mismatch'); return; }
    writeFileSync(full,data,{flag:'wx',mode:0o600});
    files[name] = digest(data);
  };
  if (copyPlan.some(row=>row.status === 'AUTHORIZED_DOWNLOAD')) mkdirSync(path.join(directory,'sources'),{mode:0o700});
  const copies = await saveSourceCopies(copyPlan,save,deps.fetchPdf);
  const sources = theme.references.map(ref => {
    const doi = normalizeDoi(ref.doi), copy = copies.find(row=>row.source_id === ref.id);
    return {id:ref.id,title:ref.title,year:ref.year,doi,url:publicLink(ref.url) ?? (doi ? `https://doi.org/${encodeURI(doi)}` : null),
      copy:copy ?? {status:'LINK_ONLY'}};
  });
  const areas = new Map(geography.study_areas.map(row=>[row.study_id,row]));
  const studies = theme.study_rows.map(row=>({...row,location:areas.get(row.study_id)}));
  const csv = studies.flatMap(study => study.evidence.map(link => {
    const claim = theme.claims.find(row=>row.claim_id === link.claim_id);
    const source = sources.find(row=>row.id === link.source_id);
    return {study:study.study_id,reference:source.title,claim:claim.text,stance:link.stance,locator:link.locator,
      source:source.url,doi:source.doi,access:link.access_level,support_summary:link.summary,design:study.design,appraisal:study.appraisal,
      coverage:study.location.coverage.map(({scope,countries,place,locator})=>({scope,countries,place,locator}))};
  }));
  const mdTitle = localized(locale,'المراجع','References');
  const gapHeading = localized(locale,'الفجوة وسؤال البحث المقترح','Proposed gap and research question');
  const proposal = context ? `\n\n## ${gapHeading}\n\n${context.gap}\n\n${spec.question}` : '';
  save('literature-review.md',`# ${theme.title}\n\n${paragraph}${proposal}\n\n## ${mdTitle}\n\n${bibliography.join('\n\n')}\n`);
  save('evidence-matrix.csv','\uFEFF' + matrixCsv(csv,['study','reference','claim','stance','locator','source','doi','access','support_summary','design','appraisal','coverage']));
  save('references.ris',exports.ris);
  const shapes = geography.study_areas.flatMap(study=>study.coverage.filter(row=>row.geometry).map(row=>({
    type:'Feature',geometry:row.geometry,properties:{study_id:study.study_id,scope:row.scope,countries:row.countries,
      place:row.place,source_id:row.source_id,study_locator:row.locator,geometry_source:row.geometry_source}})));
  if (shapes.length) save('study-coverage.geojson',JSON.stringify({type:'FeatureCollection',features:shapes}) + '\n');
  const documentStatus = docx(directory,spec,paragraph,bibliography,context);
  if (documentStatus === 'CREATED') files['literature-review.docx'] = digest(readFileSync(path.join(directory,'literature-review.docx')));
  const packet = {schema_version:1,locale,title:theme.title,question:theme.question,review_sha256:theme.input_sha256,
    objective_id:theme.objective_id,decision:theme.decision,claims:theme.claims,studies,sources,geography,
    document_status:documentStatus,geometry_export:shapes.length > 0, ...(context ? {context:{synthesis:context.synthesis,gap:context.gap,search_coverage:context.search_coverage,
      claim_ids:context.claim_ids,next_steps:context.next_steps}} : {})};
  save('review-record.json',JSON.stringify(packet,null,2) + '\n');
  const template = readFileSync(new URL('../assets/researcher-index.html',import.meta.url),'utf8');
  save('index.html',template.replace('/* REVIEW_PACKET */',()=>JSON.stringify(packet).replace(/</gu,'\\u003c')));
  const packageSha = fingerprint(files);
  save('manifest.json',JSON.stringify({status:'COMPLETE',files,package_sha256:packageSha},null,2) + '\n');
  return {...theme,package:{status:copies.some(copy=>copy.status !== 'SAVED') || documentStatus !== 'CREATED' || geography.issues.length ? 'PARTIAL' : 'PASS',
    folder:path.relative(options.project_root,directory).split(path.sep).join('/'),index:'index.html',package_sha256:packageSha,
    document_status:documentStatus,source_copies:copies,geography_issues:geography.issues,
    geography_status:geography.countries.length || geography.study_areas.some(row=>row.coverage.some(area=>area.geometry)) ? 'DOCUMENTED_COVERAGE' : 'NO_VERIFIED_MAPPABLE_COVERAGE'}};
}

import assert from 'node:assert/strict';
import test from 'node:test';
import {checkIdentity, citationNetwork, exportReferences, importReferences, matrixCsv, migrateCsv, parseCsv, publicLink,
  reconcileRecords, screening} from '../scripts/records.mjs';
import {appraisalProfile, assembleChapter, auditEvidence, buildLiteratureTheme, checkAppraisals, checkExtractions, compareReviews,
  fixedEffect, gapMatrix, thematicSynthesis} from '../scripts/evidence.mjs';
import {chapterFixture, fileId, fileSha, fixedFixture, flowFixture, ledgerFixture, literatureThemeFixture, primary} from './fixtures.mjs';

const original = {route:'A',title:'رسالة أصلية',external_id:'a',year:2012,authors:['باحث']};
const checked = {...original,locator:'title page',checked_at:'2026-12-14'};
test('E10 supplied thesis without DOI is identified from the local evidence', () => {
  const r=checkIdentity({...original,local_id:'thesis123'},{...checked,local_id:'thesis123',kind:'local'});
  assert.equal(r.identity_status,'verified');assert.equal(r.verification_scope,'LOCAL_DOCUMENT_ONLY');
});
test('identifier checks do not grant claim support', () => assert.equal(checkIdentity({...original,doi:'10.0000/a'},{...checked,doi:'10.0000/a'}).claim_support,'unreviewed'));
test('year mismatch retained even when DOI matches', () => assert.deepEqual(checkIdentity({...original,doi:'10.0000/a'},
  {...checked,doi:'10.0000/a',year:2018}).conflicts,['year']));
test('bare metadata remains unverified', () => assert.equal(checkIdentity(original,{...checked,year:null}).identity_status,'unverified'));
test('E11 duplicate DOI results keep two discovery records with one report', () => {
  const r=reconcileRecords([{...original,doi:'10.0000/B'},{...original,doi:'https://doi.org/10.0000/b',route:'B'}]);
  assert.equal(r.reports.length,1);assert.equal(r.discoveries.length,2);
});
test('different title on the same DOI held for review', () => assert.equal(reconcileRecords([{...original,doi:'10.0000/a'},
  {...original,doi:'10.0000/a',route:'B',title:'اختلاف'}]).collisions.length,1));
test('preprint and article with different IDs remain related candidates', () => {
  const r=reconcileRecords([{...original,doi:'10.0000/a',version:'preprint'},{...original,doi:'10.0000/b',route:'B',version:'published'}]);
  assert.equal(r.reports.length,2);assert.equal(r.candidates.length,1);
});
test('same ISBN does not collapse chapters', () => assert.equal(reconcileRecords([{...original,isbn:'978-0-00'},
  {...original,isbn:'978-0-00',route:'B',title:'second'}]).reports.length,2));
test('repeat import is idempotent', () => assert.equal(reconcileRecords([original,original]).discoveries.length,1));
test('changing scan order preserves stable report IDs', () => {
  const rows=[original,{...original,external_id:'b'}];
  assert.deepEqual(reconcileRecords(rows).reports.map(row=>row.report_id).sort(),reconcileRecords(rows.reverse()).reports.map(row=>row.report_id).sort());
});
for (const [type,value] of Object.entries({file:'file:///C:/research',loopback:'https://127.0.0.1/a',
  credentials:'https://user:password@archive.org/a',signature:'https://archive.org/a?signature=private',
  intranet:'https://books.internal/a',javascript:'javascript:alert(1)'})) test('share denies '+type+' link', () => assert.equal(publicLink(value),null));
test('normal publisher URL retains public locator', () => assert.equal(publicLink('https://www.example.org/read?id=42'),'https://www.example.org/read?id=42'));
test('CSV parses BOM, UTF-8, embedded line breaks and escaped quote', () => assert.equal(parseCsv('\uFEFFtitle,note\r\n"أ,ب","one\n""two"""')[0].note,'one\n"two"'));
test('CSV short row rejected', () => assert.throws(()=>parseCsv('one,two\nx'),/count/));
test('CSV unclosed quote rejected', () => assert.throws(()=>parseCsv('one\n"x'),/Unclosed/));
test('formula-like values sanitized on spreadsheet export', () => assert.ok(matrixCsv([{title:' =SUM(1,2)'}],['title']).includes("' =SUM")));
test('CSV found prototype header stays literal', () => assert.equal(parseCsv('__proto__,a\nobserved,x')[0].__proto__,'observed'));
for (const [kind, csv, expected] of [
  ['studies','study_id,title,legacy\ns,كتاب,note',{id:'s',title:'كتاب'}],
  ['evidence','id,claim_text,page\ne,claim,4',{id:'e',claim:'claim',locator:'4'}],
  ['screening','decision_id,stage,decision\nx,full_text,exclude',{id:'x',stage:'full_text',decision:'exclude'}],
  ['manifest','file_id,hash\nf,a',{id:'f',sha256:'a'}],
  ['search','search_id,exact_query\ns,رياضيات OR حساب',{id:'s',query:'رياضيات OR حساب'}],
]) test('migration maps and preserves '+kind, () => {
  const row=migrateCsv(csv,kind).rows[0]; assert.deepEqual(row.mapped,expected);assert.equal(Object.keys(row.original).length,csv.split('\n')[0].split(',').length);
});
test('legacy missing locator reported rather than invented', () => assert.deepEqual(migrateCsv('id,claim\ne,claim','evidence').rows[0].missing,['locator']));
test('RIS preserves custom tags and continuation', () => {
  const row=importReferences('ris','TY  - THES\nTI  - رسالة\nN1  - سطر\n تكملة\nZZ  - raw\nER  -').original[0];
  assert.deepEqual(row.ZZ,['raw']);assert.match(row.N1[0],/تكملة/);
});
test('RIS unfinished record refused', () => assert.throws(()=>importReferences('ris','TY  - JOUR\nTI  - مقال'),/Unterminated/));
test('BibTeX Unicode content and nested braces preserved', () => {
  const r=importReferences('bibtex','@book{ar,title={كتاب {عربي}},author={أحمد and Marie Curie},year=2020}').records[0];
  assert.equal(r.title,'كتاب {عربي}');assert.equal(r.authors.length,2);
});
test('BibTeX directives are preserved as supplied', () => assert.equal(importReferences('bibtex',
  '@string{ref="Title"}\n@article(a,title=ref)').original[0].directive,true));
test('duplicate BibTeX fields fail', () => assert.throws(()=>importReferences('bibtex','@book{k,title={a},title={b}}'),/Duplicate/));
test('CSL issued date and original language retained', () => {
  const r=importReferences('csl','[{"id":"ar","title":"بحث français","issued":{"date-parts":[[2025]]}}]').records[0];
  assert.equal(r.title,'بحث français');assert.equal(r.year,2025);
});
test('CSV missing title remains in the issues ledger', () => assert.equal(importReferences('csv','id,title\na,').issues[0].reason,'MISSING_TITLE'));
test('E23 multilingual RIS, BibTeX and CSL preserve title through import', () => {
  const out=exportReferences([primary]);
  for (const [format,content] of [['ris',out.ris],['bibtex',out.bibtex],['csl',JSON.stringify(out.csl)]]) {
    assert.equal(importReferences(format,content).records[0].title,primary.title);
  }
});
test('E17 ambiguous author name stays unmerged and missing edges stay visible', () => {
  const g=citationNetwork([{id:'A',authors:[{family:'A'}],cites:['B','missing']},{id:'B',authors:[{family:'A'}]}]);
  assert.equal(g.author_counts.length,0);assert.deepEqual(g.observed_internal_links,[{source:'A',target:'B'}]);
  assert.deepEqual(g.external_cited_ids,['missing']);
});
test('bibliometric count refuses duplicate work IDs', () => assert.throws(()=>citationNetwork([{id:'A'},{id:'A'}]),/Unique/));

test('E14 reports and studies reconcile with separately unobtained report', () => {
  const {counts}=screening(flowFixture());assert.equal(counts.studies_included,2);assert.equal(counts.reports_included,1);
  assert.equal(counts.reports_not_retrieved,1);assert.equal(counts.duplicates,1);
});
test('unknown screening retrieval count remains null', () => {
  const flow=flowFixture();flow.searches[0].retrieved_count=null;assert.equal(screening(flow).counts,null);
});
for (const [label, edit, error] of [
  ['accounting',flow=>flow.searches[0].retrieved_count=0,/accounting mismatch/],
  ['exclusion reason',flow=>delete flow.records[2].reason,/reason required/],
  ['retrieval attempt',flow=>delete flow.reports[1].attempt_locator,/attempt evidence/],
  ['orphan study',flow=>flow.studies.push({id:'s3',identity_basis:'different'}),/Unlinked/],
]) test('screen rejects bad '+label, () => {const flow=flowFixture();edit(flow);assert.throws(()=>screening(flow),error);});
test('pending report emitted to review queue', () => {
  const flow=flowFixture();flow.reports[1].status='retrieval_pending';assert.deepEqual(screening(flow).queue,['p2']);
});
test('supplied inspected passage meets locator gate', () => assert.equal(auditEvidence(ledgerFixture()).status,'PASS'));
for (const [label, edit, code] of [
  ['E12 abstract numerical detail',(g,e)=>{g.claims[0].scope='abstract-statement';g.claims[0].claim_kind='numeric-detail';e.access_level='abstract';},'UNVERIFIED_EVIDENCE'],
  ['E12 unreviewed OCR',g=>g.assets[0].blocks[0].unreviewed_ocr=true,'UNVERIFIED_EVIDENCE'],
  ['metadata-only evidence',(g,e)=>e.access_level='metadata','UNVERIFIED_EVIDENCE'],
  ['metadata-only report',g=>g.reports[0].access_level='metadata','UNVERIFIED_EVIDENCE'],
  ['invented quotation',(g,e)=>e.evidence_text='invented','UNVERIFIED_EVIDENCE'],
  ['invented physical page',(g,e)=>e.locator='PDF physical page 99','UNVERIFIED_EVIDENCE'],
  ['wrong file hash',(g,e)=>e.file_sha256='f'.repeat(64),'UNVERIFIED_EVIDENCE'],
  ['unrelated study',(g,e)=>e.study_id='missing','UNVERIFIED_EVIDENCE'],
  ['unreviewed stance',(g,e)=>e.reviewed=false,'NO_SUPPORTING_EVIDENCE'],
  ['E13 retracted report',g=>g.reports[0].update_status='retracted','UNVERIFIED_EVIDENCE'],
  ['uncleared update',g=>g.reports[0].update_status='corrected','UNVERIFIED_EVIDENCE'],
  ['outside section',g=>g.claims[0].section_id='outside','CLAIM_SCOPE'],
  ['duplicate link',(g,e)=>g.claims[0].evidence.push(e),'DUPLICATE_EVIDENCE'],
  ['unqualified conflict',(g,e)=>g.claims[0].evidence.push({...e,stance:'qualifies'}),'CONFLICT_REQUIRES_QUALIFICATION'],
]) test('evidence flags '+label, () => {
  const g=ledgerFixture();edit(g,g.claims[0].evidence[0]);assert.ok(auditEvidence(g).issues.some(issue=>issue.code===code));
});
test('E15 contrary and null outcomes remain visible', () => {
  const g=ledgerFixture(), e=g.claims[0].evidence[0];g.claims[0].uncertainty='Context differs';
  g.claims[0].evidence.push({...e,stance:'null'},{...e,stance:'contradicts'});
  const row=thematicSynthesis(g).themes.comparisons[0];assert.equal(row.by_stance.null[0].locator,e.locator);assert.equal(row.by_stance.contradicts.length,1);
});
test('E18 GIS profile includes CRS, season and spatial leakage', () => {
  assert.ok(['crs','season','spatial_leakage'].every(field=>appraisalProfile('geography','simulation').extraction_fields.includes(field)));
});
test('E19 historical appraisal is contextual', () => assert.equal(appraisalProfile('history','historical').instrument_candidate,'source provenance and contextual criticism'));
test('historical design cannot use RoB 2', () => assert.ok(checkAppraisals([{appraisal_id:'a',study_id:'study-1',instrument:'RoB 2'}],ledgerFixture()).issues.some(i=>i.issue==='DESIGN_MISMATCH')));
test('unreported quantity cannot be entered as zero', () => {
  const g=ledgerFixture(), row={extraction_id:'e',study_id:'study-1',report_id:'report-1',file_id:fileId,
    field:'sample',value_status:'NR',value:0,extraction_method:'fixture',uncertainty:'unreported'};
  assert.ok(checkExtractions([row],g.studies,g.reports,g.assets).issues.some(i=>i.issue==='MISSING_VALUE_STATE'));
});
test('numeric extraction requires a unit', () => {
  const g=ledgerFixture(), entry={...g.claims[0].evidence[0],extraction_id:'e',field:'effect',value_status:'OBSERVED',value:2,extraction_method:'fixture'};
  assert.ok(checkExtractions([entry],g.studies,g.reports,g.assets).issues.some(i=>i.issue==='UNVERIFIED_LOCATOR_OR_VALUE'));
});
test('numeric extraction matches the declared source token, including Arabic and French decimal conventions', () => {
  const g=ledgerFixture(), block=g.assets[0].blocks[0];
  block.text='أبلغ الباحث عن ١٫٥ نقطة. Le score rapporté est 1,5.';
  const entry={...g.claims[0].evidence[0],extraction_id:'e',field:'effect',value_status:'OBSERVED',value:1.5,unit:'points',
    evidence_text:'أبلغ الباحث عن ١٫٥ نقطة.',extraction_method:'literal'};
  const check=row=>checkExtractions([row],g.studies,g.reports,g.assets);
  assert.equal(check(entry).status,'PASS');
  assert.ok(check({...entry,value:15}).issues.some(issue=>issue.issue==='VALUE_NOT_OBSERVED_AT_LOCATOR'));
  assert.equal(check({...entry,evidence_text:'Le score rapporté est 1,5.',value_locale:'fr-FR'}).status,'PASS');
  assert.equal(check({...entry,evidence_text:'Le score rapporté est 1,5.',value:1}).status,'PARTIAL');
});
test('appraisal must remain bound to the study report and reviewer domain', () => {
  const g=ledgerFixture(), link=g.claims[0].evidence[0];
  const appraisal={...link,appraisal_id:'one',instrument:'design-appropriate qualitative appraisal',instrument_version:'project-method-v1',
    reason:'Observation is bounded to this sample',judgment:'context-dependent',domain:'applicability',assessor_kind:'fixture'};
  assert.equal(checkAppraisals([appraisal],g).status,'PASS');
  assert.ok(checkAppraisals([appraisal,{...appraisal,appraisal_id:'two',report_id:'other'}],g).issues
    .some(issue=>issue.issue==='APPRAISAL_SOURCE_UNBOUND'));
});
test('transformation must carry original value', () => {
  const g=ledgerFixture(), entry={...g.claims[0].evidence[0],extraction_id:'e',field:'effect',value_status:'OBSERVED',value:2,unit:'points',
    extraction_method:'fixture',transformation:{method:'scaling'}};
  assert.ok(checkExtractions([entry],g.studies,g.reports,g.assets).issues.some(i=>i.issue==='UNTRACEABLE_TRANSFORMATION'));
});
test('gap validator disallows universal absence claim', () => assert.throws(()=>gapMatrix({gaps:[{gap_type:'time',statement:'لا توجد أي دراسة'}],ledger:ledgerFixture(),searches:[]}),/bounded gap/));
test('unexecuted search makes gap partial', () => {
  const gap={gap_type:'time',statement:'Coverage limited in the sample',suggested_question:'Does it replicate?',limitations:'One corpus',
    search_scope:'provided corpus',search_ids:['q'],supporting_claim_ids:['claim-1']};
  assert.equal(gapMatrix({gaps:[gap],ledger:ledgerFixture(),searches:[{search_id:'q',status:'NOT_RUN'}]}).status,'PARTIAL');
});
test('E22 correction flags dependent claim and preserves preceding hash', () => {
  const before={...ledgerFixture(),project_id:'p',cutoff:'2026-01-01'};
  const after=structuredClone(before);after.cutoff='2026-12-14';after.reports[0].update_status='corrected';
  const r=compareReviews(before,after);assert.deepEqual(r.review_claim_ids,['claim-1']);assert.notEqual(r.before_sha256,r.after_sha256);
});
test('review update refuses reversed dates', () => assert.throws(()=>compareReviews({project_id:'p',cutoff:'2026-01-01'},{project_id:'p',cutoff:'2025-01-01'}),/dated versions/));
test('E30 unused references gate chapter', () => {const c=chapterFixture();c.references.push({...primary,id:'other'});assert.equal(assembleChapter(c).markdown,null);});
test('E30 unsupported claim gates chapter', () => {const c=chapterFixture();c.ledger.claims[0].evidence=[];assert.equal(assembleChapter(c).status,'PARTIAL');});
test('inline missing citation leaves explicit parity issue', () => {
  const c=chapterFixture();c.paragraphs[0].text='No citation';assert.ok(assembleChapter(c).issues.some(i=>i.code==='INLINE_CITATION_MISMATCH'));
});
test('valid Arabic chapter includes its bibliography', () => assert.match(assembleChapter(chapterFixture()).markdown,/## المراجع/));
test('chapter refuses unregistered prose even when all declared evidence and citations are valid', () => {
  const chapter = chapterFixture();
  chapter.paragraphs[0].text += ' وتصلح النتيجة لجميع المدارس.';
  const result = assembleChapter(chapter);
  assert.equal(result.markdown, null);
  assert.ok(result.issues.some(issue => issue.code === 'UNREGISTERED_PARAGRAPH_TEXT'));
});

const rejectedThemes = [
  ['missing appraisal', spec => spec.appraisals.pop(), 'THEME_APPRAISAL_REQUIRED'],
  ['wrong DOI', spec => { spec.identity_observations[0].doi = '10.0000/other'; }, 'THEME_REFERENCE_IDENTITY'],
  ['wrong link without DOI', spec => { spec.identity_observations[1].url = 'https://example.org/other'; }, 'THEME_REFERENCE_IDENTITY'],
  ['missing locator', spec => { spec.ledger.claims[0].evidence[0].locator = 'صفحة غير موجودة'; }, 'UNVERIFIED_EVIDENCE'],
  ['claim edited after review', spec => { spec.ledger.claims[0].claim_text += ' في كل الأقاليم.'; }, 'THEME_EXACT_CLAIM_REVIEW_REQUIRED'],
  ['underlying report was only an abstract', spec => { spec.ledger.reports[0].access_level = 'abstract'; }, 'THEME_INSPECTED_TEXT_REQUIRED'],
  ['overstated access', spec => { spec.ledger.assets[0].inspected_scope = 'partial'; }, 'THEME_INSPECTED_TEXT_REQUIRED'],
  ['counter finding omitted from final text', spec => spec.ledger.claims.pop(), 'THEME_COUNTER_FINDING_NOT_WRITTEN'],
];
for (const [label, mutate, code] of rejectedThemes) {
  test(`literature theme with ${label} returns no paragraph or research decision`, () => {
    const spec = literatureThemeFixture();
    mutate(spec);
    const result = buildLiteratureTheme(spec);
    assert.equal(result.status, 'PARTIAL');
    assert.equal(result.markdown, null);
    assert.equal(result.paragraph, null);
    assert.equal(result.decision, null);
    assert.ok(result.issues.some(issue => issue.code === code));
  });
}
test('fixed effect known answer and sensitivity', () => {
  const r=fixedEffect(fixedFixture());assert.equal(r.estimate,2);assert.equal(r.Q,2);assert.equal(r.I2_percent,50);
  assert.ok(Math.abs(r.standard_error-Math.sqrt(0.5))<1e-10);assert.deepEqual(r.leave_one_out.map(row=>row.estimate),[3,1]);
});
for (const [slot,value] of [['unit','%'],['outcome','other'],['contrast','B minus A'],['effect_measure','OR'],['design','historical'],
  ['timepoint','year 4'],['variance',0],['variance',Infinity],['estimate',NaN],['file_sha256','unknown'],
  ['study_id','s0'],['independent_group_id','g0'],['dependence_reviewed',false]]) test('E16 pooling refuses '+slot+' '+String(value), () => {
  const spec=fixedFixture();spec.effects[1][slot]=value;assert.equal(fixedEffect(spec).fallback,'NARRATIVE_SYNTHESIS');
});

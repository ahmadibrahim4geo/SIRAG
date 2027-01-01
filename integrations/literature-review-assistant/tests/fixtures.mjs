export const local = {source_policy:'PROVIDED_ONLY',network_policy:'DENY',mode:'EXECUTE_LOCAL',
  permissions:{read:true,extract:true,index:true,write:true,copy:true,export:true,share:true}};
export const query = 'open peer feedback in education';
export const publicContract = {...local,source_policy:'PUBLIC_DISCOVERY',network_policy:'ALLOW',mode:'EXECUTE_AUTHORIZED_REMOTE',
  public_query:query,query_contains_private_data:false,approved_providers:['crossref','europe_pmc'],
  permissions:{public_discovery:true,send_query:true}};
export const fileSha = 'a'.repeat(64);
export const fileId = 'sha256:' + fileSha;
export const title = 'الدراسات السابقة';
export const statement = 'تختلف نتائج التغذية الراجعة بين الصفوف.';
export const primary = {id:'source-1', title:'دراسة تعليمية اصطناعية', year:2023, authors:[{family:'عبد الله',given:'أحمد'}],
  verification_status:'REVIEWED_SOURCE', publication_status:'NOT_APPLICABLE_REVIEWED'};
export function ledgerFixture() {
  const quote = 'فرق مُلاحظ بين مجموعتين في العينة الاصطناعية.';
  const locator = 'body paragraph 1';
  return {sections:['literature'],reports:[{report_id:'report-1',canonical_source_id:primary.id,title_original:primary.title,
    identity_status:'verified',update_status:'not_applicable',access_level:'partial',file_ids:[fileId]}],
    studies:[{study_id:'study-1',design:'qualitative',linked_report_ids:['report-1']}],
    assets:[{file_id:fileId,sha256:fileSha,inspected_scope:'partial',blocks:[{locator,text:quote}]}],
    claims:[{claim_id:'claim-1',claim_text:statement,section_id:'literature',theme:'comparisons',
      evidence:[{study_id:'study-1',report_id:'report-1',file_id:fileId,file_sha256:fileSha,locator,evidence_text:quote,
        stance:'supports',access_level:'partial',reviewed:true,verified_by_kind:'synthetic-test',support_summary:'Fixture statement'}]}]};
}
export function chapterFixture() {
  return {section_id:'literature',title,locale:'ar-EG',ledger:ledgerFixture(),references:[primary],
    paragraphs:[{id:'p1',text:statement + ' [@source-1]',citation_ids:['source-1'],claim_ids:['claim-1']}]};
}

export function literatureThemeFixture() {
  const section_id = 'sec-2';
  const field = 'تحقق مكاني';
  const records = [
    {key:'a', doi:'10.0000/sirag-synthetic-a', claim:'أفادت الدراسة التجريبية الأولى بارتباط الغطاء النباتي بانخفاض حرارة السطح.', access:'full'},
    {key:'b', url:'https://example.org/sirag-synthetic-b', claim:'لم ترصد الدراسة التجريبية الثانية ارتباطًا واضحًا بين الغطاء النباتي وحرارة السطح.', access:'partial'},
    {key:'c', url:'https://example.org/sirag-synthetic-c', claim:'ملخص تجريبي عن حرارة السطح.', access:'abstract'},
  ].map((row, index) => {
    const title = `دراسة مصطنعة للاختبار ${row.key.toUpperCase()}`;
    const reference = {id:`source-${row.key}`, title, authors:[{family:'باحث تجريبي'}], year:2024,
      ...(row.doi ? {doi:row.doi} : {url:row.url})};
    const study_id = `study-${row.key}`, report_id = `report-${row.key}`, file_id = `asset-${row.key}`;
    const sha256 = String(index + 1).repeat(64), locator = row.access === 'abstract' ? 'الملخص' : 'ص 4، النتائج';
    const study = {study_id, design:'simulation', linked_report_ids:[report_id], relevance_reason:'يفحص نفس متغيرات المحور التجريبي.'};
    const report = {report_id, canonical_source_id:reference.id, title_original:title, identity_status:'verified',
      update_status:'not_applicable', access_level:row.access, file_ids:[file_id]};
    const asset = {file_id, sha256, inspected_scope:row.access, blocks:[{locator, text:row.claim},
      {locator:'ص 3، التحقق', text:field}]};
    const evidence = {study_id, report_id, file_id, file_sha256:sha256, locator, evidence_text:row.claim,
      stance:'supports', access_level:row.access, reviewed:true, reviewed_claim_text:row.claim,
      verified_by_kind:'synthetic-test', support_summary:'صيغت النتيجة على قدر النص المصطنع.'};
    const claim = {claim_id:`claim-${row.key}`, claim_text:row.claim, section_id, evidence:[evidence]};
    const appraisal = {appraisal_id:`appraisal-${row.key}`, study_id, report_id, file_id, file_sha256:sha256,
      locator:'ص 3، التحقق', assessor_kind:'synthetic-test', domain:'analysis', instrument_version:'fixture-1',
      instrument:'validation and reproducibility appraisal', judgment:index ? 'يتطلب توضيحًا' : 'مقروء', reason:field};
    const observation = {...reference, report_id, author:'باحث تجريبي', locator:'سجل اختبار مصطنع',
      checked_at:'2026-12-14', update_status:'not_applicable'};
    return {reference, study, report, asset, claim, appraisal, observation};
  });
  const [first, second] = records;
  first.claim.uncertainty = 'الارتباط غير متسق بين الدراستين التجريبيتين.';
  first.claim.evidence.push({...second.claim.evidence[0], stance:'contradicts', reviewed_claim_text:first.claim.claim_text});
  return {question:'ما مدى اتساق العلاقة بين الغطاء النباتي وحرارة السطح؟', objective_id:'OBJ-01',
    section_id, title:'الغطاء النباتي وحرارة السطح (اختبار مصطنع)', locale:'ar-EG', decision_kind:'validate-locally',
    references:records.map(row => row.reference), identity_observations:records.map(row => row.observation),
    appraisals:[first.appraisal, second.appraisal], ledger:{sections:[section_id], claims:[first.claim, second.claim],
      studies:records.map(row => row.study), reports:records.map(row => row.report), assets:records.map(row => row.asset)}};
}
export function flowFixture() {
  return {protocol_id:'protocol-1',criteria_version:'v1',searches:[{id:'q1',source:'fixture',date:'2026-12-14',kind:'other',query:'synthetic',retrieved_count:4}],
    records:[{id:'r1',search_id:'q1',decision:'seek_report',report_id:'p1',reviewed:true,reviewer:'fixture'},
      {id:'r2',search_id:'q1',decision:'seek_report',report_id:'p2',reviewed:true,reviewer:'fixture'},
      {id:'r3',search_id:'q1',decision:'exclude',reason:'Wrong design',reviewed:true,reviewer:'fixture'},
      {id:'r4',search_id:'q1',decision:'duplicate',duplicate_of:'r1',reason:'same report',reviewed:true}],
    reports:[{id:'p1',status:'included',reviewer:'fixture',full_text_reviewed:true,full_text_locator:'test page 1',study_ids:['s1','s2']},
      {id:'p2',status:'not_retrieved',reason:'Unavailable',attempt_locator:'test log 1'}],
    studies:[{id:'s1',identity_basis:'sample A'},{id:'s2',identity_basis:'sample B'}]};
}
export function fixedFixture() {
  return {model:'fixed-effect',rationale:'Common fixture estimand',compatibility_reviewed:true,effects:[1,3].map((estimate,index) => ({
    estimate,variance:1,study_id:'s'+index,independent_group_id:'g'+index,outcome:'fixture outcome',unit:'points',
    contrast:'A minus B',design:'matched design',effect_measure:'mean difference',timepoint:'week 1',
    dependence_reviewed:true,locator:'section results',file_sha256:fileSha}))};
}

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

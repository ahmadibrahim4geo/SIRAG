import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdirSync,mkdtempSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {planReview} from '../scripts/contracts.mjs';
import {appraisalProfile,assembleChapter,checkExtractions,thematicSynthesis} from '../scripts/evidence.mjs';
import {checkIdentity,exportReferences,importReferences,reconcileRecords} from '../scripts/records.mjs';
import {local} from './fixtures.mjs';

// Original synthetic witness text. These cases exercise the pipeline, not disciplinary accuracy.
const cases = [
  ['education','qualitative','ar','استخدمت العينة تمرينًا صفيًا واحدًا.','learners','narrative'],
  ['education','cohort','en','The fixture used a two-school cohort.','institution','rapid'],
  ['history','historical','ar','النص في النسخة المخصصة للتجربة مؤرخ تفصيليًا.','archive','qualitative'],
  ['history','historical','fr','Le document comporte une note de provenance.','edition','chapter'],
  ['engineering','simulation','en','The two algorithms used the same validation set.','algorithm_version','integrative'],
  ['engineering','simulation','fr','Le simulateur consigne le jeu de validation.','dataset','narrative'],
  ['geography','simulation','ar','سجلت العينة الاصطناعية الدقة المكانية والموسم.','season','narrative'],
  ['geography','simulation','en','The handling of spatial leakage is described in the fixture.','crs','audit'],
  ['health','randomized-intervention','en','The fixture records a prespecified timepoint.','outcome','rapid'],
  ['health','diagnostic-accuracy','ar','سجل المثال معيار المقارنة في موضع منفصل.','population','narrative'],
  ['economics','cohort','en','The test sample uses a declared denominator.','denominator','update'],
  ['economics','qualitative','fr','Les entretiens pilotes situent la comparaison.','population','narrative'],
];
const python=process.env.LRA_PYTHON ?? process.env.SIRAG_PYTHON ?? 'python';
const available=spawnSync(python,['-c','import sqlite3']).status===0;
const cli=fileURLToPath(new URL('../scripts/lra.mjs',import.meta.url));

function inventory(directory) {
  const input={contract:{...local,source_root:directory},spec:{root:directory,custody_id:'six-fields-fixture',include_text:true}};
  const processResult=spawnSync(process.execPath,[cli,'inventory','-'],{input:JSON.stringify(input),encoding:'utf8'});
  assert.equal(processResult.status,0,processResult.stderr);
  return JSON.parse(processResult.stdout).files[0];
}

for (const [index, scenario] of cases.entries()) test('discipline end-to-end '+(index+1)+' '+scenario[0]+' '+scenario[2],
  {skip:!available&&'Python required for custody pipeline'},t=>{
    const [discipline,design,locale,passage,field,type]=scenario;
    const root=mkdtempSync(path.join(tmpdir(),'lra-discipline-'));
    t.after(()=>rmSync(root,{recursive:true,force:true}));
    const folder=path.join(root,'provided');mkdirSync(folder);
    writeFileSync(path.join(folder,'fixture.md'),passage,'utf8');
    const asset=inventory(folder);
    assert.equal(asset.blocks[0].text,passage);
    const protocol=planReview({question:passage,discipline,review_type:type,locales:{output:locale,search:[locale],sources:[locale]}});
    const title=(locale==='ar'?'سجل تجريبي ':'Synthetic record ')+(index+1);
    const imported=importReferences('csl',JSON.stringify([{id:'fixture-'+index,title,author:[{literal:'Test Fixture'}],
      issued:{'date-parts':[[2020+index%5]]},language:locale}]));
    const [{report_id}]=reconcileRecords(imported.records).reports;
    const reference={id:'fixture-'+index,title,authors:[{literal:'Test Fixture'}],year:2020+index%5,
      verification_status:'REVIEWED_SOURCE',publication_status:'NOT_APPLICABLE_REVIEWED'};
    const identity=checkIdentity({...reference,local_id:asset.file_id},{...reference,local_id:asset.file_id,
      kind:'local',locator:'synthetic manifest',checked_at:'2026-12-14'});
    const studies=[{study_id:'study-'+index,design,linked_report_ids:[report_id]}];
    const reports=[{report_id,canonical_source_id:reference.id,title_original:title,identity_status:identity.identity_status,
      update_status:'not_applicable',access_level:'partial',file_ids:[asset.file_id]}];
    const evidence={study_id:studies[0].study_id,report_id,file_id:asset.file_id,file_sha256:asset.sha256,locator:asset.blocks[0].locator,
      evidence_text:passage,stance:'supports',access_level:'partial',reviewed:true,verified_by_kind:'synthetic-test',support_summary:'Fixture literal'};
    const extracted={...evidence,extraction_id:'ex-'+index,field,value:passage,value_status:'OBSERVED',extraction_method:'fixture literal'};
    assert.equal(checkExtractions([extracted],studies,reports,[asset]).status,'PASS');
    assert.ok(appraisalProfile(discipline,design).extraction_fields.includes(field));
    const claim={claim_id:'claim-'+index,claim_text:passage,section_id:'literature',evidence:[evidence]};
    const ledger={sections:['literature'],claims:[claim],reports,studies,assets:[asset]};
    assert.equal(thematicSynthesis(ledger).status,'PASS');
    const chapter=assembleChapter({section_id:'literature',title,locale,ledger,references:[reference],paragraphs:[
      {id:'p',text:passage+' [@'+reference.id+']',citation_ids:[reference.id],claim_ids:[claim.claim_id]}]});
    assert.equal(chapter.status,'PASS');
    assert.equal(exportReferences([reference]).csl[0].title,title);
    assert.equal(protocol.project.discipline,discipline);
  });

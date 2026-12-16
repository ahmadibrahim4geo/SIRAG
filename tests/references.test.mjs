import test from "node:test";
import {normalizeReference,exportReferences,restoreReferenceExport,renderCslBibliography,citationNetwork,reviewLedger} from "../scripts/references.mjs";
function assert(x){if(!x)throw Error("assertion failed")}
function rejects(f){try{f();return false}catch{return true}}
test("multilingual-reference-export",()=>{const a=exportReferences([{id:"A",title:"الأمطار في مصر",authors:[{family:"أحمد",given:"علي"}],year:2020,language:"ar",verification_status:"VERIFIED_METADATA",doi:"https://doi.org/10.1234/Synthetic"}]);assert(a.csl[0].title==="الأمطار في مصر"&&a.csl[0].DOI==="10.1234/synthetic"&&a.ris.includes("TI  - الأمطار")&&a.bibtex.includes("الأمطار"))});
test("unverified-and-retracted",()=>{const a={id:"A",title:"Synthetic",authors:[],year:2020};const x=exportReferences([a,{...a,id:"B",verification_status:"VERIFIED_METADATA",publication_status:"RETRACTED"},{...a,id:"C",verification_status:"VERIFIED_METADATA"}]);assert(x.excluded.length===2&&x.accepted[0].id==="C"&&x.csl[0].DOI===undefined);assert(rejects(()=>normalizeReference({...a,title:"Line\nInjected"})))});
test("bibliometric-network",()=>{const x=citationNetwork([{id:"A",year:2020,authors:[{orcid:"fixture-id"}],cites:["B","outside","B"]},{id:"B",year:2021,authors:[{orcid:"fixture-id"},{family:"Same name"}]}]);assert(x.works===2&&x.author_counts.length===1&&x.author_counts[0].works===2&&x.observed_internal_links.length===1&&x.external_cited_ids[0]==="outside")});
test("screening-ledger",()=>{const x=reviewLedger([{id:"A",decision:"include",stage:"full_text",full_text_reviewed:true},{id:"B",decision:"duplicate",duplicate_of:"A",reason:"same work"},{id:"C",decision:"exclude",stage:"title_abstract",reason:"outside scope"},{id:"D",decision:"pending"}]);assert(x.reconciled&&x.counts.identified===4&&x.counts.included===1&&x.counts.pending===1);assert(rejects(()=>reviewLedger([{id:"A",decision:"include",stage:"title_abstract"}])))});
test("csl-bibliography-rendering",()=>{const recs=[{id:"R1",title:"Aquifer Response",authors:[{family:"Ali",given:"Hassan"}],year:2024,venue:"Hydrogeology Journal",verification_status:"VERIFIED_METADATA",doi:"10.1007/s10040-024-0001"},{id:"R2",title:"Retracted Claim",authors:[{family:"Bad"}],year:2023,verification_status:"VERIFIED_METADATA",publication_status:"RETRACTED"}];const apa=renderCslBibliography(recs,{style:"apa"});assert(apa.count===1&&apa.excluded.length===1&&apa.text.includes("Ali, H. (2024). Aquifer Response."));const ieee=exportReferences(recs,{csl_style:"ieee"}).rendered_bibliography;assert(ieee.entries[0].startsWith("[1] Ali, Hassan")&&ieee.style==="ieee");const ar=renderCslBibliography([{id:"AR1",title:"جغرافية المياه",authors:[{family:"إبراهيم",given:"أحمد"}],year:2025,verification_status:"REVIEWED_SOURCE"}],{style:"arabic_academic"});assert(ar.text.includes("إبراهيم، أحمد (2025)."))});
test("ris-bibtex-csl-roundtrip-sidecar",()=>{
  const records=[
    {id:"J1",kind:"article-journal",title:"Water Balance",authors:[{family:"Ali",given:"H."}],year:2024,venue:"HESS",volume:28,issue:"3",pages:"10–20",doi:"10.5194/hess-28-10-2024",issn:"1607-7938",language:"en",verification_status:"VERIFIED_METADATA"},
    {id:"T1",kind:"thesis",title:"نظم المياه",authors:[{family:"محمود",given:"طارق"}],year:2023,institution:"جامعة القاهرة",genre:"أطروحة دكتوراه",language:"ar",verification_status:"REVIEWED_SOURCE"}
  ];
  const exported=exportReferences(records,{include_roundtrip_sidecar:true});
  for(const fmt of ["ris","bibtex","csl"]){
    const restored=restoreReferenceExport({format:fmt,content:exported[fmt],sidecar:exported.roundtrip_sidecar,expected_sidecar_sha256:exported.roundtrip_sidecar_sha256});
    assert(restored.status==="RESTORED_EXPORT_DRAFT_REVIEW_REQUIRED"&&restored.records.length===2&&restored.records[1].institution==="جامعة القاهرة");
  }
  assert(rejects(()=>restoreReferenceExport({format:"ris",content:exported.ris.replace("Water Balance","Tampered"),sidecar:exported.roundtrip_sidecar,expected_sidecar_sha256:exported.roundtrip_sidecar_sha256})));
});

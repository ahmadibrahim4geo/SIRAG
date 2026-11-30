// Descriptive, bounded components; explicit assumptions. Never a calibrated risk or causal model.
const finite=Number.isFinite;
const number=(x,max=1e15)=>finite(x)&&x>=0&&x<=max;
const id=x=>typeof x==="string"&&x.length>0&&x.length<=100;
function unique(rows,key){if(!Array.isArray(rows)||!rows.length||rows.length>10000||rows.some(r=>!id(r[key]))||new Set(rows.map(r=>r[key])).size!==rows.length)throw Error("Unique bounded IDs required")}
export function rusle(factors,units){
 if(units?.R!=="MJ mm ha-1 h-1 yr-1"||units?.K!=="Mg h MJ-1 mm-1"||units?.LS!=="dimensionless"||units?.C!=="dimensionless"||units?.P!=="dimensionless")throw Error("Explicit compatible annual SI factor units required");
 if(!["R","K","LS","C","P"].every(k=>number(factors?.[k],1e9)))throw Error("Finite nonnegative documented factors required");
 const value=factors.R*factors.K*factors.LS*factors.C*factors.P;
 return {estimated_soil_loss:value,units:"Mg ha-1 yr-1",method:"RUSLE factor product",limitations:"Long-term average sheet/rill soil loss only; factor calibration and applicability not established; no gully erosion, deposition, sediment delivery or flood risk."}
}
export function populationDistribution(rows){
 unique(rows,"id");if(rows.some(r=>!number(r.population)||!finite(r.area_km2)||r.area_km2<=0||r.area_km2>1e12))throw Error("Nonnegative population and positive km2 areas required");
 const p=rows.reduce((s,r)=>s+r.population,0),a=rows.reduce((s,r)=>s+r.area_km2,0);if(p<=0)throw Error("Positive regional population required");
 const results=rows.map(r=>({id:r.id,density_per_km2:r.population/r.area_km2,population_share:r.population/p,area_share:r.area_km2/a}));
 if(results.some(r=>!finite(r.density_per_km2)))throw Error("Density overflow");
 return {results,total_population:p,total_area_km2:a,regional_density_per_km2:p/a,hoover_index:.5*results.reduce((s,r)=>s+Math.abs(r.population_share-r.area_share),0),limitations:"Aggregate units must be nonoverlapping with matched date/boundaries; scale and MAUP matter. Hoover is relative to area, not social inequality."}
}
export function efficiency(rows,inputUnit,outputUnit){
 unique(rows,"id");if(!id(inputUnit)||!id(outputUnit)||rows.some(r=>!number(r.input)||!number(r.output)))throw Error("Comparable nonnegative input/output and explicit units required");
 return {results:rows.map(r=>({id:r.id,ratio:r.input===0?null:r.output/r.input,status:r.input===0?"UNDEFINED_ZERO_INPUT":"DESCRIPTIVE"})),units:outputUnit+" per "+inputUnit,limitations:"Simple ratio only, not DEA, causal effectiveness or quality."}
}
export function capacityAllocation(demand,facilities,allocations,unit){
 unique(demand,"id");unique(facilities,"id");if(!id(unit)||demand.some(r=>!number(r.amount))||facilities.some(r=>!number(r.capacity))||!Array.isArray(allocations)||allocations.length>100000)throw Error("Explicit comparable demand, capacity and unit required");
 const d=new Map(demand.map(r=>[r.id,{total:r.amount,used:0}])),f=new Map(facilities.map(r=>[r.id,{total:r.capacity,used:0}]));
 const pairs=new Set();for(const r of allocations){const a=d.get(r.demand_id),b=f.get(r.facility_id),k=JSON.stringify([r.demand_id,r.facility_id]);if(!a||!b||!number(r.amount)||r.eligible!==true||pairs.has(k))throw Error("Unique eligible allocation pairs required");pairs.add(k);a.used+=r.amount;b.used+=r.amount;if(a.used>a.total+1e-8||b.used>b.total+1e-8)throw Error("Demand double counted or capacity exceeded")}
 return {unit,demand:[...d].map(([id,x])=>({id,served:x.used,unserved:Math.max(0,x.total-x.used)})),facilities:[...f].map(([id,x])=>({id,used:x.used,remaining:Math.max(0,x.total-x.used)})),limitations:"Audits supplied allocations; does not assign demand or infer eligibility, capacity, time or optimization."}
}
export function singleSite(demand,candidates,unit){
 unique(demand,"id");unique(candidates,"id");if(!id(unit)||demand.some(r=>!number(r.weight))||demand.reduce((s,r)=>s+r.weight,0)<=0)throw Error("Positive aggregate demand and explicit cost unit required");
 const results=candidates.map(c=>{if(typeof c.eligible!=="boolean"||!Array.isArray(c.costs)||c.costs.length!==demand.length||c.costs.some(x=>x!==null&&!number(x)))throw Error("Eligibility and aligned costs required");if(!c.eligible)return{id:c.id,status:"INELIGIBLE",total_cost:null};if(c.costs.some((x,i)=>x===null&&demand[i].weight>0))return{id:c.id,status:"UNREACHABLE_DEMAND",total_cost:null};const v=c.costs.reduce((s,x,i)=>s+(x??0)*demand[i].weight,0);return{id:c.id,status:"FEASIBLE",total_cost:v}});
 const ok=results.filter(r=>r.total_cost!==null);const best=ok.length?Math.min(...ok.map(x=>x.total_cost)):null;
 return{results,best_sites:ok.filter(x=>Math.abs(x.total_cost-best)<=Math.max(1e-9,Math.abs(best)*1e-12)).map(x=>x.id),unit:unit+" × demand weight",limitations:"Single facility minimum weighted cost with all positive demand reachable; no multi-site, capacity or budget model."}
}
export function equityGroups(rows,minimumGroupSize){
 unique(rows,"id");if(!Number.isSafeInteger(minimumGroupSize)||minimumGroupSize<2||rows.some(r=>!Number.isSafeInteger(r.population)||!Number.isSafeInteger(r.covered)||r.population<0||r.covered<0||r.covered>r.population))throw Error("Aggregate population and coverage counts plus privacy threshold required");
 return{results:rows.map(r=>r.population<minimumGroupSize?{id:r.id,status:"SUPPRESSED",coverage_share:null}:{id:r.id,status:"DESCRIPTIVE",coverage_share:r.covered/r.population}),limitations:"Aggregate descriptive share only; no causal inequity, significance or guarantee of privacy under overlapping group queries."}
}
export function precipitationAnomaly(baseline,observed,period){
 if(!Array.isArray(baseline)||baseline.length<30||baseline.length>200||!id(period)||!number(observed)||baseline.some(r=>!Number.isInteger(r.year)||r.period!==period||!number(r.precip_mm))||new Set(baseline.map(r=>r.year)).size!==baseline.length)throw Error("At least 30 unique comparable complete reference periods in mm required");
 const ys=baseline.map(r=>r.year).sort((a,b)=>a-b);if(ys.at(-1)-ys[0]+1!==ys.length)throw Error("Reference years must be consecutive");
 const mean=baseline.reduce((s,r)=>s+r.precip_mm/baseline.length,0);if(mean===0)throw Error("Zero precipitation normal");
 return {normal_mm:mean,anomaly_mm:observed-mean,percent_of_normal:100*observed/mean,reference_years:[ys[0],ys.at(-1)],period,limitations:"Descriptive precipitation anomaly, not SPI/SPEI, drought classification, hydrological or agricultural drought."}
}
export function urbanGrowth(before,after,urbanCode,cellAreaM2,alignedEqualAreaConfirmed){
 if(alignedEqualAreaConfirmed!==true||!Number.isSafeInteger(urbanCode)||!finite(cellAreaM2)||cellAreaM2<=0||!Array.isArray(before)||!Array.isArray(after)||!before.length||before.length!==after.length||before.length>100000||[...before,...after].some(x=>x!==null&&!Number.isSafeInteger(x)))throw Error("Aligned equal-area harmonized class cells and explicit urban code required");
 let gain=0,loss=0,stable=0,other=0,missing=0;for(let i=0;i<before.length;i++){const a=before[i],b=after[i];if(a===null||b===null){missing++;continue}if(a===urbanCode&&b===urbanCode)stable++;else if(a===urbanCode)loss++;else if(b===urbanCode)gain++;else other++}
 return{gain_cells:gain,loss_cells:loss,stable_urban_cells:stable,stable_other_cells:other,missing_cells:missing,before_urban_km2:(stable+loss)*cellAreaM2/1e6,after_urban_km2:(stable+gain)*cellAreaM2/1e6,net_urban_change_km2:(gain-loss)*cellAreaM2/1e6,limitations:"Paired valid support only. Classification error and boundary comparability need independent validation; not urban sprawl or causal land-use change."}
}
export function temporalPanel(rows,periods,unit,comparableSupport){
 if(comparableSupport!==true||!Array.isArray(rows)||!rows.length||rows.length>100000||!Array.isArray(periods)||periods.length<2||periods.length>100||periods.some(x=>!id(x))||new Set(periods).size!==periods.length||!id(unit))throw Error("Explicit ordered periods, common spatial support and unit required");
 const m=new Map();for(const r of rows){if(!id(r.id)||!periods.includes(r.period)||r.unit!==unit||r.value!==null&&(!finite(r.value)||Math.abs(r.value)>1e100))throw Error("Invalid panel row");if(!m.has(r.id))m.set(r.id,new Map());const z=m.get(r.id);if(z.has(r.period))throw Error("Duplicate space-time key");z.set(r.period,r.value)}
 return{results:[...m].map(([id,z])=>{const v=periods.map(p=>z.get(p)??null);return{id,values:v,missing:v.filter(x=>x===null).length,first_last_change:v[0]===null||v.at(-1)===null?null:v.at(-1)-v[0]}}),periods,unit,limitations:"Descriptive panel, no interpolation, trend significance, temporal/spatial dependence model or causal inference."}
}
export function landsat89Quality(qaPixel,qaRadsat,product){
 if(product!=="LANDSAT_8_9_C2_L2"||!Array.isArray(qaPixel)||!Array.isArray(qaRadsat)||!qaPixel.length||qaPixel.length!==qaRadsat.length||qaPixel.length>100000||[...qaPixel,...qaRadsat].some(x=>x!==null&&(!Number.isSafeInteger(x)||x<0||x>65535)))throw Error("Explicit Landsat 8/9 C2 L2 aligned uint16 QA arrays required");
 return{valid:qaPixel.map((x,i)=>x===null||qaRadsat[i]===null?null:(x&63)===0&&qaRadsat[i]===0),pixel_excluded_bits:[0,1,2,3,4,5],radsat_policy:"Exclude any nonzero QA_RADSAT conservatively",limitations:"Conservative fill/cloud/dilated cloud/cirrus/shadow/snow/radiometric mask. Water retained; no aerosol/ST uncertainty or confidence-bit screening; verify product metadata."}
}

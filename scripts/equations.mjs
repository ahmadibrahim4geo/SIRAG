export function safeEquation(id,vars){
 if(!vars||typeof vars!=="object"||Array.isArray(vars))throw Error("Named numeric variables required");
 const get=(k,min=-Infinity,max=Infinity)=>{const v=vars[k];if(!Number.isFinite(v)||v<min||v>max||Math.abs(v)>1e100)throw Error("Invalid or missing "+k);return v};
 const pos=k=>{const v=get(k,0);if(!v)throw Error("Positive "+k+" required");return v};
 const arr=(k,min=0,max=Infinity)=>{const a=vars[k];if(!Array.isArray(a)||a.length===0)throw Error("Non-empty numeric array "+k+" required");for(const x of a)if(!Number.isFinite(x)||x<min||x>max||Math.abs(x)>1e100)throw Error("Invalid array value in "+k);return a};
 let value,units,formula,warning=null;
 switch(id){
 case "population-density":value=get("population",0)/pos("area_km2");units="persons/km²";formula="P/A";break;
 case "population-growth-percent":value=(get("last_population",0)-pos("first_population"))/pos("first_population")*100;units="%";formula="100(P1-P0)/P0";break;
 case "population-annual-growth":value=(Math.pow(get("last_population",0)/pos("first_population"),1/pos("years"))-1)*100;units="%/year";formula="100((P1/P0)^(1/t)-1)";break;
 case "natural-increase-rate":value=1000*(get("births",0)-get("deaths",0))/pos("midyear_population");units="per 1000 persons per declared period";formula="1000(B-D)/P";break;
 case "crude-birth-rate":value=1000*get("births",0)/pos("midyear_population");units="births/1000 persons per declared period";formula="1000B/P";break;
 case "crude-death-rate":value=1000*get("deaths",0)/pos("midyear_population");units="deaths/1000 persons per declared period";formula="1000D/P";break;
 case "service-per-thousand":value=1000*get("services",0)/pos("population");units="service units/1000 persons";formula="1000S/P";break;
 case "dependency-ratio":value=100*(get("young",0)+get("old",0))/pos("working_age");units="dependents/100 working-age persons";formula="100(Y+O)/W";break;
 case "percentage-point-change":value=get("last_percent",0,100)-get("first_percent",0,100);units="percentage points";formula="p1-p0";break;
 case "area-percent":{const a=get("part_km2",0),b=pos("total_km2");if(a>b)throw Error("Part exceeds total");value=a/b*100;units="%";formula="100Apart/Atotal";break}
 case "drainage-density":value=get("stream_length_km",0)/pos("basin_area_km2");units="km/km²";formula="L/A";break;
 case "stream-frequency":value=get("stream_count",0)/pos("basin_area_km2");units="streams/km²";formula="N/A";break;
 case "form-factor":value=pos("basin_area_km2")/pos("basin_length_km")**2;units="dimensionless";formula="A/L²";break;
 case "circularity-ratio":value=4*Math.PI*pos("basin_area_km2")/pos("perimeter_km")**2;if(value>1+1e-8)throw Error("Area/perimeter inconsistent");units="dimensionless";formula="4πA/P²";break;
 case "elongation-ratio":value=2*Math.sqrt(pos("basin_area_km2")/Math.PI)/pos("basin_length_km");units="dimensionless";formula="2sqrt(A/π)/L";break;
 case "relief-ratio":{const h=get("max_elev_m")-get("min_elev_m");if(h<0)throw Error("Inverted elevation range");value=h/(1000*pos("basin_length_km"));units="dimensionless";formula="(Hmax-Hmin)/(1000Lkm)";break}
 case "bifurcation-ratio":value=get("lower_order_count",0)/pos("higher_order_count");units="dimensionless";formula="Nu/Nu+1";break;
 case "runoff-volume":value=get("runoff_depth_mm",0)*get("area_km2",0)*1000;units="m³";formula="depth_mm × area_km² × 1000";break;
 case "temperature-celsius-kelvin":value=get("celsius",-273.15)+273.15;units="K";formula="C+273.15";break;
 case "temperature-kelvin-celsius":value=get("kelvin",0)-273.15;units="°C";formula="K-273.15";break;
 case "temperature-range":{let a=get("max_c"),b=get("min_c");if(a<b)throw Error("Inverted extremes");value=a-b;units="°C difference";formula="Tmax-Tmin";break}
 case "rainfall-depth-from-volume":value=get("volume_m3",0)/(pos("area_km2")*1000);units="mm";formula="V/(1000A)";break;
 case "gdp-per-capita":value=get("gdp")/pos("population");units="declared currency/person";formula="GDP/P";break;
 case "slope-percent":value=100*get("rise_m")/pos("run_m");units="%";formula="100rise/run";break;
 case "slope-degrees":value=Math.atan2(get("rise_m"),pos("run_m"))*180/Math.PI;units="degrees";formula="atan2(rise,run)×180/π";break;
 case "location-quotient":{const rs=get("regional_sector",0),rt=pos("regional_total"),ns=pos("national_sector"),nt=pos("national_total");if(rs>rt||ns>nt||rs>ns||rt>nt)throw Error("H-A08 Input contradiction: regional/sector part exceeds total");value=(rs/rt)/(ns/nt);units="dimensionless ratio";formula="(E_ir/E_r)/(E_in/E_n)";break}
 case "herfindahl-hirschman-index":{const s=arr("shares",0),scale=vars.scale==="percent"?100:1,sum=s.reduce((a,b)=>a+b,0);if(Math.abs(sum-scale)>(scale===100?2:0.02))throw Error(`HHI shares must sum near ${scale} (got ${sum})`);value=s.reduce((a,b)=>a+b*b,0);units=scale===100?"index [0,10000]":"index [0,1]";formula="Σ s_i²";break}
 case "huff-retail-probability":{const atts=arr("attractions",0),dists=arr("distances",1e-12),beta=pos("beta"),idx=Number.isInteger(vars.target_index)?vars.target_index:0;if(atts.length!==dists.length||idx<0||idx>=atts.length)throw Error("Matched attractions/distances arrays and valid target_index required");const nums=atts.map((a,i)=>a/Math.pow(dists[i],beta)),den=nums.reduce((x,y)=>x+y,0);if(den<=0)throw Error("Positive total gravity pull required");value=nums[idx]/den;units="probability [0,1]";formula="(S_j / D_ij^β) / Σ_k (S_k / D_ik^β)";break}
 case "smr-standardized-mortality":{const obs=get("observed_cases",0),exp=pos("expected_cases"),mult=vars.multiplier!==undefined?pos("multiplier"):1;value=mult*(obs/exp);units=mult===100?"SMR (%)":"SMR ratio";formula=mult===100?"100 × (O / E)":"O / E";if(obs<20)warning="H-A02 Small-number instability: O < 20 observed cases; apply Empirical Bayes smoothing and confidence intervals.";break}
 case "two-step-floating-catchment":{const sup=arr("step1_supplies",0),dem=arr("step1_demand_sums",1e-12);if(sup.length!==dem.length)throw Error("Matched step1_supplies and step1_demand_sums required");value=sup.reduce((acc,s,i)=>acc+s/dem[i],0);units="supply per demand within threshold d0";formula="Σ_{j in d<=d0} (S_j / Σ_{k in d<=d0} P_k)";break}
 case "dissimilarity-index":{const a=arr("group_a_counts",0),b=arr("group_b_counts",0);if(a.length!==b.length)throw Error("Matched tract count arrays required");const totA=a.reduce((x,y)=>x+y,0),totB=b.reduce((x,y)=>x+y,0);if(totA<=0||totB<=0)throw Error("Positive group totals required");value=0.5*a.reduce((acc,ai,i)=>acc+Math.abs(ai/totA-b[i]/totB),0);units="dimensionless [0,1]";formula="0.5 × Σ |a_i/A - b_i/B|";warning="Check MAUP spatial unit sensitivity alongside Dissimilarity Index.";break}
 case "polsby-popper-compactness":{const area=pos("area_m2"),per=pos("perimeter_m");value=4*Math.PI*area/(per*per);if(value>1+1e-6)throw Error("Isoperimetric violation: Polsby-Popper > 1 indicates inconsistent metric units");if(value>1)value=1;units="dimensionless (0,1]";formula="4πA / P²";warning="H-A04: Compute in equal-area CRS and pair with MAUP redistricting sensitivity tests.";break}
 case "aridity-index-unesco":{value=get("precipitation_mm",0)/pos("pet_mm");units="dimensionless (P/PET)";formula="P / PET";break}
 case "ndsi-snow-index":{const g=get("green",0),sw=get("swir",0),den=g+sw;if(den<=0)throw Error("Positive Green + SWIR reflectance required");value=(g-sw)/den;units="dimensionless [-1,1]";formula="(Green - SWIR) / (Green + SWIR)";warning="H-A21: Apply cloud and topographic shadow masks before mapping seasonal snow/ice.";break}
 case "shoreline-epr-rate":{const d=get("distance_m"),dt=pos("years_elapsed");value=d/dt;units="m/yr";formula="Δd / Δt";if(vars.rmse_m!==undefined&&Number.isFinite(vars.rmse_m)&&Math.abs(d)<=vars.rmse_m)warning="H-A13 Uncertainty warning: shoreline shift lies within cumulative georeferencing RMSE.";break}
 case "coastal-vulnerability-index":{const varsList=["a","b","c","d","e","f"].map(k=>get(k,1,5));const prod=varsList.reduce((x,y)=>x*y,1);value=Math.sqrt(prod/6);units="CVI rank index";formula="sqrt((a·b·c·d·e·f)/6)";break}
 case "shannon-landscape-diversity":{const areas=arr("class_areas",0).filter(x=>x>0);if(areas.length===0)throw Error("At least one positive class area required");if(areas.length===1){value=0}else{const tot=areas.reduce((x,y)=>x+y,0);value=-areas.reduce((acc,a)=>{const p=a/tot;return acc+p*Math.log(p)},0)}units="nats";formula="-Σ p_i ln(p_i)";break}
 case "crop-water-productivity":{const dtype=vars.denominator_type;if(dtype!=="ETa"&&dtype!=="irrigation_applied")throw Error("H-A11 Requires explicit denominator_type ('ETa' or 'irrigation_applied'); no silent water conflation");value=get("yield_kg",0)/pos("water_m3");units=`kg/m³ (${dtype})`;formula="Y_kg / W_m³";break}
 case "vegetation-condition-index":{const nd=get("ndvi",-1,1),nmin=get("ndvi_min",-1,1),nmax=get("ndvi_max",-1,1),span=nmax-nmin;if(span<=0)throw Error("Require ndvi_max > ndvi_min");value=100*(nd-nmin)/span;units="%";formula="100(NDVI - NDVI_min)/(NDVI_max - NDVI_min)";break}
 case "transport-detour-index":{const net=pos("network_distance_m"),euc=pos("euclidean_distance_m");value=net/euc;if(value<1-1e-9)throw Error("Invalid transport geometry: network distance cannot be shorter than Euclidean distance (DI < 1)");if(value<1)value=1;units="ratio (>=1)";formula="D_network / D_euclidean";break}
 case "network-gamma-connectivity":{const v=get("vertices",3),e=get("edges",0),maxE=3*(v-2);if(!Number.isInteger(v)||!Number.isInteger(e)||e>maxE)throw Error("Planar graph requires integer v>=3 and 0 <= edges <= 3(v-2)");value=e/maxE;units="ratio [0,1]";formula="e / (3(v - 2))";break}
 case "tourism-carrying-capacity":{const A=pos("area_m2"),Au=pos("area_per_visitor_m2"),Rf=pos("rotation_factor");value=(A/Au)*Rf;units="visits/day";formula="(A / A_u) × R_f";warning="Declared area_per_visitor_m2 (A_u) and rotation_factor (R_f) assumptions govern PCC interpretation.";break}
 default:throw Error("Unknown equation ID; use scientific method discovery");
 }if(!Number.isFinite(value))throw Error("Nonfinite result");
 const out={id,value,units,formula,status:"NUMERIC_RESULT_ONLY",limitations:"Explicit units and comparable scientific definitions required. This calculation is not independent data or scientific validation."};
 if(warning)out.warning=warning;
 return out;
}

export function safeEquation(id,vars){
 if(!vars||typeof vars!=="object"||Array.isArray(vars))throw Error("Named numeric variables required");const get=(k,min=-Infinity,max=Infinity)=>{const v=vars[k];if(!Number.isFinite(v)||v<min||v>max||Math.abs(v)>1e100)throw Error("Invalid or missing "+k);return v},pos=k=>{const v=get(k,0);if(!v)throw Error("Positive "+k+" required");return v};let value,units,formula;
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
 default:throw Error("Unknown equation ID; use scientific method discovery");
 }if(!Number.isFinite(value))throw Error("Nonfinite result");return{id,value,units,formula,status:"NUMERIC_RESULT_ONLY",limitations:"Explicit units and comparable scientific definitions required. This calculation is not independent data or scientific validation."}
}

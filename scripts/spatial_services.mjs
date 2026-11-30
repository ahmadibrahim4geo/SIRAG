export function networkCosts(nodes,edges,origins,destinations,{unit,cutoff=null}={}){
 if(!Array.isArray(nodes)||!nodes.length||nodes.length>5000||nodes.some(n=>typeof n!=="string"||!n)||new Set(nodes).size!==nodes.length||!Array.isArray(edges)||edges.length>100000||!Array.isArray(origins)||!origins.length||origins.length>100||!Array.isArray(destinations)||!destinations.length||destinations.length>5000||!["m","s","cost"].includes(unit)||cutoff!==null&&(!Number.isFinite(cutoff)||cutoff<0))throw Error("Bounded graph, explicit cost unit, origins and destinations required");
 const adj=new Map(nodes.map(n=>[n,[]]));
 if([...origins,...destinations].some(n=>!adj.has(n))||new Set(origins).size!==origins.length||new Set(destinations).size!==destinations.length)throw Error("Unique declared origin/destination nodes required");
 for(const e of edges){if(!Array.isArray(e)||e.length!==3||!adj.has(e[0])||!adj.has(e[1])||!Number.isFinite(e[2])||e[2]<0||e[2]>1e15)throw Error("Valid directed nonnegative edge required");adj.get(e[0]).push([e[1],e[2]])}
 const matrix=[],reachable=[];
 for(const start of origins){const dist=new Map([[start,0]]),done=new Set();while(true){let u=null,best=Infinity;for(const [n,d] of dist)if(!done.has(n)&&d<best){u=n;best=d}if(u===null||cutoff!==null&&best>cutoff)break;done.add(u);for(const [v,w] of adj.get(u)){const d=best+w;if(d<(dist.get(v)??Infinity)&& (cutoff===null||d<=cutoff))dist.set(v,d)}}matrix.push({origin:start,destinations:destinations.map(id=>({id,cost:dist.get(id)??null,status:dist.has(id)?"REACHABLE":cutoff===null?"UNREACHABLE":"NOT_REACHED_WITHIN_CUTOFF"}))});reachable.push({origin:start,nodes:[...done].map(id=>({id,cost:dist.get(id)}))})}
 return{unit,cutoff,matrix,reachable,limitations:"Directed graph costs only. Reachable nodes are not service-area polygons. Time costs must already be justified; no implied speeds, topology or snapping."}
}

export function weakComponents(nodes,edges){
 if(!Array.isArray(nodes)||nodes.length>100000||!nodes.length||nodes.some(n=>typeof n!=="string"||!n)||new Set(nodes).size!==nodes.length||!Array.isArray(edges)||edges.length>300000)throw Error("Unique node list and bounded edges required");
 const adj=new Map(nodes.map(x=>[x,new Set()]));for(const e of edges){if(!Array.isArray(e)||e.length<2||!adj.has(e[0])||!adj.has(e[1]))throw Error("Unknown edge endpoint");adj.get(e[0]).add(e[1]);adj.get(e[1]).add(e[0])}
 const visited=new Set(),components=[];for(const n of nodes){if(visited.has(n))continue;const group=[],stack=[n];visited.add(n);while(stack.length){const x=stack.pop();group.push(x);for(const y of adj.get(x))if(!visited.has(y)){visited.add(y);stack.push(y)}}components.push(group)}
 return{component_count:components.length,components,isolates:nodes.filter(n=>[...adj.get(n)].every(x=>x===n)),degree:nodes.map(n=>({id:n,distinct_neighbors:[...adj.get(n)].filter(x=>x!==n).length})),limitations:"Weak undirected connectivity of supplied directed graph; no proof of directed reachability or geographic topology."}
}

export function quadratCounts(points,grid){
 if(!Array.isArray(points)||points.length>1000000||!grid||![grid.xmin,grid.ymin,grid.width,grid.height].every(Number.isFinite)||grid.width<=0||grid.height<=0||!Number.isInteger(grid.cols)||!Number.isInteger(grid.rows)||grid.cols<1||grid.rows<1||grid.cols*grid.rows>100000||grid.metricCrsConfirmed!==true)throw Error("Explicit projected metric rectangular grid required");
 const counts=Array.from({length:grid.rows},()=>Array(grid.cols).fill(0));let outside=0;
 for(const p of points){if(!Array.isArray(p)||p.length!==2||p.some(x=>!Number.isFinite(x)))throw Error("Finite projected coordinate pair required");let c=Math.floor((p[0]-grid.xmin)/grid.width),r=Math.floor((p[1]-grid.ymin)/grid.height);if(c<0||r<0||c>=grid.cols||r>=grid.rows)outside++;else counts[r][c]++}
 const n=grid.cols*grid.rows,inside=points.length-outside,mean=inside/n,flat=counts.flat(),sampleVariance=n>1?flat.reduce((s,x)=>s+(x-mean)**2,0)/(n-1):null;return{counts,inside,outside,cell_area_m2:grid.width*grid.height,mean_count:mean,variance_mean_ratio:mean>0&&sampleVariance!==null?sampleVariance/mean:null,boundaries:"Half-open cells; xmax/ymax excluded",limitations:"Rectangular full-cell study area, no masked partial cells, no inference, scale/edge effects require assessment."}
}

export function localMoran(values,weights){
 if(!Array.isArray(values)||values.length<3||values.length>1000||values.some(v=>!Number.isFinite(v)||Math.abs(v)>1e100)||!Array.isArray(weights)||weights.length!==values.length)throw Error("Finite values and explicit square weights required");
 const n=values.length,m=values.reduce((a,b)=>a+b,0)/n,z=values.map(v=>v-m),m2=z.reduce((a,b)=>a+b*b,0)/n;if(m2===0)throw Error("Constant values");
 return{results:weights.map((w,i)=>{if(!Array.isArray(w)||w.length!==n||w.some(x=>!Number.isFinite(x)||x<0||x>1e10)||w[i]!==0)throw Error("Nonnegative zero-diagonal weights required");const sum=w.reduce((a,b)=>a+b,0);if(sum===0)return{index:i,statistic:null,quadrant:null};const lag=w.reduce((s,x,j)=>s+x*z[j],0);return{index:i,statistic:z[i]*lag/m2,quadrant:z[i]===0||lag===0?"BOUNDARY":(z[i]>0?"H":"L")+(lag>0?"H":"L")}}),inference:"NOT_RUN",limitations:"Population second moment definition, supplied weights used unchanged. Quadrants are not statistically significant clusters. Permutation design and multiple testing required."}
}

export function serviceCoverage(zones,{unit,threshold}={}){
 if(!["m","s","cost"].includes(unit)||!Number.isFinite(threshold)||threshold<0||!Array.isArray(zones)||!zones.length||zones.some(z=>typeof z.id!=="string"||!z.id||!Number.isFinite(z.population)||z.population<0||z.cost!==null&&(!Number.isFinite(z.cost)||z.cost<0))||new Set(zones.map(z=>z.id)).size!==zones.length)throw Error("Explicit threshold, unit, population and nullable network costs required");
 let total=0,covered=0,unreachable=0,outside=0;for(const z of zones){total+=z.population;if(z.cost===null)unreachable+=z.population;else if(z.cost<=threshold)covered+=z.population;else outside+=z.population}
 return{total_population:total,covered_population:covered,outside_threshold_population:outside,unknown_or_unreachable_population:unreachable,covered_share:total>0?covered/total:null,unit,threshold,limitations:"Population assigned to supplied zone cost; not individual travel or a continuous area. Null costs are not zero, and unknown vs unreachable require upstream distinction."}
}

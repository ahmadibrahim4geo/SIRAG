"""Local school accessibility project: actual GeoPackage, CSV, SVG and evidence.
No remote data, snapping, travel time, population coverage or scientific certification."""
import argparse, csv, hashlib, json, math, platform, re, uuid
from pathlib import Path
from xml.etree import ElementTree as ET
from importlib.metadata import version
from network_native import read_inputs, solve

def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def project(config, source, target):
    import geopandas as gpd
    import pyogrio
    from shapely.geometry import MultiLineString, LineString
    keys={'authorized','network_policy','data_policy','contains_personal_data','source_id','source_description','synthetic','tolerance_m'}
    if set(config)-keys or config.get('authorized') is not True or config.get('network_policy')!='DENY' or config.get('data_policy')!='LOCAL_ONLY' or config.get('contains_personal_data') is not False or type(config.get('synthetic')) is not bool:
        raise ValueError('Explicit authorization, local-only data, offline policy and nonpersonal-data confirmation required')
    for k in ('source_id','source_description'):
        if not isinstance(config.get(k),str) or not config[k].strip() or len(config[k])>300:raise ValueError('Bounded source metadata required')
    s=Path(source).resolve(strict=True);t=Path(target);p=t.parent.resolve(strict=True);t=p/t.name
    if s.suffix.lower()!='.gpkg' or not s.is_file() or s.stat().st_size>100*1024*1024 or t.exists() or t.is_symlink() or any((a/'.git').exists() for a in (p,*p.parents)):
        raise ValueError('Local GeoPackage <=100 MiB and new private output directory outside Git required')
    for layer in ('nodes','edges','villages','schools'):
        if not 0<pyogrio.read_info(s,layer=layer)['features']<=5000:raise ValueError('Each named input layer must have 1–5000 features')
    before=digest(s);nodes,edges,villages,schools=read_inputs(s)
    def safe_id(v):
        v=str(v)
        if len(v)>100 or not re.fullmatch(r'[^\W_][\w.-]*',v):raise ValueError('Unsafe or ambiguous ID')
        return v
    for g,fields in ((nodes,['node_id']),(edges,['from_id','to_id']),(villages,['id','node_id']),(schools,['id','node_id'])):
        for f in fields:
            if f not in g or g[f].isna().any():raise ValueError('Missing IDs')
            g[f]=g[f].map(safe_id)
        if any(not all(math.isfinite(v) for v in geom.bounds) for geom in g.geometry):raise ValueError('Nonfinite geometry')
    tolerance=config.get('tolerance_m',.01)
    if not isinstance(tolerance,(int,float)) or isinstance(tolerance,bool) or not math.isfinite(tolerance) or not 0<=tolerance<=1:raise ValueError('Explicit tolerance between 0 and 1 metre')
    rows=solve(nodes,edges,villages,schools,tolerance_m=tolerance)
    vp={r.id:r.geometry for r in villages.itertuples()};sp={r.id:r.geometry for r in schools.itertuples()}
    chosen={}
    for e in edges.itertuples():
        for a,b,g in [(e.from_id,e.to_id,e.geometry)]*(e.direction in ('both','forward'))+[(e.to_id,e.from_id,LineString(list(e.geometry.coords)[::-1]))]*(e.direction in ('both','reverse')):
            if (a,b) not in chosen or g.length<chosen[a,b].length:chosen[a,b]=g
    records=[]; route_records=[]; route_geoms=[]
    for row in rows:
        v=row['village_id']; d={k:vp[v].distance(g) for k,g in sp.items()}; low=min(d.values())
        direct=sorted(k for k,x in d.items() if math.isclose(x,low,rel_tol=0,abs_tol=1e-7))
        rec={k:row[k] for k in ('village_id','school_id','distance_m','status')}
        rec.update(direct_school_ids='|'.join(direct),direct_distance_m=low)
        records.append(rec)
        if row['status']=='REACHABLE' and len(row['path'])>1:
            geom=MultiLineString([chosen[a,b] for a,b in zip(row['path'],row['path'][1:])])
            if not math.isclose(geom.length,row['distance_m'],rel_tol=1e-9,abs_tol=1e-7):raise RuntimeError('Route length mismatch')
            route_records.append(rec);route_geoms.append(geom)
    if digest(s)!=before:raise RuntimeError('Source changed')
    t.mkdir(exist_ok=False)
    artifacts=[];run_id=str(uuid.uuid4())
    def register(name):
        path=t/name;h=digest(path);artifacts.append({'artifact_id':f'A-{len(artifacts)+1:02d}','path':name,'sha256':h,'checksum':h,'bytes':path.stat().st_size,'status':'PARTIAL','run_id':run_id,'source_ids':[config['source_id']]})
    def write(name,content):
        with (t/name).open('x',encoding='utf-8') as f:f.write(content)
        register(name)
    try:
        g=gpd.GeoDataFrame(records,geometry=[vp[r['village_id']] for r in records],crs=nodes.crs)
        gp=t/'accessibility.gpkg';g.to_file(gp,layer='village_access',driver='GPKG',index=False)
        if route_records:gpd.GeoDataFrame(route_records,geometry=route_geoms,crs=nodes.crs).to_file(gp,layer='routes',driver='GPKG',index=False)
        reopened=gpd.read_file(gp,layer='village_access')
        if len(reopened)!=len(records) or reopened.crs!=nodes.crs:raise RuntimeError('GeoPackage round-trip mismatch')
        if route_records:
            rr=gpd.read_file(gp,layer='routes')
            if len(rr)!=len(route_records) or rr.crs!=nodes.crs or any(not math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-7) for a,b in zip(rr.geometry.length,rr.distance_m)):raise RuntimeError('Route readback mismatch')
        register('accessibility.gpkg')
        with (t/'accessibility.csv').open('x',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
        register('accessibility.csv')
        # Source coordinates, projected metre scale, actual route geometry, no invented road segments.
        bounds=[g.total_bounds for g in (nodes,edges,villages,schools)]
        xmin=min(b[0] for b in bounds);ymin=min(b[1] for b in bounds);xmax=max(b[2] for b in bounds);ymax=max(b[3] for b in bounds)
        span=max(xmax-xmin,ymax-ymin)
        if not math.isfinite(span) or span<=0:raise ValueError('Nonzero map extent required')
        scale=min(660/max(xmax-xmin,span/1000),420/max(ymax-ymin,span/1000))
        def xy(x,y):return 40+(x-xmin)*scale,100+(ymax-y)*scale
        svg=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':'0 0 760 650','role':'img'})
        def add(tag,attrs,txt=None):
            e=ET.SubElement(svg,tag,{k:str(v) for k,v in attrs.items()});e.text=txt;return e
        def label(x,y,txt,size=14):add('text',{'x':x,'y':y,'font-family':'sans-serif','font-size':size,'fill':'#17212b'},txt)
        def line(g,color,width):
            for part in g.geoms if g.geom_type=='MultiLineString' else [g]:
                add('polyline',{'points':' '.join(f'{a:.3f},{b:.3f}' for a,b in (xy(x,y) for x,y,*_ in part.coords)),'fill':'none','stroke':color,'stroke-width':width,'stroke-linejoin':'round'})
        add('rect',{'width':760,'height':650,'fill':'white'})
        label(40,32,'School accessibility — directed road distance',21)
        label(40,55,'Synthetic test data' if config['synthetic'] else 'User-supplied data; draft, not independently validated')
        for g in edges.geometry:line(g,'#b5b5b5',3)
        for g in route_geoms:line(g,'#245d9b',5)
        reachable={r['village_id'] for r in records if r['status']=='REACHABLE'}
        for id,g in vp.items():
            x,y=xy(g.x,g.y);add('circle',{'cx':x,'cy':y,'r':5,'fill':'#245d9b' if id in reachable else '#fff','stroke':'#17212b','stroke-width':2})
        for id,g in sp.items():
            x,y=xy(g.x,g.y);add('rect',{'x':x-4,'y':y-4,'width':8,'height':8,'fill':'#bb5323','stroke':'#17212b'})
        d=100/scale;power=10**math.floor(math.log10(d));bar=max(n*power for n in (1,2,5) if n*power<=d)
        add('line',{'x1':40,'y1':552,'x2':40+bar*scale,'y2':552,'stroke':'#17212b','stroke-width':3})
        label(40,575,f'{bar:g} m (grid)');label(560,80,'Grid north ↑')
        label(40,598,'Blue: route / reachable village; open circle: unreachable; square: school',12)
        label(40,620,f'Source ID: {config["source_id"][:60]} | CRS: {nodes.crs}',12)
        label(40,638,'No traffic, travel times, snapping or service capacity inferred.',12)
        write('map.svg',ET.tostring(svg,encoding='unicode'));ET.parse(t/'map.svg')
        write('method.json',json.dumps({'run_id':run_id,'method_id':'nearest-school-directed','status':'PARTIAL','input_checksums':{config['source_id']:before},'parameters':{'tolerance_m':tolerance,'distance_unit':'m','network_policy':'DENY'},'method':'directed Dijkstra on road geometry lengths; separate planar nearest comparison','source_id':config['source_id'],'source_description':config['source_description'],'source_sha256':before,'crs':str(nodes.crs),'tolerance_m':tolerance,'synthetic':config['synthetic'],'python':platform.python_version(),'versions':{x:version(x) for x in ('geopandas','pyogrio','networkx','shapely')},'code_sha256':digest(__file__),'network_code_sha256':digest(Path(__file__).with_name('network_native.py')),'limits':'Known supplied topology only; no automatic snap, real-world route completeness or inference.'},ensure_ascii=False,indent=2))
        write('results.json',json.dumps({'results':rows,'comparison':records,'reachable_villages':len(reachable),'unreachable_villages':len(vp)-len(reachable),'travel_time_status':'NOT_RUN'},ensure_ascii=False,indent=2,allow_nan=False))
        if digest(s)!=before or any(digest(t/a['path'])!=a['sha256'] for a in artifacts):raise RuntimeError('Integrity failure')
        manifest={'status':'PARTIAL','run_id':run_id,'source_sha256':before,'artifacts':artifacts,'synthetic':config['synthetic'],'publication_allowed':False,'scientific_acceptance':'NOT_RUN','limitations':'Local workflow; SVG parsed but not visually or print certified; no real-world validation.'}
        with (t/'DELIVERY_MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
        return manifest
    except Exception:
        with (t/'FAILED.txt').open('x',encoding='utf-8') as f:f.write('Partial output; do not publish.\n')
        raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('config');p.add_argument('source');p.add_argument('target');a=p.parse_args()
    print(json.dumps(project(json.loads(Path(a.config).read_text(encoding='utf-8')),a.source,a.target),ensure_ascii=False,indent=2))

"""Nearest school by an explicitly topologized local directed road graph.
Inputs are GeoPackage layers: nodes(node_id), edges(from_id,to_id,direction), villages(id,node_id), schools(id,node_id).
Nodes/settlements/facilities are Points, edges are LineStrings in a shared projected metre CRS.
No inferred topology, snapping, speed, travel time or remote downloads."""
import argparse, json, math
from pathlib import Path
import geopandas as gpd
import networkx as nx

def read_inputs(path):
    return [gpd.read_file(path,layer=x) for x in ('nodes','edges','villages','schools')]

def solve(nodes,edges,villages,schools,tolerance_m=0.01):
    if not math.isfinite(tolerance_m) or tolerance_m<0: raise ValueError('Invalid tolerance')
    crs=nodes.crs
    if crs is None or not crs.is_projected or len(crs.axis_info)<2 or any(abs(x.unit_conversion_factor-1)>1e-10 for x in crs.axis_info[:2]): raise ValueError('Projected metre CRS required')
    for layer,kind,fields in [(nodes,'Point',['node_id']),(edges,'LineString',['from_id','to_id','direction']),(villages,'Point',['id','node_id']),(schools,'Point',['id','node_id'])]:
        if layer.crs!=crs or not set(fields)<=set(layer.columns) or layer[fields].isna().any().any() or layer.geometry.isna().any() or layer.geometry.is_empty.any() or not layer.geometry.is_valid.all() or not (layer.geom_type==kind).all(): raise ValueError('Layer schema, geometry or CRS mismatch')
    if nodes.empty or schools.empty or nodes.node_id.astype(str).duplicated().any() or villages.id.astype(str).duplicated().any() or schools.id.astype(str).duplicated().any(): raise ValueError('Nodes, schools and unique IDs required')
    points={str(x.node_id):x.geometry for x in nodes.itertuples()}; graph=nx.DiGraph(); graph.add_nodes_from(points)
    from shapely.geometry import Point, LineString
    for x in edges.itertuples():
        a,b=str(x.from_id),str(x.to_id); g=x.geometry; length=g.length; direction=x.direction
        if a==b or a not in points or b not in points or direction not in ('both','forward','reverse') or not math.isfinite(length) or length<=0: raise ValueError('Invalid edge definition')
        if points[a].distance(Point(g.coords[0]))>tolerance_m or points[b].distance(Point(g.coords[-1]))>tolerance_m: raise ValueError('Edge endpoint mismatch')
        for u,v,geom in [(a,b,g)]*(direction in ('both','forward'))+[(b,a,LineString(list(g.coords)[::-1]))]*(direction in ('both','reverse')):
            if not graph.has_edge(u,v) or graph[u][v]['weight']>length: graph.add_edge(u,v,weight=length,geometry=geom)
    for layer in (villages,schools):
        for x in layer.itertuples():
            if str(x.node_id) not in points or points[str(x.node_id)].distance(x.geometry)>tolerance_m: raise ValueError('Explicit point-to-node assignment mismatch')
    # Reverse multi-source search identifies minimum distance. Separate per-source queries preserve exact ties.
    targets={str(s.node_id) for s in schools.itertuples()}; lower=nx.multi_source_dijkstra_path_length(graph.reverse(copy=False),targets,weight='weight')
    result=[]
    for v in villages.itertuples():
        start=str(v.node_id); vid=str(v.id)
        if start not in lower: result.append(dict(village_id=vid,school_id=None,distance_m=None,status='UNREACHABLE',path=[])); continue
        distances,paths=nx.single_source_dijkstra(graph,start,cutoff=lower[start]+1e-7,weight='weight')
        for s in sorted(schools.itertuples(),key=lambda s:str(s.id)):
            n=str(s.node_id)
            if n in distances and abs(distances[n]-lower[start])<=1e-7: result.append(dict(village_id=vid,school_id=str(s.id),distance_m=distances[n],status='REACHABLE',path=paths[n]))
    return result

def run(source,target,tolerance_m=0.01):
    p=Path(target)
    if p.exists() or p.is_symlink() or p.resolve()==Path(source).resolve() or p.suffix.lower()!='.json': raise ValueError('New JSON output required')
    from research_io import digest
    before=digest(source); rows=solve(*read_inputs(source),tolerance_m=tolerance_m)
    if digest(source)!=before: raise RuntimeError('Source changed during analysis')
    out=dict(status='PARTIAL',source_sha256=before,method='directed road network; edge length in projected metres',tolerance_m=tolerance_m,results=rows,limitations='Explicit topology/node assignments supplied; no turn restrictions, traffic, automatic topology or travel times. Scientific network completeness not established.')
    with p.open('x',encoding='utf-8') as f: json.dump(out,f,ensure_ascii=False,indent=2)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('target'); p.add_argument('--tolerance-m',type=float,default=.01); a=p.parse_args(); print(json.dumps(run(a.source,a.target,a.tolerance_m),ensure_ascii=False,indent=2))

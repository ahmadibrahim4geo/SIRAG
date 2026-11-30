"""Directed tree drainage morphometry on a supplied, reviewed stream network.
Lengths and areas are explicitly supplied in SI units. No hydraulic predictions."""
import argparse,json,math
from pathlib import Path
from collections import deque,defaultdict

def basin_metrics(reaches,area_m2,perimeter_m,basin_length_m,relief_m,network_reviewed):
    vals=(area_m2,perimeter_m,basin_length_m,relief_m)
    if network_reviewed is not True or not all(type(x) in (int,float) and math.isfinite(x) and 0<x<=1e15 for x in vals):raise ValueError("Reviewed basin geometry and explicit positive SI dimensions required")
    if not isinstance(reaches,list) or not 1<=len(reaches)<=100000:raise ValueError("Bounded reach list required")
    edges={};incoming=defaultdict(list);outgoing={}
    for row in reaches:
        if not isinstance(row,dict) or set(row)!={"id","from","to","length_m"}:raise ValueError("Exact reach schema required")
        i,a,b,l=(row[k] for k in ("id","from","to","length_m"))
        if any(not isinstance(x,str) or not x for x in (i,a,b)) or i in edges or a==b or a in outgoing or type(l) not in (int,float) or not math.isfinite(l) or not 0<l<=1e9:raise ValueError("Unique directed reaches, no distributaries and positive lengths required")
        edges[i]=row;incoming[b].append(i);outgoing[a]=i
    nodes=set(incoming)|set(outgoing);outlets=nodes-set(outgoing)
    if len(outlets)!=1:raise ValueError("Exactly one outlet required")
    remaining={i:len(incoming[row["from"]]) for i,row in edges.items()}
    orders={};longest={};queue=deque(i for i in edges if not remaining[i])
    while queue:
        i=queue.popleft();row=edges[i];up=incoming[row["from"]]
        top=max((orders[j] for j in up),default=0)
        orders[i]=1 if not up else top+int(sum(orders[j]==top for j in up)>=2)
        longest[i]=row["length_m"]+max((longest[j] for j in up),default=0)
        nxt=outgoing.get(row["to"])
        if nxt is not None:
            remaining[nxt]-=1
            if not remaining[nxt]:queue.append(nxt)
    if len(orders)!=len(edges):raise ValueError("Cycle or disconnected component in supplied network")
    # Collapse artificial degree-two subdivisions for counts, but retain each reach order.
    segments=defaultdict(list)
    for i,row in edges.items():
        next_id=outgoing.get(row["to"])
        if next_id is not None and len(incoming[edges[next_id]["from"]])==1:continue
        length=row["length_m"];j=i
        while len(incoming[edges[j]["from"]])==1:
            j=incoming[edges[j]["from"]][0];length+=edges[j]["length_m"]
        segments[orders[i]].append(length)
    total=math.fsum(row["length_m"] for row in reaches)
    if not math.isclose(math.fsum(math.fsum(v) for v in segments.values()),total,rel_tol=1e-10):raise RuntimeError("Network length accounting failed")
    circularity=4*math.pi*area_m2/perimeter_m**2
    if circularity>1+1e-8:raise ValueError("Inconsistent basin area/perimeter")
    table=[]
    for order,lengths in sorted(segments.items()):
        next_lengths=segments.get(order+1)
        table.append({"strahler_order":order,"segment_count":len(lengths),"length_m":math.fsum(lengths),"mean_segment_length_m":math.fsum(lengths)/len(lengths),"bifurcation_ratio_to_next":len(lengths)/len(next_lengths) if next_lengths else None})
    return {"status":"PARTIAL","outlet":next(iter(outlets)),"reach_orders":[{"id":i,"order":orders[i]} for i in edges],"maximum_order":max(orders.values()),"total_channel_length_m":total,"longest_network_path_m":max(longest.values()),"drainage_density_km_per_km2":total*1000/area_m2,"stream_frequency_per_km2":sum(len(x) for x in segments.values())*1e6/area_m2,"circularity_ratio":min(1,circularity),"form_factor":area_m2/basin_length_m**2,"elongation_ratio":2*math.sqrt(area_m2/math.pi)/basin_length_m,"relief_ratio":relief_m/basin_length_m,"by_order":table,"limitations":"Single-outlet dendritic directed graph only. Segment counts collapse degree-two subdivisions; confluence boundaries remain. Input area, perimeter, basin length, elevation range and stream extraction threshold require independent review. No flood discharge or risk estimate."}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("input");a=p.parse_args();f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError("Input cap")
    print(json.dumps(basin_metrics(**json.loads(f.read_text(encoding="utf-8"))),ensure_ascii=False,indent=2,allow_nan=False))

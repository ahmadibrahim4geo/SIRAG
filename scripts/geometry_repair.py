"""Explicit polygon repair with area-change audit. Never change source."""
import math,json,argparse
from pathlib import Path
from research_io import digest
from geographic_native import metric

def repair_polygons(source,layer,target,id_field,diagnostic_crs,max_relative_area_change,repair_approved):
    import geopandas as gpd
    from shapely import make_valid,union_all,is_valid_reason
    from shapely.ops import transform
    from pyproj import Transformer
    s=Path(source).resolve(strict=True);t=Path(target)
    if repair_approved is not True or t.suffix.lower()!='.gpkg' or t.exists() or t.is_symlink() or t.resolve()==s or not math.isfinite(max_relative_area_change) or not 0<=max_relative_area_change<=.1:raise ValueError('Explicit repair approval, bounded area-change tolerance and new output required')
    if s.suffix.lower() not in ('.gpkg','.geojson') or s.stat().st_size>500*1024*1024:raise ValueError('Local bounded vector file required')
    before=digest(s);g=gpd.read_file(s,layer=layer)
    c=metric(diagnostic_crs,equal_area=True)
    if g.empty or len(g)>10000 or g.crs is None or id_field not in g or g[id_field].isna().any() or g[id_field].duplicated().any() or not g.geom_type.isin(['Polygon','MultiPolygon']).all() or g.geometry.isna().any() or g.geometry.is_empty.any():raise ValueError('Unique identifiers and known-CRS nonempty polygon features required')
    project=Transformer.from_crs(g.crs,c,always_xy=True).transform
    def polygons(geom):
        if geom.geom_type=='Polygon':return [geom],0
        if geom.geom_type in ('MultiPolygon','GeometryCollection'):
            parts=[];discard=0
            for child in geom.geoms:
                p,n=polygons(child);parts.extend(p);discard+=n
            return parts,discard
        return [],1
    changes=[];out=[]
    for key,geom in zip(g[id_field],g.geometry):
        if geom.is_valid:out.append(geom);continue
        reason=str(is_valid_reason(geom));parts,discard=polygons(make_valid(geom))
        if not parts:raise ValueError('Repair has no polygonal components: '+str(key))
        fixed=union_all(parts)
        if fixed.is_empty or not fixed.is_valid or fixed.geom_type not in ('Polygon','MultiPolygon'):raise ValueError('Repair did not produce valid polygon: '+str(key))
        # Invalid original area is diagnostic, not authoritative; compare only as a guard.
        old=float(transform(project,geom).area);new=float(transform(project,fixed).area)
        if not all(math.isfinite(x) and x>0 for x in (old,new)):raise ValueError('Area comparison unavailable; manual repair required: '+str(key))
        change=abs(new-old)/old
        if change>max_relative_area_change:raise ValueError('Repair exceeds area-change tolerance: '+str(key))
        changes.append({'id':str(key),'validity_reason':reason,'original_diagnostic_area_m2':old,'repaired_diagnostic_area_m2':new,'relative_area_change':change,'discarded_nonpolygon_parts':discard})
        out.append(fixed)
    result=g.copy();result.geometry=out
    if digest(s)!=before:raise RuntimeError('Original changed')
    result.to_file(t,layer='result',driver='GPKG')
    q=gpd.read_file(t,layer='result')
    if len(q)!=len(g) or not q.geometry.is_valid.all() or q.crs!=g.crs or q[id_field].tolist()!=g[id_field].tolist() or digest(s)!=before:raise RuntimeError('Repair output verification failed')
    return {'status':'PARTIAL','input_sha256':before,'output_sha256':digest(t),'input_count':len(g),'repaired_count':len(changes),'changes':changes,'diagnostic_crs':c.to_string(),'max_relative_area_change':max_relative_area_change,'limitations':'Repair of invalid polygons only. Invalid original area is a diagnostic, not scientific truth. Nonpolygon pieces discarded and reported. Inter-feature overlaps and scientific boundaries require separate review; original preserved.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('target');p.add_argument('--layer');p.add_argument('--id-field',required=True);p.add_argument('--diagnostic-crs',required=True);p.add_argument('--max-relative-area-change',type=float,required=True);p.add_argument('--repair-approved',action='store_true');a=p.parse_args()
    print(json.dumps(repair_polygons(a.source,a.layer,a.target,a.id_field,a.diagnostic_crs,a.max_relative_area_change,a.repair_approved),ensure_ascii=False,indent=2))

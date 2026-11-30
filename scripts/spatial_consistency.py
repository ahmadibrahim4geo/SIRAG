"""Read-only point/region consistency checks; never snap or alter source."""
import math,argparse,json
from pathlib import Path
from research_io import digest
from geographic_native import metric

def check_points(points,point_layer,regions,region_layer,point_id,expected_region,region_id,diagnostic_crs):
    import geopandas as gpd
    from shapely.ops import transform
    from pyproj import Transformer
    pp,rr=(Path(x).resolve(strict=True) for x in (points,regions))
    if any(p.suffix.lower() not in ('.geojson','.gpkg') or p.stat().st_size>500*1024*1024 for p in (pp,rr)):raise ValueError('Bounded local vector files required')
    hashes=[digest(p) for p in (pp,rr)]
    p=gpd.read_file(pp,layer=point_layer);g=gpd.read_file(rr,layer=region_layer)
    crs=metric(diagnostic_crs)
    if p.empty or g.empty or len(p)>100000 or len(g)>10000 or p.crs is None or g.crs is None or p.crs!=g.crs or point_id not in p or expected_region not in p or region_id not in g or p[point_id].isna().any() or p[point_id].duplicated().any() or g[region_id].isna().any() or g[region_id].duplicated().any():raise ValueError('Matched known CRS and unique declared IDs required')
    if not p.geom_type.eq('Point').all() or not g.geom_type.isin(['Polygon','MultiPolygon']).all() or any(a.geometry.isna().any() or a.geometry.is_empty.any() or not a.geometry.is_valid.all() for a in (p,g)):raise ValueError('Valid point and polygon geometries required; repair separately')
    lookup=dict(zip(g[region_id],g.geometry));project=Transformer.from_crs(p.crs,crs,always_xy=True).transform
    result=[]
    for _,row in p.iterrows():
        pt=row.geometry;expected=row[expected_region];matches=sorted([str(g.iloc[i][region_id]) for i in g.sindex.query(pt,predicate='covered_by')]);target=lookup.get(expected)
        if target is None:status='EXPECTED_REGION_NOT_FOUND';dist=None
        elif not target.covers(pt):
            status='OUTSIDE_EXPECTED_REGION';dist=float(transform(project,target).distance(transform(project,pt)))
            if not math.isfinite(dist):raise ValueError('Projected diagnostic distance unavailable')
        else:status='AMBIGUOUS_OVERLAP_OR_BOUNDARY' if len(matches)>1 else 'MATCH';dist=0.
        result.append({'point_id':str(row[point_id]),'expected_region':str(expected),'matching_regions':matches,'status':status,'diagnostic_grid_distance_m':dist})
    if [digest(p) for p in (pp,rr)]!=hashes:raise RuntimeError('Source changed')
    return {'status':'PARTIAL','input_hashes':hashes,'results':result,'issues':sum(x['status']!='MATCH' for x in result),'diagnostic_crs':crs.to_string(),'limitations':'Projected grid diagnostic distances only, not geodesic or surveyed error. Generalization, mismatched date, boundaries and point definitions can cause conflicts. No relocation or correction applied.'}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input');x=a.parse_args();p=Path(x.input).resolve(strict=True)
    if p.stat().st_size>20*1024*1024:raise ValueError('Input limit')
    print(json.dumps(check_points(**json.loads(p.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2,allow_nan=False))

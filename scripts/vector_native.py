"""Bounded local GeoPackage vector operations with explicit CRS and output validation."""
import argparse, hashlib, json, math
from pathlib import Path

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def load(path,layer):
    import geopandas as gpd
    import pyogrio
    p=Path(path).resolve(strict=True)
    if p.suffix.lower()!='.gpkg' or not p.is_file() or p.stat().st_size>500*1024*1024 or not layer:raise ValueError('Explicit local GeoPackage and layer required')
    info=pyogrio.read_info(p,layer=layer)
    if not 0<=info['features']<=20000:raise ValueError('Known feature count <=20000 required')
    g=gpd.read_file(p,layer=layer)
    if g.empty or g.crs is None or g.geometry.isna().any() or g.geometry.is_empty.any() or not g.geometry.is_valid.all() or not g.geom_type.isin(['Polygon','MultiPolygon']).all():raise ValueError('Nonempty valid polygon layers with known CRS required')
    if not g.crs.is_projected or len(g.crs.axis_info)<2 or any(abs(x.unit_conversion_factor-1)>1e-10 for x in g.crs.axis_info[:2]):raise ValueError('Projected metre CRS required')
    return g

def operate(operation,source,source_layer,target,other=None,other_layer=None,group=None,predicate=None):
    import geopandas as gpd
    import numpy as np
    p=Path(target); inputs=[source]+([other] if other else [])
    if p.suffix.lower()!='.gpkg' or p.exists() or p.is_symlink() or p.resolve() in {Path(x).resolve() for x in inputs}:raise ValueError('New GeoPackage output required')
    if operation not in ('intersect','union','erase','dissolve','spatial-join'):raise ValueError('Unknown vector operation')
    before=[digest(x) for x in inputs];g=load(source,source_layer);g=g.reset_index(drop=True)
    reserved={'sirag_left_id','sirag_right_id','index_right'}
    if reserved.intersection(g.columns):raise ValueError('Reserved field collision')
    g['sirag_left_id']=range(len(g));report={};units='square metres in projected grid'
    if operation=='dissolve':
        if group is None or group not in g.columns or group in (g.geometry.name,'sirag_left_id') or g[group].isna().any():raise ValueError('Explicit nonmissing group field required')
        # Only grouping field and geometry are retained; no silent first-value aggregation.
        result=g[[group,g.geometry.name]].dissolve(by=group,as_index=False)
        report={'group_field':group,'input_groups':int(g[group].nunique()),'non_group_attributes':'not aggregated; excluded explicitly'}
        if len(result)!=report['input_groups']:raise RuntimeError('Group count mismatch')
    else:
        if not other or not other_layer:raise ValueError('Explicit second layer required')
        h=load(other,other_layer).reset_index(drop=True)
        if h.crs!=g.crs or reserved.intersection(h.columns):raise ValueError('Matching CRS and nonreserved fields required')
        h['sirag_right_id']=range(len(h))
        if operation in ('intersect','union','erase'):
            # Restrict each layer to a nonoverlapping polygon partition for clear area accounting.
            for layer in (g,h):
                for i,geom in enumerate(layer.geometry):
                    for j in layer.sindex.query(geom,predicate='intersects'):
                        if j>i and geom.intersection(layer.geometry.iloc[j]).area>1e-8:raise ValueError('Within-layer overlapping area; partition first')
            mode={'intersect':'intersection','union':'union','erase':'difference'}[operation]
            result=gpd.overlay(g,h,how=mode,keep_geom_type=True,make_valid=False)
            ga=g.geometry.union_all();ha=h.geometry.union_all();expected={'intersect':ga.intersection(ha).area,'union':ga.union(ha).area,'erase':ga.difference(ha).area}[operation]
            actual=float(result.geometry.area.sum())
            if not math.isclose(actual,expected,rel_tol=1e-8,abs_tol=1e-6):raise RuntimeError('Area conservation check failed')
            report={'expected_area':expected,'output_area':actual,'area_units':units,'boundary_only_intersections':'excluded from polygon output'}
        else:
            if predicate not in ('intersects','within','contains','overlaps'):raise ValueError('Explicit supported spatial predicate required')
            result=gpd.sjoin(g,h,how='left',predicate=predicate,lsuffix='left',rsuffix='right')
            report={'predicate':predicate,'unmatched_left_ids':result.loc[result['sirag_right_id'].isna(),'sirag_left_id'].astype(int).tolist(),'matched_pairs':int(result['sirag_right_id'].notna().sum()),'cardinality':'one output per pair; unmatched left retained'}
            result=result.drop(columns=['index_right'])
            if set(result.sirag_left_id)!=set(g.sirag_left_id):raise RuntimeError('Left feature dropped')
    if not result.empty and (result.geometry.isna().any() or result.geometry.is_empty.any() or not result.geometry.is_valid.all()):raise RuntimeError('Invalid output geometry')
    result.to_file(p,driver='GPKG',layer='result',index=False)
    reopened=gpd.read_file(p,layer='result')
    if reopened.crs!=g.crs or len(reopened)!=len(result) or set(reopened.columns)!=set(result.columns):raise RuntimeError('Output metadata mismatch')
    if not result.empty and not np.allclose(reopened.geometry.area.to_numpy(),result.geometry.area.to_numpy()):raise RuntimeError('Round-trip area mismatch')
    if [digest(x) for x in inputs]!=before:raise RuntimeError('Source changed')
    return {'status':'PARTIAL','operation':operation,'input_count':len(g),'output_count':len(result),'source_hashes':before,'output_sha256':digest(p),'crs':str(g.crs),'report':report,'limitations':'Local polygon subset; projected grid areas, not geodesic area. Review CRS suitability, attribute collisions, boundaries and scientific interpretation.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('operation');p.add_argument('source');p.add_argument('source_layer');p.add_argument('target');p.add_argument('--other');p.add_argument('--other-layer');p.add_argument('--group');p.add_argument('--predicate');a=p.parse_args();print(json.dumps(operate(a.operation,a.source,a.source_layer,a.target,a.other,a.other_layer,a.group,a.predicate),ensure_ascii=False,indent=2))

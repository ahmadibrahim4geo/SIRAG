"""Bounded local environmental components; no simulated hazard from missing data."""
import argparse,json,math
from pathlib import Path

def flood_exposure(depth_m,asset_amount,damage_fraction,cell_area_m2,scenario_id,threshold_m,alignment_reviewed,source_ids):
    import numpy as np
    d=np.asarray(depth_m,dtype=float);a=np.asarray(asset_amount,dtype=float);v=np.asarray(damage_fraction,dtype=float)
    if d.ndim!=2 or not d.size or d.size>1_000_000 or a.shape!=d.shape or v.shape!=d.shape or any(np.isinf(x).any() for x in (d,a,v)) or np.any(d[np.isfinite(d)]<0) or np.any(a[np.isfinite(a)]<0) or np.any((v[np.isfinite(v)]<0)|(v[np.isfinite(v)]>1)) or not math.isfinite(cell_area_m2) or cell_area_m2<=0 or not math.isfinite(threshold_m) or threshold_m<0 or not isinstance(scenario_id,str) or not scenario_id or alignment_reviewed is not True or not isinstance(source_ids,dict) or set(source_ids)!={'depth','assets','damage'} or any(not isinstance(x,str) or not x for x in source_ids.values()):raise ValueError('Aligned scenario depth, exposure, externally justified damage fractions, cell area and provenance required')
    known=np.isfinite(d);wet=known&(d>threshold_m);valid_assets=np.isfinite(a);loss_valid=wet&valid_assets&np.isfinite(v)
    loss=np.full(d.shape,np.nan);loss[known&~wet&valid_assets]=0;loss[loss_valid]=a[loss_valid]*v[loss_valid]
    # Do not equate missing depth/exposure with dry or zero loss.
    def grid(x):return [[float(z) if np.isfinite(z) else None for z in row] for row in x]
    return {'status':'PARTIAL','scenario_id':scenario_id,'source_ids':source_ids,'inundated_area_m2_above_threshold':float(wet.sum()*cell_area_m2),'unknown_depth_cells':int((~known).sum()),'wet_cells_missing_asset':int((wet&~valid_assets).sum()),'wet_cells_missing_damage_fraction':int((wet&~np.isfinite(v)).sum()),'known_exposed_amount':float(a[wet&valid_assets].sum()),'known_scenario_damage_amount':float(loss[loss_valid].sum()),'scenario_damage_grid':grid(loss),'limitations':'Uses supplied modeled/observed depth and damage fractions; no hydrodynamic simulation, frequency, annualized risk, coastal process model, or safety determination. Values are partial where coverage is missing.'}

def degradation_screen(land_cover,productivity,soil_carbon,dryland_mask,indicators_reviewed):
    """One-out-all-out screening of supplied reviewed indicator categories."""
    import numpy as np
    raw=[np.asarray(x,dtype=float) for x in (land_cover,productivity,soil_carbon,dryland_mask)]
    a,b,c,mask=raw
    if a.ndim!=2 or not a.size or a.size>1_000_000 or any(x.shape!=a.shape or np.isinf(x).any() for x in raw) or any(not np.isin(x[np.isfinite(x)],[-1,0,1]).all() for x in (a,b,c)) or not np.isin(mask[np.isfinite(mask)],[0,1]).all() or indicators_reviewed is not True:raise ValueError('Aligned reviewed indicators coded -1/0/+1 and explicit dryland mask 0/1 required')
    stack=np.stack([a,b,c]);neg=(stack==-1).any(axis=0);pos=(stack==1).any(axis=0);complete=np.isfinite(stack).all(axis=0);eligible=mask==1
    out=np.full(a.shape,np.nan);out[eligible&complete]=0;out[eligible&complete&pos&~neg]=1;out[eligible&neg]=-1
    return {'status':'PARTIAL','categories':[[int(z) if np.isfinite(z) else None for z in row] for row in out],'counts':{'degraded':int((out==-1).sum()),'stable':int((out==0).sum()),'improved':int((out==1).sum()),'unknown_dryland':int((eligible&~np.isfinite(out)).sum()),'outside_dryland':int((mask==0).sum()),'unknown_mask':int((~np.isfinite(mask)).sum())},'limitations':'Screening only from externally assessed change categories. Does not calculate indicators, determine significance, attribute degradation to desertification or certify SDG reporting. Negative known indicator flags a cell even if another is missing; otherwise incomplete cells unknown.'}

def viewshed(dem,dx_m,dy_m,observer_cell,observer_height_m,target_height_m,max_distance_m,vertical_metres,flat_earth_confirmed,*,distinguish_outside=False):
    """Piecewise-constant cell terrain, centre rays, exact positive-length cell intervals."""
    import numpy as np
    a=np.asarray(dem,dtype=float)
    if a.ndim!=2 or not a.size or max(a.shape)>128 or np.isinf(a).any() or not all(math.isfinite(x) and x>0 for x in (dx_m,dy_m,max_distance_m)) or max_distance_m>20000 or not all(math.isfinite(x) and x>=0 for x in (observer_height_m,target_height_m)) or vertical_metres is not True or flat_earth_confirmed is not True or not isinstance(observer_cell,list) or len(observer_cell)!=2 or any(type(x) is not int for x in observer_cell):raise ValueError('Bounded local north-up metric DEM and explicit short flat-earth assumptions required')
    h,w=a.shape;oy,ox=observer_cell
    if not 0<=oy<h or not 0<=ox<w or not np.isfinite(a[oy,ox]):raise ValueError('Valid observer cell required')
    oz=float(a[oy,ox])+observer_height_m
    def ray(ty,tx):
        if (ty,tx)==(oy,ox):return 1
        vx=tx-ox;vy=ty-oy
        if math.hypot(vx*dx_m,vy*dy_m)>max_distance_m:return 2 if distinguish_outside else None
        if not np.isfinite(a[ty,tx]):return None
        tz=float(a[ty,tx])+target_height_m
        x,y=ox,oy;sx=1 if vx>0 else -1;sy=1 if vy>0 else -1
        nx=.5/abs(vx) if vx else math.inf;ny=.5/abs(vy) if vy else math.inf
        ix=1/abs(vx) if vx else math.inf;iy=1/abs(vy) if vy else math.inf
        unknown=False
        while (y,x)!=(ty,tx):
            entry=min(nx,ny)
            if abs(nx-ny)<1e-12:x+=sx;y+=sy;nx+=ix;ny+=iy
            elif nx<ny:x+=sx;nx+=ix
            else:y+=sy;ny+=iy
            if (y,x)==(ty,tx):break
            exit=min(nx,ny,1.)
            if exit<=entry:continue
            z=a[y,x]
            if not np.isfinite(z):unknown=True;continue
            low=min(oz+(tz-oz)*entry,oz+(tz-oz)*exit)
            if z>=low:return 0
        return None if unknown else 1
    grid=[[ray(y,x) for x in range(w)] for y in range(h)]
    return {'status':'PARTIAL','visibility':grid,'visible_cells':sum(z==1 for row in grid for z in row),'blocked_cells':sum(z==0 for row in grid for z in row),'unknown_or_outside_cells':sum(z is None or z==2 for row in grid for z in row),'limitations':'Cell-centre rays over piecewise-constant elevations, corner-only contacts ignored, grazing blocked; no curvature/refraction, buildings, vegetation or uncertainty. Observer/target cells excluded from obstruction. Not a field safety decision.'}

OPS={'flood-exposure':flood_exposure,'degradation-screen':degradation_screen,'viewshed':viewshed}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('operation',choices=OPS);p.add_argument('input');a=p.parse_args();f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError('JSON input cap exceeded')
    print(json.dumps(OPS[a.operation](**json.loads(f.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2,allow_nan=False))

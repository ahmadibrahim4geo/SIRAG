"""Bounded scientific GIS adapters; local inputs, explicit model assumptions.
Operational verification is not scientific validation on regional data."""
import argparse, json, math
from pathlib import Path

def metric(crs, equal_area=False):
    from pyproj import CRS
    c=CRS.from_user_input(crs)
    if not c.is_projected or len(c.axis_info)<2 or any(abs(x.unit_conversion_factor-1)>1e-10 for x in c.axis_info[:2]):raise ValueError('Projected metre CRS required')
    if equal_area and (c.coordinate_operation is None or 'equal area' not in c.coordinate_operation.method_name.lower()):raise ValueError('Recognized equal-area projection required')
    return c

def coords(x,limit=2000):
    import numpy as np
    a=np.asarray(x,dtype=float)
    if a.ndim!=2 or a.shape[1]!=2 or not 1<=len(a)<=limit or not np.isfinite(a).all() or np.max(np.abs(a))>1e12:raise ValueError('Bounded finite 2D coordinates required')
    return a

def geodesic(a,b,crs,axis_order):
    from pyproj import CRS
    if axis_order!='lon_lat':raise ValueError('Explicit longitude, latitude axis order required')
    c=CRS.from_user_input(crs)
    if not c.is_geographic or len(c.axis_info)<2 or any(abs(x.unit_conversion_factor-math.pi/180)>1e-12 for x in c.axis_info[:2]):raise ValueError('Geographic CRS in degrees required')
    xy=coords([a,b],2)
    if any(abs(x)>180 or abs(y)>90 for x,y in xy):raise ValueError('Invalid geographic coordinates')
    az,back,d=c.get_geod().inv(*xy[0],*xy[1])
    if not math.isfinite(d):raise ValueError('Geodesic not finite')
    return {'distance_m':d,'forward_azimuth_degrees':None if d==0 else az,'back_azimuth_degrees':None if d==0 else back,'crs':c.to_string(),'method':'ellipsoidal inverse','limitations':'No elevation or network costs; input datum must match.'}

def centrality(nodes,edges,directed,weighted):
    import networkx as nx
    if type(directed) is not bool or type(weighted) is not bool or not isinstance(nodes,list) or not 2<=len(nodes)<=1000 or any(not isinstance(x,str) or not x for x in nodes) or len(set(nodes))!=len(nodes) or len(edges)>10000:raise ValueError('Explicit graph, unique string nodes and model flags required')
    g=nx.DiGraph() if directed else nx.Graph();g.add_nodes_from(nodes)
    for edge in edges:
        if len(edge)!=(3 if weighted else 2):raise ValueError('Edge cost schema mismatch')
        u,v=edge[:2]
        if u not in g or v not in g or u==v or g.has_edge(u,v):raise ValueError('Simple graph with known distinct endpoints required')
        cost=edge[2] if weighted else 1
        if not math.isfinite(cost) or cost<=0:raise ValueError('Positive finite distance cost required')
        g.add_edge(u,v,cost=cost)
    bet=nx.betweenness_centrality(g,weight='cost' if weighted else None,normalized=True)
    out=[]
    for n in nodes:
        row={'id':n,'betweenness':bet[n]}
        if directed:row.update(in_degree=g.in_degree(n)/(len(nodes)-1),out_degree=g.out_degree(n)/(len(nodes)-1))
        else:row['degree']=g.degree(n)/(len(nodes)-1)
        out.append(row)
    return {'results':out,'directed':directed,'weighted':weighted,'limitations':'Positive costs interpreted as distance; centrality is not observed traffic or causal importance.'}

def kernel_density(points,targets,bandwidth_m,weights,crs):
    import numpy as np
    metric(crs);p=coords(points);q=coords(targets,10000);w=np.asarray(weights,dtype=float)
    if w.shape!=(len(p),) or not np.isfinite(w).all() or np.any(w<0) or np.max(w)>1e12 or not math.isfinite(bandwidth_m) or not .001<=bandwidth_m<=1e9:raise ValueError('Explicit bounded weights and positive bandwidth in metres required')
    k=3/(math.pi*bandwidth_m**2)
    values=[]
    for t in q:
        u=np.sum(((p-t)/bandwidth_m)**2,axis=1)
        values.append(float(k*np.sum(w*np.maximum(0,1-u)**2)))
    return {'values':values,'units':'weight per square grid metre','kernel':'quartic','bandwidth_m':bandwidth_m,'edge_correction':'NONE','limitations':'Point evaluation only; no study window, raster cell averaging or boundary correction; assess CRS and bandwidth sensitivity.'}

def rbf(points,values,targets,crs,smoothing,allow_extrapolation=False):
    import numpy as np
    from scipy.interpolate import RBFInterpolator
    from scipy.spatial import Delaunay
    metric(crs);p=coords(points,1000);q=coords(targets,10000);v=np.asarray(values,dtype=float)
    if len(p)<3 or len(np.unique(p,axis=0))!=len(p) or np.linalg.matrix_rank(p-p[0])!=2 or v.shape!=(len(p),) or not np.isfinite(v).all() or np.max(np.abs(v))>1e100 or not math.isfinite(smoothing) or smoothing<0 or type(allow_extrapolation) is not bool:raise ValueError('Distinct noncollinear samples, finite values, explicit smoothing required')
    hull=Delaunay(p);inside=hull.find_simplex(q)>=0
    model=RBFInterpolator(p,v,kernel='thin_plate_spline',smoothing=smoothing,degree=1)
    pred=model(q)
    if not np.isfinite(pred).all():raise ValueError('Nonfinite prediction')
    return {'values':[float(z) if ok or allow_extrapolation else None for z,ok in zip(pred,inside)],'inside_convex_hull':[bool(x) for x in inside],'kernel':'thin_plate_spline','smoothing':smoothing,'limitations':'No tuned parameters, independent spatial validation or uncertainty; extrapolation disabled unless explicit.'}

def curvature(window,dx_m,dy_m,vertical_metres):
    import numpy as np
    a=np.asarray(window,dtype=float)
    if a.shape!=(3,3) or not np.isfinite(a).all() or not all(math.isfinite(v) and v>0 for v in (dx_m,dy_m)) or vertical_metres is not True:raise ValueError('Finite 3x3 DEM and horizontal/vertical metre units required')
    xx=(a[1,2]-2*a[1,1]+a[1,0])/dx_m**2;yy=(a[0,1]-2*a[1,1]+a[2,1])/dy_m**2
    return {'d2z_dx2_per_m':float(xx),'d2z_dy2_per_m':float(yy),'laplacian_per_m':float(xx+yy),'method':'central second differences','limitations':'Laplacian only, not profile or plan curvature; evaluate resolution and sign convention.'}

def profile(source,start,end,step_m,vertical_metres):
    import numpy as np
    import rasterio
    from research_io import digest
    s=Path(source).resolve(strict=True)
    if s.suffix.lower()!='.tif' or s.stat().st_size>500*1024*1024 or vertical_metres is not True or not math.isfinite(step_m) or step_m<=0:raise ValueError('Local GeoTIFF and explicit metre elevation/step required')
    a,b=coords([start,end],2);d=float(np.linalg.norm(b-a))
    if d<=0 or not math.isfinite(d) or d/step_m>10000:raise ValueError('Nonzero bounded transect required')
    before=digest(s)
    with rasterio.open(s) as f:
        if f.driver!='GTiff' or f.count!=1 or f.crs is None or f.scales[0]!=1 or f.offsets[0]!=0:raise ValueError('Single band explicitly scaled GeoTIFF with CRS required')
        c=metric(f.crs);t=f.transform
        if t.b or t.d or t.a<=0 or t.e>=0 or step_m>min(t.a,-t.e):raise ValueError('North-up grid and step no greater than cell spacing required')
        ds=np.linspace(0,d,math.ceil(d/step_m)+1);qs=a+(b-a)*ds[:,None]/d
        z=[]
        for x,y in qs:
            i,j=f.index(x,y)
            if not 0<=i<f.height or not 0<=j<f.width:z.append(None);continue
            v=f.read(1,window=((i,i+1),(j,j+1)),masked=True)[0,0]
            z.append(float(v) if not np.ma.is_masked(v) and np.isfinite(v) else None)
    if digest(s)!=before:raise RuntimeError('Input changed')
    return {'distance_m':ds.tolist(),'elevation_m':z,'crs':c.to_string(),'source_sha256':before,'method':'nearest containing raster cell along equally spaced transect','limitations':'Not bilinear; step cannot guarantee every intersected cell is sampled. No accuracy beyond DEM.'}

def sampled_los(distance_m,elevation_m,observer_height_m,target_height_m,flat_earth_confirmed):
    if flat_earth_confirmed is not True or len(distance_m)!=len(elevation_m) or not 3<=len(distance_m)<=10001 or distance_m[0]!=0 or any(not math.isfinite(x) for x in distance_m) or any(a>=b for a,b in zip(distance_m,distance_m[1:])) or distance_m[-1]>20000 or not all(math.isfinite(x) and x>=0 for x in (observer_height_m,target_height_m)):raise ValueError('Explicit short flat-earth model, ordered samples and nonnegative heights required')
    if any(z is None for z in elevation_m):return {'status':'UNKNOWN_MISSING_ELEVATION','visible':None}
    if any(not math.isfinite(z) for z in elevation_m):raise ValueError('Nonfinite elevation')
    a=elevation_m[0]+observer_height_m;b=elevation_m[-1]+target_height_m
    clearance=[a+(b-a)*d/distance_m[-1]-z for d,z in zip(distance_m[1:-1],elevation_m[1:-1])]
    return {'status':'SAMPLED_MODEL_ONLY','visible':min(clearance)>0,'minimum_interior_clearance_m':min(clearance),'limitations':'No Earth curvature/refraction, buildings, vegetation or sub-sample obstruction; grazing treated as blocked. Not a full viewshed or safety assessment.'}

def areal_interpolation(source_zones,target_zones,crs,uniform_density_confirmed):
    from shapely import wkt
    metric(crs,equal_area=True)
    if uniform_density_confirmed is not True:raise ValueError('Explicit within-source uniform-density assumption required')
    def parse(rows,source):
        if not isinstance(rows,list) or not 1<=len(rows)<=500:raise ValueError('1–500 zones required')
        ids=set();out=[]
        for row in rows:
            id=row['id']
            if not isinstance(id,str) or not id or id in ids:raise ValueError('Unique string zone IDs required')
            ids.add(id);g=wkt.loads(row['wkt'])
            if g.geom_type not in ('Polygon','MultiPolygon') or not g.is_valid or g.is_empty or not math.isfinite(g.area) or g.area<=0:raise ValueError('Valid positive-area polygons required')
            val=row['total'] if source else None
            if source and (not math.isfinite(val) or val<0 or val>1e15):raise ValueError('Finite nonnegative extensive total required')
            for _,h,_ in out:
                if g.intersection(h).area>1e-8:raise ValueError('Within-layer overlap not permitted')
            out.append((id,g,val))
        return out
    s=parse(source_zones,True);t=parse(target_zones,False);result={id:0. for id,_,_ in t};unallocated=0.
    for id,g,v in s:
        parts=[(tid,g.intersection(h).area/g.area*v) for tid,h,_ in t];allocated=math.fsum(x for _,x in parts)
        if allocated>v+max(1e-8,v*1e-9):raise RuntimeError('Source total exceeded')
        unallocated+=max(0,v-allocated)
        for tid,x in parts:result[tid]+=x
    total=math.fsum(v for _,_,v in s);allocated=math.fsum(result.values())
    if not math.isclose(allocated+unallocated,total,rel_tol=1e-9,abs_tol=1e-8):raise RuntimeError('Mass balance failed')
    return {'targets':[{'id':id,'estimated_total':v} for id,v in result.items()],'source_total':total,'allocated_total':allocated,'unallocated_total':unallocated,'limitations':'Area-weighted extensive total with uniform density; no dasymetric ancillary data, independent validation or integer rounding.'}

def landsat_temperature(source,target,product,valid_range,unit,qa_confirmed):
    import numpy as np
    import rasterio
    from research_io import digest
    s=Path(source).resolve(strict=True);t=Path(target)
    if product!='C2_L2_ST' or qa_confirmed is not True or unit not in ('K','C') or len(valid_range)!=2 or any(type(v) is not int for v in valid_range) or not 1<=valid_range[0]<=valid_range[1]<=65535:raise ValueError('Explicit product, documented valid DN range, units and pre-applied QA confirmation required')
    if s.suffix.lower()!='.tif' or t.suffix.lower()!='.tif' or t.exists() or t.is_symlink() or t.resolve()==s or s.stat().st_size>500*1024*1024:raise ValueError('Local input and new TIFF output required')
    before=digest(s)
    with rasterio.open(s) as f:
        if f.driver!='GTiff' or f.count!=1 or f.crs is None or f.width*f.height>10_000_000 or f.dtypes[0]!='uint16' or f.scales[0]!=1 or f.offsets[0]!=0:raise ValueError('Single raw uint16 ST band with known CRS required')
        a=f.read(1,masked=True).astype('float64').filled(np.nan)
        a[(a<valid_range[0])|(a>valid_range[1])|~np.isfinite(a)]=np.nan
        b=a*.00341802+149-(273.15 if unit=='C' else 0);p=f.profile.copy();p.update(dtype='float64',nodata=np.nan,compress='deflate')
        if digest(s)!=before:raise RuntimeError('Source changed')
        with rasterio.open(t,'w',**p) as out:out.write(b,1);out.set_band_unit(1,unit)
    with rasterio.open(t) as out:
        if out.crs!=p['crs'] or out.transform!=p['transform'] or out.units[0]!=unit or not np.allclose(out.read(1),b,equal_nan=True):raise RuntimeError('Temperature raster readback failed')
    if digest(s)!=before:raise RuntimeError('Source changed')
    return {'status':'PARTIAL','units':unit,'valid_cells':int(np.isfinite(b).sum()),'source_sha256':before,'output_sha256':digest(t),'limitations':'Scale existing Level-2 ST, not raw thermal inversion. QA declared by caller, not independently verified; no emissivity retrieval or ground validation.'}

OPERATIONS={'geodesic':geodesic,'centrality':centrality,'kernel-density':kernel_density,'rbf':rbf,'curvature':curvature,'profile':profile,'sampled-los':sampled_los,'areal-interpolation':areal_interpolation,'landsat-temperature':landsat_temperature}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('operation',choices=OPERATIONS);p.add_argument('input');a=p.parse_args()
    f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError('JSON input cap exceeded')
    print(json.dumps(OPERATIONS[a.operation](**json.loads(f.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2,allow_nan=False))

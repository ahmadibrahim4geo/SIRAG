"""Native single-output raster science; explicit units, aligned inputs, NoData and scope."""
import math,heapq
from collections import deque
from pathlib import Path
from research_io import digest
from terrain_native import metric_grid

def _read(paths,limit=5_000_000):
    import numpy as np
    import rasterio
    if not paths or len(paths)>20:raise ValueError('Bounded local raster list required')
    arrays=[];profile=None
    for path in paths:
        p=Path(path).resolve(strict=True)
        if p.suffix.lower()!='.tif' or p.stat().st_size>500*1024*1024:raise ValueError('Local TIFF required')
        with rasterio.open(p) as ds:
            if ds.driver!='GTiff' or ds.count!=1 or ds.crs is None or ds.width*ds.height>limit or ds.scales[0]!=1 or ds.offsets[0]!=0:raise ValueError('Bounded scaled single-band GeoTIFF with CRS required')
            if profile is None:profile=ds.profile.copy()
            elif (ds.crs,ds.transform,ds.height,ds.width)!=(profile['crs'],profile['transform'],profile['height'],profile['width']):raise ValueError('Raster alignment mismatch')
            a=ds.read(1,masked=True).astype('float64').filled(np.nan)
            if np.isinf(a).any():raise ValueError('Infinite raster value')
            arrays.append(a)
    return arrays,profile

def _write(result,profile,paths,target,units,operation,details):
    import numpy as np
    import rasterio
    p=Path(target)
    if p.suffix.lower()!='.tif' or p.exists() or p.is_symlink() or p.resolve() in {Path(x).resolve() for x in paths}:raise ValueError('New TIFF output required')
    if result.shape!=(profile['height'],profile['width']) or np.isinf(result).any():raise ValueError('Invalid result grid')
    # Construct a fresh profile: do not inherit palette, scale or interleave of input.
    profile={k:profile[k] for k in ('crs','transform','height','width')}
    profile.update(driver='GTiff',count=1,dtype='float64',nodata=float('nan'),compress='deflate')
    with rasterio.open(p,'w',**profile) as d:
        d.write(result,1);d.set_band_description(1,operation);d.set_band_unit(1,units)
    with rasterio.open(p) as d:
        if d.crs!=profile['crs'] or d.transform!=profile['transform'] or d.units[0]!=units or not np.array_equal(d.read(1),result,equal_nan=True):raise RuntimeError('Raster round trip failed')
    return {'status':'PARTIAL','operation':operation,'units':units,'valid_cells':int(np.isfinite(result).sum()),'output_sha256':digest(p),**details}

def terrain_product(source,target,operation,vertical_metres,azimuth=315.,altitude=45.):
    import numpy as np
    if vertical_metres is not True or operation not in ('aspect','tpi','tri','hillshade','laplacian','profile-curvature','plan-curvature') or not all(math.isfinite(x) for x in (azimuth,altitude)) or not 0<=azimuth<360 or not 0<=altitude<=90:raise ValueError('Explicit metric DEM and supported terrain product required')
    (a,),p=_read([source]);dx,dy=metric_grid(p)
    if min(a.shape)<3:raise ValueError('3x3 minimum')
    q=[a[i:a.shape[0]-2+i,j:a.shape[1]-2+j] for i in range(3) for j in range(3)]
    c=q[4];gx=(q[2]+2*q[5]+q[8]-q[0]-2*q[3]-q[6])/(8*dx);gy=(q[0]+2*q[1]+q[2]-q[6]-2*q[7]-q[8])/(8*dy)
    norm=gx*gx+gy*gy;aspect=(np.degrees(np.arctan2(-gx,-gy))+360)%360
    neighbors=[q[i] for i in (0,1,2,3,5,6,7,8)]
    xx=(q[3]-2*c+q[5])/(dx*dx);yy=(q[1]-2*c+q[7])/(dy*dy);xy=(q[2]-q[0]-q[8]+q[6])/(4*dx*dy)
    if operation=='aspect':v=np.where(norm>0,aspect,np.nan);unit='degree'
    elif operation=='tpi':v=c-np.mean(neighbors,axis=0);unit='m'
    elif operation=='tri':v=np.sqrt(np.sum([(x-c)**2 for x in neighbors],axis=0));unit='m'
    elif operation=='hillshade':
        slope=np.arctan(np.sqrt(norm));v=np.rint(255*np.clip(np.sin(np.deg2rad(altitude))*np.cos(slope)+np.cos(np.deg2rad(altitude))*np.sin(slope)*np.cos(np.deg2rad(azimuth-aspect)),0,1));unit='relative intensity 0-255'
    elif operation=='laplacian':v=xx+yy;unit='1/m'
    else:
        # Directional second derivative along/down gradient or perpendicular.
        # These are explicitly curvature of z along horizontal directions, not proprietary conventions.
        num=gx*gx*xx+2*gx*gy*xy+gy*gy*yy if operation=='profile-curvature' else gy*gy*xx-2*gx*gy*xy+gx*gx*yy
        v=np.full(c.shape,np.nan);np.divide(num,norm,out=v,where=norm>0);unit='1/m'
    valid=np.isfinite(np.stack(q)).all(axis=0);out=np.full(a.shape,np.nan);out[1:-1,1:-1]=np.where(valid,v,np.nan)
    return _write(out,p,[source],target,unit,operation,{'limitations':'3x3 complete neighborhood only; border and incomplete neighborhoods NoData; grid north; Riley TRI; curvature is directional horizontal second derivative, not a standardized profile/plan curvature convention; hillshade excludes cast shadows.'})

def viewshed_product(source, target, observer_xy, observer_height_m, target_height_m,
                     max_distance_m, vertical_metres, flat_earth_confirmed):
    """Write the bounded cell-centre visibility model to the original metric grid."""
    import numpy as np
    from rasterio.transform import rowcol, xy
    from environment_native import viewshed

    if not isinstance(observer_xy, list) or len(observer_xy) != 2 or not all(
        type(value) in (int, float) and math.isfinite(value)
        for value in (*observer_xy, observer_height_m, target_height_m, max_distance_m)
    ):
        raise ValueError('Finite projected observer [x, y], heights and range required')
    (dem,), profile = _read([source], limit=128 * 128)
    dx, dy = metric_grid(profile)
    transform = profile['transform']
    row, col = map(int, rowcol(transform, *observer_xy, op=math.floor))
    model = viewshed(dem, dx, dy, [row, col], observer_height_m, target_height_m,
                     max_distance_m, vertical_metres, flat_earth_confirmed,
                     distinguish_outside=True)
    result = np.asarray(model['visibility'], dtype='float64')
    outside = int(np.count_nonzero(result == 2))
    return _write(result, profile, [source], target, 'class code', 'viewshed', {
        'model': 'piecewise-constant-cell-centre',
        'crs': profile['crs'].to_string(),
        'class_codes': {'blocked': 0, 'visible': 1, 'outside_range': 2, 'unknown': None},
        'observer_input_xy': observer_xy,
        'observer_cell_row_col': [row, col],
        'observer_model_xy': [float(coordinate) for coordinate in xy(transform, row, col)],
        'visible_cells': model['visible_cells'],
        'blocked_cells': model['blocked_cells'],
        'outside_range_cells': outside,
        'unknown_cells': model['unknown_or_outside_cells'] - outside,
        'limitations': model['limitations'],
    })

# Band roles are explicit and supplied as scaled, QA-masked reflectance.
SPECTRAL={'NDVI':['nir','red'],'NDMI':['nir','swir1'],'NBR':['nir','swir2'],'NBR2':['swir1','swir2'],'NDSI':['green','swir1'],'MNDWI':['green','swir1'],'NDWI-MCFEETERS':['green','nir'],'NDBI':['swir1','nir'],'SAVI':['nir','red'],'EVI':['nir','red','blue'],'MSAVI':['nir','red'],'BSI':['swir1','red','nir','blue']}
def spectral_product(paths,target,index,band_roles,qa_reviewed,savi_l=None):
    import numpy as np
    if index not in SPECTRAL or band_roles!=SPECTRAL[index] or len(paths)!=len(band_roles) or qa_reviewed is not True:raise ValueError('Explicit supported index, ordered band roles and QA review required')
    arrays,p=_read(paths);b=dict(zip(band_roles,arrays));valid=np.isfinite(np.stack(arrays)).all(axis=0)&(np.stack(arrays)>=0).all(axis=0)
    # Negative reflectances are excluded rather than silently clamped.
    if index=='SAVI':
        if savi_l is None or not math.isfinite(savi_l) or not 0<=savi_l<=1:raise ValueError('Explicit SAVI L in [0,1] required')
        num=(1+savi_l)*(b['nir']-b['red']);den=b['nir']+b['red']+savi_l
    elif index=='EVI':
        num=2.5*(b['nir']-b['red']);den=b['nir']+6*b['red']-7.5*b['blue']+1
    elif index=='MSAVI':
        rad=(2*b['nir']+1)**2-8*(b['nir']-b['red']);out=np.where(valid&(rad>=0),(2*b['nir']+1-np.sqrt(np.maximum(rad,0)))/2,np.nan)
        return _write(out,p,paths,target,'dimensionless',index,{'band_roles':band_roles,'limitations':'Scaled QA-masked nonnegative reflectance; no atmospheric correction or ecological interpretation.'})
    elif index=='BSI':
        num=b['swir1']+b['red']-b['nir']-b['blue'];den=b['swir1']+b['red']+b['nir']+b['blue']
    else:
        a,z=arrays;num=a-z;den=a+z
    out=np.full(arrays[0].shape,np.nan);np.divide(num,den,out=out,where=valid&np.isfinite(num)&np.isfinite(den)&(np.abs(den)>1e-12))
    return _write(out,p,paths,target,'dimensionless',index,{'band_roles':band_roles,'savi_l':savi_l if index=='SAVI' else None,'limitations':'Scaled QA-masked nonnegative reflectance; exact band selection is researcher reviewed. No atmospheric correction, automatic classification or cross-sensor harmonization.'})

def cost_distance(cost,source,target,source_code,cost_unit_per_m,connectivity=8,forbid_corner_cutting=True):
    import numpy as np
    if connectivity not in (4,8) or type(forbid_corner_cutting) is not bool or not isinstance(cost_unit_per_m,str) or not cost_unit_per_m.strip() or not math.isfinite(source_code):raise ValueError('Explicit cost units per metre, source code and movement rules required')
    (a,s),p=_read([cost,source],limit=1_000_000);dx,dy=metric_grid(p);h,w=a.shape
    valid=np.isfinite(a)
    if np.any(a[valid]<=0) or np.max(a[valid],initial=0)>1e12:raise ValueError('Strictly positive bounded cost per metre required')
    starts=np.argwhere(np.isfinite(s)&(s==source_code))
    if not len(starts) or any(not valid[y,x] for y,x in starts):raise ValueError('Sources must fall in traversable cells')
    out=np.full(a.shape,np.inf);heap=[]
    for y,x in starts:out[y,x]=0.;heapq.heappush(heap,(0.,int(y),int(x)))
    offsets=[(i,j,math.hypot(i*dy,j*dx)) for i in (-1,0,1) for j in (-1,0,1) if (i or j) and (connectivity==8 or not(i and j))]
    while heap:
        d,y,x=heapq.heappop(heap)
        if d!=out[y,x]:continue
        for i,j,l in offsets:
            yy,xx=y+i,x+j
            if not(0<=yy<h and 0<=xx<w and valid[yy,xx]):continue
            if i and j and forbid_corner_cutting and not(valid[y,xx] and valid[yy,x]):continue
            nd=d+l*(a[y,x]+a[yy,xx])/2
            if nd<out[yy,xx]:out[yy,xx]=nd;heapq.heappush(heap,(nd,yy,xx))
    unreachable=int(np.sum(valid&~np.isfinite(out)));out[~np.isfinite(out)]=np.nan
    return _write(out,p,[cost,source],target,cost_unit_per_m.replace('/m','') if cost_unit_per_m.endswith('/m') else 'accumulated '+cost_unit_per_m,'cost-distance',{'source_count':len(starts),'unreachable_cells':unreachable,'connectivity':connectivity,'forbid_corner_cutting':forbid_corner_cutting,'input_cost_unit_per_m':cost_unit_per_m,'limitations':'Isotropic discrete Dijkstra, mean endpoint impedance times grid distance. No anisotropy, travel time unless input costs are seconds/metre, or field movement validation.'})

def drainage_product(source,target,operation,vertical_metres,flat_policy,outlets=None,stream_threshold_cells=None):
    import numpy as np
    if operation not in ('direction','accumulation','watershed','streams') or vertical_metres is not True or flat_policy not in ('strict','route_to_lower'):raise ValueError('Explicit metre DEM and flat policy required')
    (a,),p=_read([source],limit=1_000_000);dx,dy=metric_grid(p);h,w=a.shape
    z=a.ravel();n=len(z);valid=np.isfinite(z);ids=np.flatnonzero(valid)
    offsets=[(0,1,1),(1,1,2),(1,0,4),(1,-1,8),(0,-1,16),(-1,-1,32),(-1,0,64),(-1,1,128)]
    def neighbors(i):
        y,x=divmod(int(i),w)
        for dy0,dx0,code in offsets:
            yy,xx=y+dy0,x+dx0
            if 0<=yy<h and 0<=xx<w:
                j=yy*w+xx
                if valid[j]:yield j,code,math.hypot(dx0*dx,dy0*dy)
    dest=np.full(n,-1,dtype='int64');direction=np.zeros(n);rank=np.full(n,-1,dtype='int64')
    # Steepest strictly downhill; tie order is explicit. Flats can route to
    # cells already draining downhill, without perturbing elevations.
    for i in ids:
        best=0.
        for j,code,d in neighbors(i):
            s=(z[i]-z[j])/d
            if s>best:best=s;dest[i]=j;direction[i]=code
    if flat_policy=='route_to_lower':
        queue=deque(int(i) for i in ids if dest[i]>=0)
        for i in queue:rank[i]=0
        while queue:
            i=queue.popleft()
            for j,_,_ in neighbors(i):
                if z[j]==z[i] and rank[j]<0 and dest[j]<0:
                    rank[j]=rank[i]+1;dest[j]=i
                    direction[j]=next(code for k,code,_ in neighbors(j) if k==i)
                    queue.append(j)
    # Topological accumulation; each destination receives all upstream cells.
    indeg=np.zeros(n,dtype='int64')
    for i in ids:
        if dest[i]>=0:indeg[dest[i]]+=1
    queue=deque(int(i) for i in ids if indeg[i]==0);acc=np.zeros(n);acc[ids]=1;visited=0
    while queue:
        i=queue.popleft();visited+=1;j=dest[i]
        if j>=0:
            acc[j]+=acc[i];indeg[j]-=1
            if indeg[j]==0:queue.append(int(j))
    if visited!=len(ids):raise RuntimeError('Drainage graph cycle')
    terminals=int(np.sum(valid&(dest<0)))
    if int(np.sum(acc[valid&(dest<0)]))!=len(ids):raise RuntimeError('Contributing-cell conservation failure')
    if operation=='direction':out=direction;unit='D8 code'
    elif operation=='accumulation':out=acc;unit='contributing cells'
    elif operation=='streams':
        if type(stream_threshold_cells) is not int or stream_threshold_cells<1:raise ValueError('Explicit positive stream cell threshold required')
        out=(acc>=stream_threshold_cells).astype(float);unit='binary'
    else:
        if not isinstance(outlets,list) or len(outlets)!=1 or not isinstance(outlets[0],list) or len(outlets[0])!=2 or any(type(x) is not int for x in outlets[0]):raise ValueError('Exactly one explicit [row,col] outlet required')
        y,x=outlets[0]
        if not 0<=y<h or not 0<=x<w or not valid[y*w+x]:raise ValueError('Valid outlet required')
        outlet=y*w+x;out=np.zeros(n);out[outlet]=1;queue=deque([outlet])
        while queue:
            i=queue.popleft()
            for j,_,_ in neighbors(i):
                if dest[j]==i and out[j]==0:out[j]=1;queue.append(j)
        if out.sum()!=acc[outlet]:raise RuntimeError('Catchment and accumulation disagree')
        unit='binary'
    out=np.where(valid,out,np.nan).reshape(h,w)
    return _write(out,p,[source],target,unit,'drainage-'+operation,{'terminal_cells':terminals,'flat_policy':flat_policy,'cell_area_grid_m2':dx*dy,'direction_codes':'E=1,SE=2,S=4,SW=8,W=16,NW=32,N=64,NE=128,terminal=0','limitations':'Single-flow D8 with optional equal-elevation routing toward lower neighbors; unresolvable flats/sinks remain terminal. No external inflow, breach, channel calibration, discharge or hydraulic simulation; basin area uses projected cell area.'})

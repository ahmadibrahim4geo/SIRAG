"""Local raster proximity and depression fill; bounded, no hydrologic calibration."""
import argparse,heapq,json,math
from pathlib import Path
import numpy as np
from geographic_native import metric
from research_io import digest

def fill_depressions(a,connectivity,assumption):
    a=np.asarray(a,dtype=float)
    if a.ndim!=2 or min(a.shape)<2 or a.size>2_000_000 or connectivity not in (4,8) or assumption is not True or np.isinf(a).any():raise ValueError('Bounded DEM and explicitly confirmed artificial depressions required')
    h,w=a.shape;valid=np.isfinite(a);out=a.copy();seen=np.zeros(a.shape,dtype=bool);heap=[]
    for i,j in zip(*np.where(valid)):
        if i in (0,h-1) or j in (0,w-1):seen[i,j]=True;heapq.heappush(heap,(a[i,j],int(i),int(j)))
    if not heap:raise ValueError('No valid outer-edge outlet')
    dirs=[(-1,0),(1,0),(0,-1),(0,1)]
    if connectivity==8:dirs += [(-1,-1),(-1,1),(1,-1),(1,1)]
    while heap:
        z,i,j=heapq.heappop(heap)
        for di,dj in dirs:
            y,x=i+di,j+dj
            if 0<=y<h and 0<=x<w and valid[y,x] and not seen[y,x]:
                seen[y,x]=True;out[y,x]=max(z,a[y,x]);heapq.heappush(heap,(out[y,x],y,x))
    if np.any(valid & ~seen):raise ValueError('Valid component without outer outlet; NoData is a barrier')
    return out

def run(operation,source,target,*,source_code=None,connectivity=8,artificial_sinks_confirmed=False,vertical_metres=False):
    import rasterio
    from scipy.ndimage import distance_transform_edt
    s=Path(source).resolve(strict=True);t=Path(target)
    if s.suffix.lower()!='.tif' or t.suffix.lower()!='.tif' or t.exists() or t.is_symlink() or t.resolve()==s or s.stat().st_size>500*1024*1024:raise ValueError('Local input and new GeoTIFF target required')
    before=digest(s)
    with rasterio.open(s) as f:
        if f.driver!='GTiff' or f.count!=1 or f.crs is None or f.width*f.height>2_000_000 or f.scales[0]!=1 or f.offsets[0]!=0:raise ValueError('Single-band explicit-value GeoTIFF required')
        metric(f.crs);tr=f.transform
        if tr.b or tr.d or tr.a<=0 or tr.e>=0:raise ValueError('North-up grid required')
        a=f.read(1,masked=True).astype('float64').filled(np.nan);valid=np.isfinite(a)
        if operation=='proximity':
            if source_code is None or not math.isfinite(source_code) or not np.any(valid&(a==source_code)):raise ValueError('Explicit source code with at least one valid source cell required')
            b=distance_transform_edt(~(valid&(a==source_code)),sampling=(-tr.e,tr.a));b[~valid]=np.nan;units='m';info={'source_cells':int(np.sum(valid&(a==source_code))),'limitations':'Euclidean distance between cell centres, not barrier or network distance; NoData masked only in output.'}
        elif operation=='fill':
            if vertical_metres is not True:raise ValueError('Metre elevations required')
            b=fill_depressions(a,connectivity,artificial_sinks_confirmed);units='m';change=b-a;info={'changed_cells':int(np.sum(change>0)),'max_fill_m':float(np.nanmax(change)),'limitations':'Priority queue flood from valid outer edge; NoData barrier; flats unresolved, no breach, real depressions must be protected externally. Not flood depth.'}
        else:raise ValueError('Unknown operation')
        p=f.profile.copy();p.update(dtype='float64',nodata=np.nan,compress='deflate')
    if digest(s)!=before:raise RuntimeError('Source changed')
    with rasterio.open(t,'w',**p) as q:q.write(b,1);q.set_band_unit(1,units)
    with rasterio.open(t) as q:
        if q.crs!=p['crs'] or q.transform!=p['transform'] or not np.allclose(q.read(1),b,equal_nan=True):raise RuntimeError('Output readback failed')
    if digest(s)!=before:raise RuntimeError('Source changed')
    return {'status':'PARTIAL','operation':operation,'source_sha256':before,'output_sha256':digest(t),'units':units,**info}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('operation',choices=['proximity','fill']);p.add_argument('source');p.add_argument('target');p.add_argument('--source-code',type=float);p.add_argument('--connectivity',type=int,choices=[4,8],default=8);p.add_argument('--artificial-sinks-confirmed',action='store_true');p.add_argument('--vertical-metres',action='store_true');a=p.parse_args();print(json.dumps(run(a.operation,a.source,a.target,source_code=a.source_code,connectivity=a.connectivity,artificial_sinks_confirmed=a.artificial_sinks_confirmed,vertical_metres=a.vertical_metres),indent=2))

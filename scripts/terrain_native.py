"""Native raster operations on authorized local GeoTIFFs; no implicit reprojection."""
import argparse, json, math
from pathlib import Path
import numpy as np
import rasterio
from rasterio.crs import CRS

def read_grid(path):
    with rasterio.open(path) as d:
        if d.driver!='GTiff' or d.crs is None or d.count!=1 or d.width*d.height>10_000_000: raise ValueError('Single-band GeoTIFF with known CRS and <=10M cells required')
        a=d.read(1,masked=True).astype('float64').filled(np.nan)
        return a,d.profile.copy()

def metric_grid(p):
    from pyproj import CRS as PyCRS
    c=PyCRS.from_user_input(p['crs']); t=p['transform']
    if not c.is_projected or len(c.axis_info)<2 or any(abs(x.unit_conversion_factor-1)>1e-10 for x in c.axis_info[:2]) or t.b!=0 or t.d!=0 or t.a<=0 or t.e>=0:
        raise ValueError('North-up projected metre grid required')
    return t.a,-t.e

def slope(a,dx,dy):
    if a.ndim!=2 or min(a.shape)<3 or not all(math.isfinite(v) and v>0 for v in (dx,dy)): raise ValueError('3x3 minimum and positive metric spacing required')
    out=np.full(a.shape,np.nan)
    q=[a[i:a.shape[0]-2+i,j:a.shape[1]-2+j] for i in range(3) for j in range(3)]
    x=(q[2]+2*q[5]+q[8]-q[0]-2*q[3]-q[6])/(8*dx)
    y=(q[6]+2*q[7]+q[8]-q[0]-2*q[1]-q[2])/(8*dy)
    out[1:-1,1:-1]=np.degrees(np.arctan(np.hypot(x,y)))
    out[~np.isfinite(out)]=np.nan
    return out

def d8(a,dx,dy):
    if a.ndim!=2 or not all(math.isfinite(v) and v>0 for v in (dx,dy)): raise ValueError('Valid metric grid required')
    h,w=a.shape; valid=np.isfinite(a); dest=np.full(h*w,-1,dtype='int64'); acc=np.where(valid,1.,np.nan).ravel()
    neighbors=[(i,j,math.hypot(i*dy,j*dx)) for i in (-1,0,1) for j in (-1,0,1) if i or j]
    for y,x in zip(*np.where(valid)):
        best=0.; target=-1
        for i,j,d in neighbors:
            yy,xx=y+i,x+j
            if 0<=yy<h and 0<=xx<w and valid[yy,xx]:
                grade=(a[y,x]-a[yy,xx])/d
                if grade>best: best=grade; target=yy*w+xx
        dest[y*w+x]=target
    idx=np.flatnonzero(valid.ravel()); order=idx[np.argsort(-a.ravel()[idx],kind='stable')]
    for i in order:
        if dest[i]>=0: acc[dest[i]]+=acc[i]
    return acc.reshape(h,w)

def weighted(grids,weights):
    if not grids or len(grids)!=len(weights) or any(not math.isfinite(w) or w<0 for w in weights) or not math.isclose(sum(weights),1,abs_tol=1e-9,rel_tol=0): raise ValueError('Weights must be nonnegative and sum to 1')
    a=np.stack(grids); result=np.sum(a*np.array(weights)[:,None,None],axis=0); result[~np.isfinite(a).all(axis=0)]=np.nan; return result

def process(operation,inputs,target,weights=None,vertical_metres=False):
    if not inputs: raise ValueError('Input required')
    output=Path(target)
    if output.suffix.lower()!='.tif' or output.exists() or output.is_symlink() or any(output.resolve()==Path(i).resolve() for i in inputs): raise ValueError('New GeoTIFF target required')
    pairs=[read_grid(i) for i in inputs]; a,p=pairs[0]
    if any((q['crs'],q['transform'],g.shape)!=(p['crs'],p['transform'],a.shape) for g,q in pairs): raise ValueError('Grid alignment mismatch')
    if operation in ('slope','flow'):
        if len(inputs)!=1 or not vertical_metres: raise ValueError('Explicit metre elevation confirmation and single DEM required')
        dx,dy=metric_grid(p); result=slope(a,dx,dy) if operation=='slope' else d8(a,dx,dy)
    elif operation=='overlay': result=weighted([g for g,q in pairs],weights or [])
    else: raise ValueError('Unknown operation')
    p.update(driver='GTiff',count=1,dtype='float64',nodata=float('nan'),compress='deflate')
    with rasterio.open(output,'w',**p) as d: d.write(result,1)
    with rasterio.open(output) as d:
        if d.crs!=p['crs'] or d.transform!=p['transform'] or not np.allclose(d.read(1),result,equal_nan=True): raise RuntimeError('Output round-trip verification failed')
    return dict(status='PARTIAL',operation=operation,output=str(output),valid_cells=int(np.isfinite(result).sum()),units={'slope':'degrees','flow':'contributing cells including self','overlay':'normalized criterion units'}[operation],limitations='D8 sinks/flats not filled or routed; no discharge or flood prediction. Scientific input validity and regional validation required.')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('operation',choices=['slope','flow','overlay']); p.add_argument('target'); p.add_argument('inputs',nargs='+'); p.add_argument('--weights',nargs='+',type=float); p.add_argument('--vertical-metres',action='store_true'); a=p.parse_args()
    print(json.dumps(process(a.operation,a.inputs,a.target,a.weights,a.vertical_metres),indent=2))

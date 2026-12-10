"""Local, bounded scientific adapters. No network or automatic installation."""
import argparse, hashlib, json, math
from pathlib import Path

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def netcdf_inventory(path):
    import xarray as xr
    p=Path(path).resolve(strict=True)
    if p.suffix.lower()!='.nc' or not p.is_file() or p.stat().st_size>500*1024*1024:raise ValueError('Local NetCDF <=500 MiB required')
    before=digest(p)
    def scalar(v):
        if hasattr(v,'tolist'):v=v.tolist()
        if isinstance(v,float) and not math.isfinite(v):return str(v)
        if isinstance(v,(str,int,float,bool)) or v is None:return v
        if isinstance(v,(list,tuple)):return [scalar(x) for x in v[:100]]
        return str(v)[:1000]
    try:
        ds_ctx=xr.open_dataset(p,decode_cf=False,mask_and_scale=False,cache=False)
    except OSError:
        if not p.is_file():
            raise
        ds_ctx=xr.open_dataset(p,engine='scipy',decode_cf=False,mask_and_scale=False,cache=False)
    with ds_ctx as ds:
        if len(ds.variables)>1000:raise ValueError('Too many variables')
        variables=[]
        for name,v in ds.variables.items():
            attrs={k:scalar(v.attrs[k]) for k in ('units','standard_name','long_name','calendar','axis','positive','_FillValue','missing_value','scale_factor','add_offset','grid_mapping','cell_methods','bounds') if k in v.attrs}
            variables.append({'name':name,'dimensions':list(v.dims),'shape':list(v.shape),'dtype':str(v.dtype),'coordinate':name in ds.coords,'attributes':attrs})
        result={'status':'PARTIAL','dimensions':dict(ds.sizes),'variables':variables,'conventions':scalar(ds.attrs.get('Conventions')),'source_sha256':before,'limitations':'Metadata only; no CF compliance, calendar decoding, unit conversion, aggregation or CRS inference.'}
    if digest(p)!=before:raise RuntimeError('Input changed')
    return result

def align_raster(source,reference,target,kind):
    import numpy as np
    import rasterio
    from rasterio.warp import reproject,Resampling
    p=Path(target)
    if p.suffix.lower()!='.tif' or p.exists() or p.is_symlink() or p.resolve() in {Path(source).resolve(),Path(reference).resolve()}:raise ValueError('New GeoTIFF output required')
    if kind not in ('categorical','continuous'):raise ValueError('Explicit categorical or continuous data type required')
    before=[digest(x) for x in (source,reference)]
    with rasterio.open(source) as s,rasterio.open(reference) as r:
        if any(d.driver!='GTiff' or d.crs is None or d.count!=1 or d.width*d.height>10_000_000 for d in (s,r)):raise ValueError('Single-band local GeoTIFFs with known CRS and <=10M cells required')
        if any(d.transform.b!=0 or d.transform.d!=0 or d.transform.a<=0 or d.transform.e>=0 for d in (s,r)):raise ValueError('North-up grids required')
        if s.scales[0]!=1 or s.offsets[0]!=0:raise ValueError('Explicitly scaled source required')
        a=s.read(1,masked=True).astype('float64').filled(np.nan)
        a[~np.isfinite(a)]=np.nan
        if kind=='categorical' and (np.any(np.abs(a[np.isfinite(a)])>2**53) or np.any(a[np.isfinite(a)]!=np.floor(a[np.isfinite(a)]))):raise ValueError('Exactly representable integer category codes required')
        b=np.full((r.height,r.width),np.nan)
        resampling=Resampling.nearest if kind=='categorical' else Resampling.bilinear
        reproject(a,b,src_transform=s.transform,src_crs=s.crs,src_nodata=np.nan,dst_transform=r.transform,dst_crs=r.crs,dst_nodata=np.nan,resampling=resampling)
        profile=r.profile.copy();profile.update(driver='GTiff',count=1,dtype='float64',nodata=np.nan,compress='deflate')
        if kind=='categorical' and not set(np.unique(b[np.isfinite(b)]))<=set(np.unique(a[np.isfinite(a)])):raise RuntimeError('Unexpected category generated')
        with rasterio.open(p,'w',**profile) as d:d.write(b,1)
    with rasterio.open(p) as d:
        if d.crs!=profile['crs'] or d.transform!=profile['transform'] or not np.allclose(d.read(1),b,equal_nan=True):raise RuntimeError('Output verification failed')
    if [digest(x) for x in (source,reference)]!=before:raise RuntimeError('Input changed')
    return {'status':'PARTIAL','output':str(p),'source_hashes':before,'output_sha256':digest(p),'kind':kind,'resampling':resampling.name,'valid_cells':int(np.isfinite(b).sum()),'limitations':'Grid alignment only; reference mask is not applied, conservation and scientific scale suitability need review.'}

def welch(a,b,assumptions,confidence=.95):
    import numpy as np
    from scipy import stats
    required=('independent_groups','independent_observations','distribution_appropriate','no_unmodeled_spatial_temporal_dependence','sampling_design_reviewed')
    if not isinstance(assumptions,dict) or any(assumptions.get(k) is not True for k in required):return {'status':'BLOCKED','reason':'Explicit design and assumption review required','test_executed':False}
    if not 0<confidence<1:raise ValueError('Confidence must be between zero and one')
    a,b=(np.asarray(v,dtype=float) for v in (a,b))
    if any(v.ndim!=1 or not 2<=len(v)<=100000 or not np.isfinite(v).all() or np.max(np.abs(v))>1e100 for v in (a,b)):raise ValueError('Bounded finite samples of at least two required')
    va,vb=a.var(ddof=1),b.var(ddof=1);n,m=len(a),len(b);se2=va/n+vb/m
    if se2<=0:raise ValueError('Zero standard error')
    # Scale the df expression to avoid squaring very large variances.
    x,y=(va/n)/se2,(vb/m)/se2;df=1/(x*x/(n-1)+y*y/(m-1))
    diff=float(a.mean()-b.mean());se=math.sqrt(se2);t=diff/se;p=float(2*stats.t.sf(abs(t),df));critical=float(stats.t.ppf((1+confidence)/2,df))
    if not all(math.isfinite(z) for z in (diff,se,t,p,critical)):raise ValueError('Numerical instability')
    return {'status':'PARTIAL','test_executed':True,'method':'Welch two-sided independent-samples t-test','n':[n,m],'mean_difference':diff,'t':t,'degrees_of_freedom':df,'p_value':p,'confidence':confidence,'confidence_interval':[diff-critical*se,diff+critical*se],'assumptions':'User/researcher reviewed declarations; not independently established','limitations':'Mean difference in input units is the effect estimate. Not causal inference or spatially adjusted significance.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('operation',choices=['netcdf','align','welch']);p.add_argument('input');p.add_argument('--reference');p.add_argument('--target');p.add_argument('--kind');a=p.parse_args()
    if a.operation=='netcdf':r=netcdf_inventory(a.input)
    elif a.operation=='align':r=align_raster(a.input,a.reference,a.target,a.kind)
    else:
        config=json.loads(Path(a.input).read_text(encoding='utf-8'));r=welch(config['a'],config['b'],config['assumptions'],config.get('confidence',.95))
    print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))

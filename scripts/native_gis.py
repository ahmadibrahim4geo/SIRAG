"""Optional local native GIS processing. No auto-install, no network, no overwrite.
Requires geopandas for vector tasks, rasterio+numpy for raster tasks.
Use only authorized local paths and scientifically approved parameters."""
import argparse, json, math
from pathlib import Path
def output_path(path, inputs, suffix):
    p=Path(path)
    if p.suffix.lower()!=suffix or p.exists() or p.is_symlink() or any(p.resolve()==Path(x).resolve() for x in inputs):
        raise ValueError("New output path with required suffix is mandatory")
    return p
def vector_operation(operation,source,target,*,layer=None,distance=None,crs=None,mask=None):
    import geopandas as gpd
    path=output_path(target,[source]+([mask] if mask else []),".gpkg")
    g=gpd.read_file(source,layer=layer)
    if g.crs is None: raise ValueError("Unknown CRS")
    if g.empty or not g.geometry.notna().all() or g.geometry.is_empty.any() or not g.geometry.is_valid.all(): raise ValueError("Invalid or missing geometry; repair a copy first")
    if operation=="buffer":
        if not g.crs.is_projected or not all(abs(a.unit_conversion_factor-1)<1e-10 for a in g.crs.axis_info[:2]): raise ValueError("Projected meter CRS required for buffer")
        if distance is None or not math.isfinite(distance) or distance<=0: raise ValueError("Positive buffer distance required")
        result=g.copy(); result.geometry=g.geometry.buffer(distance)
    elif operation=="reproject":
        if not crs: raise ValueError("Target CRS required")
        result=g.to_crs(crs)
    elif operation=="clip":
        if not mask: raise ValueError("Mask required")
        m=gpd.read_file(mask)
        if m.crs is None or m.crs!=g.crs: raise ValueError("Explicit matching CRS required")
        if m.empty or not m.geometry.notna().all() or m.geometry.is_empty.any() or not m.geometry.is_valid.all(): raise ValueError("Invalid mask geometry")
        result=gpd.clip(g,m)
    else: raise ValueError("Unknown vector operation")
    if not result.geometry.is_valid.all(): raise ValueError("Output geometry failed validation")
    result.to_file(path,driver="GPKG",layer="result")
    reopened=gpd.read_file(path,layer="result")
    if len(reopened)!=len(result) or reopened.crs!=result.crs: raise ValueError("Output verification failed")
    return {"status":"PARTIAL","operation":operation,"input_count":len(g),"output_count":len(result),"crs":str(result.crs),"output":str(path),"limitations":"Scientific fitness and native engine cross-check required"}
def raster_ndvi(nir_path,red_path,target,nir_scale=1.0,nir_offset=0.0,red_scale=1.0,red_offset=0.0):
    import numpy as np
    import rasterio
    path=output_path(target,[nir_path,red_path],".tif")
    with rasterio.open(nir_path) as n,rasterio.open(red_path) as r:
        if n.crs is None or n.crs!=r.crs or n.transform!=r.transform or n.shape!=r.shape: raise ValueError("CRS and grid alignment required")
        if n.width*n.height>25_000_000: raise ValueError("Use windowed processing for larger raster")
        a=n.read(1,masked=True).astype("float64")*nir_scale+nir_offset
        b=r.read(1,masked=True).astype("float64")*red_scale+red_offset
        av=a.filled(np.nan); bv=b.filled(np.nan)
        ok=np.isfinite(av)&np.isfinite(bv)&(av>=0)&(bv>=0)&((av+bv)!=0)
        result=np.full(av.shape,-9999,dtype="float32")
        np.divide(av-bv,av+bv,out=result,where=ok,casting="unsafe")
        profile=n.profile.copy(); profile.update(driver="GTiff",count=1,dtype="float32",nodata=-9999,compress="deflate")
        with rasterio.open(path,"w",**profile) as out: out.write(result,1)
    with rasterio.open(path) as check:
        if check.count!=1 or check.nodata!=-9999: raise ValueError("Output validation failed")
    return {"status":"PARTIAL","valid_cells":int(ok.sum()),"output":str(path),"limitations":"Inputs must already be QA/cloud masked and verified reflectances; scaling explicitly supplied; output metadata checked, independent product validation required"}
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("operation",choices=["buffer","clip","reproject","ndvi"]); p.add_argument("source"); p.add_argument("target"); p.add_argument("--layer"); p.add_argument("--distance",type=float); p.add_argument("--crs"); p.add_argument("--mask"); p.add_argument("--red"); p.add_argument("--nir-scale",type=float,default=1); p.add_argument("--nir-offset",type=float,default=0); p.add_argument("--red-scale",type=float,default=1); p.add_argument("--red-offset",type=float,default=0)
    a=p.parse_args()
    if a.operation=="ndvi":
        if not a.red: p.error("--red required")
        result=raster_ndvi(a.source,a.red,a.target,a.nir_scale,a.nir_offset,a.red_scale,a.red_offset)
    else: result=vector_operation(a.operation,a.source,a.target,layer=a.layer,distance=a.distance,crs=a.crs,mask=a.mask)
    print(json.dumps(result,indent=2))

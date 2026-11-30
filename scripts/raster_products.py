"""Paired categorical raster change, local equal-area GeoTIFF only."""
import math
from pathlib import Path
from research_io import digest
from geographic_native import metric

def categorical_change(before,after,target,harmonized_classes_confirmed):
    import numpy as np
    import rasterio
    a,b=(Path(x).resolve(strict=True) for x in (before,after));t=Path(target)
    if harmonized_classes_confirmed is not True or any(x.suffix.lower()!='.tif' or x.stat().st_size>500*1024*1024 for x in (a,b)) or t.suffix.lower()!='.tif' or t.exists() or t.is_symlink() or t.resolve() in (a,b):raise ValueError('Harmonized local classes and new output required')
    hashes=[digest(a),digest(b)]
    with rasterio.open(a) as x,rasterio.open(b) as y:
        if any(r.driver!='GTiff' or r.count!=1 or r.crs is None or r.width*r.height>5_000_000 or r.scales[0]!=1 or r.offsets[0]!=0 or r.dtypes[0] not in ('uint8','int8','uint16','int16','uint32','int32') for r in (x,y)) or (x.crs,x.transform,x.shape)!=(y.crs,y.transform,y.shape):raise ValueError('Aligned single-band integer GeoTIFFs required')
        metric(x.crs,equal_area=True);tr=x.transform
        if tr.b or tr.d or tr.a<=0 or tr.e>=0:raise ValueError('North-up equal-area grid required')
        cell_area=tr.a*(-tr.e);u=x.read(1,masked=True);v=y.read(1,masked=True)
        valid=~(np.ma.getmaskarray(u)|np.ma.getmaskarray(v));grid=np.full(x.shape,255,dtype='uint8');grid[valid]=(u.data[valid]!=v.data[valid]).astype('uint8')
        pair=np.column_stack((u.data[valid].astype('int64'),v.data[valid].astype('int64')))
        uniq,counts=np.unique(pair,axis=0,return_counts=True)
        if len(uniq)>10000:raise ValueError('Too many class transitions')
        transitions=[{'from':int(i),'to':int(j),'cells':int(n),'area_m2':float(n*cell_area)} for (i,j),n in zip(uniq,counts)]
        p=x.profile.copy();p.update(dtype='uint8',nodata=255,compress='deflate')
    if [digest(a),digest(b)]!=hashes:raise RuntimeError('Inputs changed')
    with rasterio.open(t,'w',**p) as out:out.write(grid,1)
    with rasterio.open(t) as out:
        if out.crs!=p['crs'] or out.transform!=p['transform'] or not np.array_equal(out.read(1),grid):raise RuntimeError('Raster readback failed')
    return {'status':'PARTIAL','transitions':transitions,'compared_cells':int(valid.sum()),'changed_cells':int((grid==1).sum()),'missing_cells':int((grid==255).sum()),'cell_area_m2':float(cell_area),'output_sha256':digest(t),'limitations':'Paired classification comparison, not error-adjusted change or causal interpretation.'}

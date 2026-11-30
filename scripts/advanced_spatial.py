"""Bounded spatial-model components. Explicit assumptions, not scientific acceptance."""
import argparse,json,math
from pathlib import Path
from geographic_native import coords,metric

def _values(values,n):
    import numpy as np
    v=np.asarray(values,dtype=float)
    if v.shape!=(n,) or not np.isfinite(v).all() or np.max(np.abs(v))>1e50:raise ValueError('Finite aligned observations required')
    return v

def ordinary_kriging(points,values,targets,crs,range_m,sill,stationarity_confirmed,allow_extrapolation=False):
    import numpy as np
    from scipy.spatial.distance import cdist
    from scipy.spatial import Delaunay
    metric(crs);p=coords(points,500);q=coords(targets,2000);v=_values(values,len(p))
    if len(p)<3 or len(np.unique(p,axis=0))!=len(p) or np.linalg.matrix_rank(p-p[0])!=2 or not math.isfinite(range_m) or range_m<=0 or not math.isfinite(sill) or sill<=0 or stationarity_confirmed is not True or type(allow_extrapolation) is not bool:raise ValueError('Distinct noncollinear samples, positive covariance scale and explicit stationarity required')
    n=len(p);C=np.exp(-cdist(p,p)/range_m);A=np.block([[C,np.ones((n,1))],[np.ones((1,n)),np.zeros((1,1))]])
    if np.linalg.cond(A)>1e12:raise ValueError('Ill-conditioned kriging system')
    inside=Delaunay(p).find_simplex(q)>=0;out=[]
    for t,ok in zip(q,inside):
        if not ok and not allow_extrapolation:out.append(None);continue
        cov=np.exp(-cdist(p,t[None,:])[:,0]/range_m);w=np.linalg.solve(A,np.r_[cov,1.])[:n];var=float(sill*(1-2*w@cov+w@C@w))
        if abs(w.sum()-1)>1e-8 or var<-1e-8*sill:raise RuntimeError('Kriging constraint or variance failed')
        out.append({'prediction':float(w@v),'model_variance':max(0,var)})
    return {'results':out,'inside_convex_hull':inside.tolist(),'covariance':'sill * exp(-distance / range_m), zero nugget','limitations':'User-supplied covariance, no fitting, anisotropy or independent calibration; variance is model-based.'}

def local_regression(points,values,predictors,targets,crs,bandwidth_m):
    import numpy as np
    from scipy.spatial.distance import cdist
    metric(crs);p=coords(points,1000);q=coords(targets,1000);v=_values(values,len(p));X=np.asarray(predictors,dtype=float)
    if X.ndim!=2 or X.shape[0]!=len(p) or not 1<=X.shape[1]<=10 or len(p)<=X.shape[1]+2 or not np.isfinite(X).all() or not math.isfinite(bandwidth_m) or bandwidth_m<=0:raise ValueError('Aligned numeric predictors and explicit bandwidth required')
    X=np.column_stack([np.ones(len(p)),X]);results=[]
    for dist in cdist(q,p):
        w=np.exp(-.5*(dist/bandwidth_m)**2);eff=w.sum()**2/(w@w) if w@w else 0
        WX=X*np.sqrt(w[:,None])
        if eff<=X.shape[1]+1 or np.linalg.matrix_rank(WX)<X.shape[1] or np.linalg.cond(WX)>1e10:results.append(None);continue
        b=np.linalg.lstsq(WX,v*np.sqrt(w),rcond=None)[0];results.append({'coefficients':b.tolist(),'effective_n':float(eff)})
    return {'results':results,'kernel':'fixed Gaussian','limitations':'Local weighted least squares; no MGWR, bandwidth selection, inference, or independent spatial CV.'}

def point_pattern(points,window,crs,simulations,seed,csr_confirmed):
    import numpy as np
    from scipy.spatial import cKDTree
    metric(crs);p=coords(points,1000);w=np.asarray(window,dtype=float)
    if len(p)<2 or len(np.unique(p,axis=0))!=len(p) or w.shape!=(4,) or not np.isfinite(w).all() or not np.all(w[2:]>w[:2]) or not np.all((p>=w[:2])&(p<=w[2:])) or type(simulations) is not int or not 99<=simulations<=999 or type(seed) is not int or not 0<=seed<2**32 or csr_confirmed is not True:raise ValueError('Distinct points in explicit rectangular CSR window and bounded seed/simulations required')
    stat=lambda x:float(cKDTree(x).query(x,k=2)[0][:,1].mean())
    observed=stat(p);rng=np.random.default_rng(seed);s=np.array([stat(rng.uniform(w[:2],w[2:],size=p.shape)) for _ in range(simulations)])
    return {'observed_mean_nn_m':observed,'simulated_mean_nn_m':float(s.mean()),'lower_tail_p':float((1+np.sum(s<=observed))/(simulations+1)),'upper_tail_p':float((1+np.sum(s>=observed))/(simulations+1)),'seed':seed,'limitations':'Conditional uniform rectangular CSR, same window in simulations, no inhomogeneous or irregular-window test; tails not combined.'}

def compactness(area_m2,perimeter_m,common_boundary_confirmed):
    if common_boundary_confirmed is not True or not all(math.isfinite(x) and x>0 for x in (area_m2,perimeter_m)):raise ValueError('Consistent metric boundary required')
    z=4*math.pi*(area_m2/perimeter_m)/perimeter_m
    if not 0<z<=1+1e-8:raise ValueError('Area/perimeter inconsistent')
    return {'polsby_popper':min(1,z),'limitations':'Shape compactness only, not a complete urban sprawl metric; resolution and multipart policy affect result.'}

def horizon(azimuths,distances_m,elevations_m,observer_elevation_m,flat_earth_confirmed):
    import numpy as np
    a=np.asarray(azimuths,dtype=float);d=np.asarray(distances_m,dtype=float);z=np.asarray(elevations_m,dtype=float)
    if flat_earth_confirmed is not True or a.ndim!=1 or not 1<=len(a)<=720 or not np.isfinite(a).all() or np.any((a<0)|(a>=360)) or len(np.unique(a))!=len(a) or d.ndim!=1 or not 1<=len(d)<=10000 or not np.isfinite(d).all() or np.any(d<=0) or np.any(np.diff(d)<=0) or z.shape!=(len(a),len(d)) or not math.isfinite(observer_elevation_m):raise ValueError('Explicit ordered radial distances and azimuths, flat-earth metre model required')
    out=[]
    for row in z:
        if not np.isfinite(row).all():out.append(None);continue
        angle=np.degrees(np.arctan2(row-observer_elevation_m,d));i=int(np.argmax(angle));out.append({'elevation_angle_deg':float(angle[i]),'distance_m':float(d[i])})
    return {'azimuth_deg':a.tolist(),'horizon':out,'limitations':'Sampled radial profiles only; no DEM raytracing, curvature, refraction, complete viewshed or photograph.'}

OPERATIONS={'ordinary-kriging':ordinary_kriging,'local-regression':local_regression,'point-pattern':point_pattern,'compactness':compactness,'horizon':horizon}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('operation',choices=OPERATIONS);p.add_argument('input');a=p.parse_args();f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError('JSON input cap exceeded')
    print(json.dumps(OPERATIONS[a.operation](**json.loads(f.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2,allow_nan=False))

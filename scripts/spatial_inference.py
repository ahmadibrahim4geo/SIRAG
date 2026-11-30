"""Explicit randomization inference, not automatic proof of spatial clusters."""
import argparse,json,math
from pathlib import Path

def adjust_pvalues(p_values,method='holm'):
    """Holm FWER control under arbitrary dependence; BH requires appropriate dependence."""
    import numpy as np
    p=np.asarray(p_values,dtype=float)
    if p.ndim!=1 or not len(p) or not np.isfinite(p).all() or np.any((p<0)|(p>1)) or method not in ('holm','bonferroni','bh'):raise ValueError('Finite p values in [0,1] and explicit adjustment required')
    n=len(p);order=np.argsort(p,kind='stable');q=p[order]
    if method=='holm':v=np.maximum.accumulate(q*np.arange(n,0,-1))
    elif method=='bonferroni':v=q*n
    else:v=np.minimum.accumulate((q*n/np.arange(1,n+1))[::-1])[::-1]
    out=np.empty(n);out[order]=np.minimum(1,v);return out.tolist()

def spatial_permutation(values,weights,ids,statistic,permutations,seed,alternative,alpha,assumptions,adjustment='holm'):
    """Global Moran: unconditional permutations. Local Moran/Gi*: conditional on focal value."""
    import numpy as np
    n=len(values)
    if not 4<=n<=300 or not isinstance(ids,list) or len(ids)!=n or any(not isinstance(x,str) or not x for x in ids) or len(set(ids))!=n or statistic not in ('global-moran','local-moran','gi-star') or type(permutations) is not int or not 99<=permutations<=9999 or type(seed) is not int or not 0<=seed<2**32 or alternative not in ('greater','less','two-sided') or not math.isfinite(alpha) or not 0<alpha<1 or adjustment not in ('holm','bonferroni','bh'):raise ValueError('Explicit bounded sample, statistic, alternative, seed and permutation settings required')
    required=('exchangeability_reviewed','weight_design_reviewed','sampling_design_reviewed','multiple_testing_family_reviewed')
    if not isinstance(assumptions,dict) or any(assumptions.get(k) is not True for k in required) or adjustment=='bh' and assumptions.get('bh_dependence_reviewed') is not True:return {'status':'BLOCKED','test_executed':False,'reason':'Randomization, weight and multiple testing assumptions require review'}
    x=np.asarray(values,dtype=float);w=np.asarray(weights,dtype=float)
    if x.shape!=(n,) or w.shape!=(n,n) or not np.isfinite(x).all() or not np.isfinite(w).all() or np.max(np.abs(x))>1e50 or np.any(w<0) or np.max(w)>1e6:raise ValueError('Finite aligned values and nonnegative weights required')
    z=x-x.mean();m2=float(z@z/n)
    if m2<=0:raise ValueError('Constant or degenerate values')
    if statistic=='gi-star':
        if np.any(np.diag(w)<=0):raise ValueError('Gi* requires positive self weight')
    elif np.any(np.diag(w)!=0):raise ValueError('Moran requires zero diagonal')
    rng=np.random.default_rng(seed)
    def tail(observed,simulated):
        # Conservative equal-tail two-sided Monte Carlo p; includes ties.
        lo=(1+int(np.sum(simulated<=observed)))/(permutations+1)
        hi=(1+int(np.sum(simulated>=observed)))/(permutations+1)
        return hi if alternative=='greater' else lo if alternative=='less' else min(1.,2*min(lo,hi))
    if statistic=='global-moran':
        if w.sum()<=0 or np.any(w.sum(axis=1)==0):raise ValueError('Global test requires no islands; revise study units explicitly')
        factor=n/(w.sum()*(z@z))
        obs=float(factor*z@w@z)
        simulated=[]
        for _ in range(permutations):
            a=rng.permutation(z);simulated.append(float(factor*a@w@a))
        sim=np.asarray(simulated)
        return {'status':'PARTIAL','test_executed':True,'statistic':statistic,'observed':obs,'expected_under_randomization':-1/(n-1),'permutation_mean':float(sim.mean()),'p_value':tail(obs,sim),'alternative':alternative,'permutations':permutations,'seed':seed,'alpha':alpha,'null':'Unconditional random relabeling with fixed weights','limitations':'Exchangeability is not independently verified; no causal or model-adjusted inference.'}
    result=[];tested=[]
    for i in range(n):
        nonself=w[i].copy();nonself[i]=0;neighbors=np.flatnonzero(nonself)
        row={'id':ids[i],'observed':None,'p_value':None,'p_adjusted':None,'significant':False,'pattern':None,'reason':None}
        result.append(row)
        if not len(neighbors):row['reason']='ISOLATE';continue
        if statistic=='local-moran':
            factor=z[i]/m2;offset=0.;obs=float(factor*(nonself@z))
            lag=float(nonself@z);row['pattern']='BOUNDARY' if z[i]==0 or lag==0 else ('H' if z[i]>0 else 'L')+('H' if lag>0 else 'L')
        else:
            # Standardized weighted sum (Gi* z-score). Conditional null retains focal value.
            s=w[i].sum();den=math.sqrt(m2)*math.sqrt(max(0.,(n*(w[i]@w[i])-s*s)/(n-1)))
            if den<=0:row['reason']='DEGENERATE_WEIGHTS';continue
            factor=1/den;offset=w[i,i]*z[i];obs=float((w[i]@z)/den)
            row['pattern']='HIGH_SCORE' if obs>0 else 'LOW_SCORE' if obs<0 else 'BOUNDARY'
        pool=np.delete(z,i);weights_i=nonself[neighbors];sim=np.empty(permutations)
        for k in range(permutations):sim[k]=factor*(float(weights_i@rng.choice(pool,size=len(neighbors),replace=False))+offset)
        if np.ptp(sim)<=1e-14*max(1.,abs(obs),float(np.max(np.abs(sim)))):row.update(observed=obs,reason='DEGENERATE_NULL');continue
        row.update(observed=obs,p_value=tail(obs,sim),permutation_mean=float(sim.mean()));tested.append(i)
    if tested:
        # Use family including untestable units as p=1 (conservative).
        adj=adjust_pvalues([x['p_value'] if x['p_value'] is not None else 1. for x in result],adjustment)
        for i in tested:result[i].update(p_adjusted=adj[i],significant=adj[i]<=alpha)
    return {'status':'PARTIAL','test_executed':True,'statistic':statistic,'results':result,'tested_count':len(tested),'family_size':n,'adjustment':adjustment,'alternative':alternative,'alpha':alpha,'permutations':permutations,'seed':seed,'null':'Conditional random relabeling excluding fixed focal observation','limitations':'Pattern is descriptive unless adjusted significance passes; Gi* conditional null differs from normal-approximation or unconditional tests. Weights and exchangeability need scientific review; no regional or causal inference.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');a=p.parse_args();f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError('Input limit')
    print(json.dumps(spatial_permutation(**json.loads(f.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2,allow_nan=False))

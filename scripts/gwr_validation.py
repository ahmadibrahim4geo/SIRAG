"""Fixed candidate-bandwidth Gaussian GWR, nested spatial-block evaluation.
Not MGWR, causal inference or full spatial model certification."""
import argparse,json,math
from pathlib import Path
from geographic_native import metric,coords

def gwr_nested_cv(samples,crs,bandwidths_m,minimum_separation_m,design_reviewed):
    import numpy as np
    from scipy.spatial.distance import cdist
    metric(crs)
    if design_reviewed is not True or not isinstance(samples,list) or not 24<=len(samples)<=500 or not isinstance(bandwidths_m,list) or not 1<=len(bandwidths_m)<=12 or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<v<=1e8 for v in bandwidths_m) or len(set(bandwidths_m))!=len(bandwidths_m) or type(minimum_separation_m) not in (int,float) or not math.isfinite(minimum_separation_m) or minimum_separation_m<=0:raise ValueError("Reviewed block design, bounded candidate bandwidths and minimum separation required")
    if any(not isinstance(s,dict) or set(s)!={"id","block","xy","features","target"} or not isinstance(s["id"],str) or not s["id"] or not isinstance(s["block"],str) or not s["block"] for s in samples) or len({s["id"] for s in samples})!=len(samples):raise ValueError("Exact unique sample and block IDs required")
    p=coords([s["xy"] for s in samples],500)
    if len(np.unique(p,axis=0))!=len(p):raise ValueError("Duplicate coordinates")
    X=np.asarray([s["features"] for s in samples],dtype=float);y=np.asarray([s["target"] for s in samples],dtype=float)
    if X.ndim!=2 or not 1<=X.shape[1]<=8 or y.shape!=(len(p),) or not np.isfinite(X).all() or not np.isfinite(y).all() or np.max(np.abs(X))>1e12 or np.max(np.abs(y))>1e12:raise ValueError("Bounded numeric response and predictors required")
    b=np.array([s["block"] for s in samples]);blocks=sorted(set(b))
    if not 4<=len(blocks)<=8:raise ValueError("Nested evaluation needs 4–8 spatial blocks")
    dist=cdist(p,p)
    for k in blocks:
        tr=np.flatnonzero(b!=k);te=np.flatnonzero(b==k)
        if len(te)<3 or dist[np.ix_(te,tr)].min()<minimum_separation_m:raise ValueError("Invalid block size or spatial separation")
    def predict(tr,te,bw=None):
        # Training-only scaling, then transform test with the same parameters.
        center=X[tr].mean(axis=0);scale=X[tr].std(axis=0)
        if len(tr)<=X.shape[1]+2 or np.any(scale<=1e-12):raise ValueError("Insufficient or degenerate training design")
        a=np.column_stack((np.ones(len(tr)),(X[tr]-center)/scale));v=np.column_stack((np.ones(len(te)),(X[te]-center)/scale))
        out=[]
        for j,i in enumerate(te):
            if bw is None:w=np.ones(len(tr))
            else:
                logw=-.5*(dist[i,tr]/bw)**2;w=np.exp(logw-logw.max())
            eff=w.sum()**2/(w@w)
            aw=a*np.sqrt(w)[:,None]
            if eff<=a.shape[1]+1 or np.linalg.matrix_rank(aw)<a.shape[1] or np.linalg.cond(aw)>1e8:raise ValueError("Local design insufficient or ill-conditioned")
            beta=np.linalg.lstsq(aw,y[tr]*np.sqrt(w),rcond=None)[0]
            out.append(float(v[j]@beta))
        return np.array(out)
    rows=[];folds=[]
    for hold in blocks:
        outer_train=np.flatnonzero(b!=hold);outer_test=np.flatnonzero(b==hold);scores=[]
        for bw in sorted(bandwidths_m):
            errors=[]
            try:
                for inner in blocks:
                    if inner==hold:continue
                    tr=outer_train[b[outer_train]!=inner];te=outer_train[b[outer_train]==inner]
                    errors.extend((predict(tr,te,bw)-y[te]).tolist())
            except ValueError:continue
            scores.append((float(np.mean(np.square(errors))),bw))
        if not scores:raise ValueError("No valid candidate bandwidth in inner folds: "+hold)
        mse,bw=min(scores);pred=predict(outer_train,outer_test,bw);baseline=predict(outer_train,outer_test)
        folds.append({"held_out_block":hold,"selected_bandwidth_m":bw,"inner_mse":mse,"valid_candidates":len(scores),"test_count":len(outer_test)})
        for j,i in enumerate(outer_test):rows.append({"id":samples[i]["id"],"block":hold,"observed":float(y[i]),"predicted":float(pred[j]),"global_ols_baseline":float(baseline[j])})
    if len(rows)!=len(samples) or len({x["id"] for x in rows})!=len(samples):raise RuntimeError("Incomplete outer holdout")
    def scores(k):
        d=np.array([x[k]-x["observed"] for x in rows]);return {"rmse":float(np.sqrt(np.mean(d*d))),"mae":float(np.mean(np.abs(d))),"bias":float(np.mean(d))}
    return {"status":"PARTIAL","kernel":"fixed Gaussian","candidate_bandwidths_m":sorted(bandwidths_m),"folds":folds,"predictions":rows,"gwr_metrics":scores("predicted"),"ols_baseline_metrics":scores("global_ols_baseline"),"limitations":"Nested leave-one-spatial-block-out selection among supplied bandwidths. No multiscale MGWR, coefficient significance, generalization to another region, independent final calibration or causal interpretation."}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("input");a=p.parse_args();f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError("Input cap")
    print(json.dumps(gwr_nested_cv(**json.loads(f.read_text(encoding="utf-8"))),ensure_ascii=False,indent=2,allow_nan=False))

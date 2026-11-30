"""Explicit held-out spatial block CV for interpolation and machine learning.
No automatic parameter tuning, feature selection, or cross-fold preprocessing."""
import math,argparse,json
from pathlib import Path
from geographic_native import metric,coords

def _scores(observed,predicted):
    import numpy as np
    o=np.asarray(observed,dtype=float);p=np.asarray(predicted,dtype=float);d=p-o
    return {'count':len(d),'bias':float(d.mean()),'mae':float(np.abs(d).mean()),'rmse':float(np.sqrt(np.mean(d*d)))}

def spatial_cv(samples,algorithm,task,crs,minimum_separation_m,parameters,design_reviewed,feature_names=None,allow_extrapolation=False):
    import numpy as np
    from scipy.spatial import cKDTree,Delaunay
    from scipy.spatial.distance import cdist
    from sklearn.metrics import confusion_matrix
    from spatial_models_native import fit_model
    from advanced_spatial import ordinary_kriging
    from geographic_native import rbf
    metric(crs)
    if design_reviewed is not True or type(allow_extrapolation) is not bool or not math.isfinite(minimum_separation_m) or minimum_separation_m<=0 or not isinstance(samples,list) or not 12<=len(samples)<=1000 or algorithm not in ('idw','rbf','kriging','random-forest','xgboost') or task not in ('classification','regression') or not isinstance(parameters,dict):raise ValueError('Reviewed bounded spatial block design and explicit model settings required')
    interpolator=algorithm in ('idw','rbf','kriging')
    if interpolator and task!='regression':raise ValueError('Interpolation requires numeric response')
    keys={'id','block','xy','target'} if interpolator else {'id','block','xy','target','features'}
    if any(not isinstance(s,dict) or set(s)!=keys or not isinstance(s['id'],str) or not s['id'] or not isinstance(s['block'],str) or not s['block'] for s in samples):raise ValueError('Exact sample schema and explicit block IDs required')
    if len({s['id'] for s in samples})!=len(samples):raise ValueError('Duplicate sample ID')
    p=coords([s['xy'] for s in samples],1000)
    if len(np.unique(p,axis=0))!=len(p):raise ValueError('Duplicate coordinates')
    blocks=sorted({s['block'] for s in samples})
    if not 3<=len(blocks)<=10:raise ValueError('3–10 declared spatial blocks required')
    b=np.array([s['block'] for s in samples]);targets=[s['target'] for s in samples]
    if task=='regression':
        y=np.asarray(targets,dtype=float)
        if y.shape!=(len(p),) or not np.isfinite(y).all() or np.max(np.abs(y))>1e20:raise ValueError('Finite numeric response required')
    else:
        if any(not isinstance(v,str) or not v for v in targets):raise ValueError('Explicit string class labels required')
        y=np.array(targets);labels=sorted(set(targets))
    # Preflight all folds; no silently skipped or leaked fold.
    folds=[]
    for block in blocks:
        te=np.flatnonzero(b==block);tr=np.flatnonzero(b!=block)
        if len(te)<2 or len(tr)<6:raise ValueError('At least 2 validation and 6 training observations per fold')
        sep=float(cKDTree(p[tr]).query(p[te],k=1)[0].min())
        if sep<minimum_separation_m:raise ValueError('Fold '+block+' violates minimum spatial separation')
        if task=='classification' and set(y[tr])!=set(labels):raise ValueError('Training fold misses a class: '+block)
        folds.append((block,tr,te,sep))
    if interpolator:
        expected={'idw':{'power'},'rbf':{'smoothing'},'kriging':{'range_m','sill','stationarity_confirmed'}}[algorithm]
    else:expected={'seed','n_estimators','max_depth'}
    if set(parameters)!=expected:raise ValueError('Exact algorithm-specific parameter set required')
    output=[];fold_results=[]
    for block,tr,te,sep in folds:
        if interpolator:
            if np.linalg.matrix_rank(p[tr]-p[tr][0])!=2:raise ValueError('Noncollinear training points required')
            inside=Delaunay(p[tr]).find_simplex(p[te])>=0
            if not allow_extrapolation and not inside.all():raise ValueError('Fold '+block+' requires extrapolation; revise validation design or explicitly allow it')
            if algorithm=='idw':
                power=parameters['power']
                if not math.isfinite(power) or not .1<=power<=10:raise ValueError('Explicit IDW power 0.1–10 required')
                dist=cdist(p[te],p[tr]);weights=(dist/dist.min(axis=1)[:,None])**(-power);pred=(weights@y[tr])/weights.sum(axis=1)
            elif algorithm=='rbf':
                pred=np.array(rbf(p[tr].tolist(),y[tr].tolist(),p[te].tolist(),crs,parameters['smoothing'],allow_extrapolation)['values'])
            else:
                result=ordinary_kriging(p[tr].tolist(),y[tr].tolist(),p[te].tolist(),crs,parameters['range_m'],parameters['sill'],parameters['stationarity_confirmed'],allow_extrapolation)
                pred=np.array([v['prediction'] for v in result['results']])
            base=np.full(len(te),y[tr].mean())
        else:
            def partition(indices):return {'id':[samples[i]['id'] for i in indices],'xy':p[indices].tolist(),'block':b[indices].tolist(),'features':[samples[i]['features'] for i in indices],'target':y[indices].tolist()}
            result=fit_model(algorithm,task,partition(tr),partition(te),crs,minimum_separation_m,parameters['seed'],parameters['n_estimators'],parameters['max_depth'],feature_names)
            pred=np.array([v for _,v in result['test_predictions']])
            if task=='classification':
                classes,counts=np.unique(y[tr],return_counts=True);base=np.full(len(te),classes[np.argmax(counts)])
            else:base=np.full(len(te),y[tr].mean())
            inside=None
        if task=='regression':
            metrics=_scores(y[te],pred);baseline=_scores(y[te],base)
        else:metrics={'count':len(te),'accuracy':float(np.mean(y[te]==pred))};baseline={'count':len(te),'accuracy':float(np.mean(y[te]==base))}
        fold_results.append({'held_out_block':block,'train_count':len(tr),'test_count':len(te),'minimum_observed_separation_m':sep,'metrics':metrics,'baseline':baseline,'outside_training_hull_count':int((~inside).sum()) if inside is not None else None})
        for j,i in enumerate(te):output.append({'id':samples[i]['id'],'block':block,'observed':y[i].item(),'predicted':pred[j].item(),'baseline':base[j].item(),'inside_training_hull':bool(inside[j]) if inside is not None else None})
    if len(output)!=len(samples) or len({x['id'] for x in output})!=len(samples):raise RuntimeError('Out-of-fold accounting failed')
    o=[v['observed'] for v in output];pred=[v['predicted'] for v in output];base=[v['baseline'] for v in output]
    if task=='regression':metrics=_scores(o,pred);baseline=_scores(o,base)
    else:
        metrics={'count':len(o),'accuracy':float(np.mean(np.array(o)==np.array(pred))),'labels':labels,'confusion_matrix':confusion_matrix(o,pred,labels=labels).tolist()};baseline={'count':len(o),'accuracy':float(np.mean(np.array(o)==np.array(base)))}
    return {'status':'PARTIAL','algorithm':algorithm,'task':task,'parameters':parameters,'folds':fold_results,'predictions':output,'pooled_metrics':metrics,'pooled_baseline':baseline,'limitations':'Declared leave-one-spatial-block-out evaluation with fixed parameters, no tuning or independent regional test. Spatial separation does not establish independence; extrapolation, sampling design, preprocessing leakage and uncertainty require review.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');a=p.parse_args();f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError('Input limit')
    print(json.dumps(spatial_cv(**json.loads(f.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2,allow_nan=False))

"""Explicit, bounded local models. No auto-tuning or scientific certification."""
import argparse,json,math
from pathlib import Path
from geographic_native import metric,coords

def spatial_error(response,predictors,weights,lambda_value,assumptions_reviewed):
    """Spatial-error GLS conditional on a supplied lambda; not lambda estimation."""
    import numpy as np
    y=np.asarray(response,dtype=float);x=np.asarray(predictors,dtype=float);w=np.asarray(weights,dtype=float)
    if y.ndim!=1 or not 4<=len(y)<=1000 or x.ndim!=2 or x.shape[0]!=len(y) or not 1<=x.shape[1]<=20 or len(y)<=x.shape[1]+2 or w.shape!=(len(y),len(y)) or any(not np.isfinite(a).all() or np.max(np.abs(a))>1e50 for a in (y,x,w)) or assumptions_reviewed is not True:raise ValueError('Aligned finite design and reviewed assumptions required')
    if not math.isfinite(lambda_value) or abs(lambda_value)>=1 or np.any(w<0) or np.any(np.diag(w)!=0) or not np.allclose(w.sum(axis=1),1,atol=1e-10,rtol=0):raise ValueError('Explicit |lambda|<1 and row-standardized nonnegative zero-diagonal weights without islands required')
    X=np.column_stack((np.ones(len(y)),x));A=np.eye(len(y))-lambda_value*w
    ax=A@X;ay=A@y
    if np.linalg.matrix_rank(ax)!=X.shape[1] or np.linalg.cond(ax)>1e10:raise ValueError('Rank deficient or ill-conditioned design')
    beta=np.linalg.lstsq(ax,ay,rcond=None)[0];r=y-X@beta;filtered=A@r
    def moran(v):
        z=v-v.mean();den=z@z
        return float(len(v)/w.sum()*(z@w@z)/den) if den>1e-20 else None
    return {'status':'PARTIAL','coefficients':beta.tolist(),'lambda_fixed':lambda_value,'residuals':r.tolist(),'filtered_residuals':filtered.tolist(),'residual_moran_descriptive':moran(r),'filtered_moran_descriptive':moran(filtered),'limitations':'Conditional spatial error model with externally supplied lambda; no lambda fitting, standard errors, p values, causality or independent validation.'}

def fit_model(algorithm,task,train,test,crs,minimum_separation_m,seed,n_estimators,max_depth,feature_names):
    import numpy as np
    from scipy.spatial import cKDTree
    from importlib.metadata import version
    from sklearn.metrics import confusion_matrix,accuracy_score,mean_absolute_error,mean_squared_error
    metric(crs)
    if algorithm not in ('random-forest','xgboost') or task not in ('classification','regression') or type(seed) is not int or not 0<=seed<2**32 or type(n_estimators) is not int or not 1<=n_estimators<=200 or type(max_depth) is not int or not 1<=max_depth<=20 or not math.isfinite(minimum_separation_m) or minimum_separation_m<=0 or not isinstance(feature_names,list) or not 1<=len(feature_names)<=50 or any(not isinstance(x,str) or not x for x in feature_names) or len(set(feature_names))!=len(feature_names):raise ValueError('Explicit bounded algorithm, task, seed, hyperparameters, features and separation required')
    def partition(d):
        if not isinstance(d,dict) or set(d)!={'id','xy','block','features','target'}:raise ValueError('Explicit partition schema required')
        xy=coords(d['xy'],10000);n=len(xy);X=np.asarray(d['features'],dtype=float)
        if n<2 or X.shape!=(n,len(feature_names)) or not np.isfinite(X).all() or np.max(np.abs(X))>1e20 or any(not isinstance(d[k],list) or len(d[k])!=n for k in ('id','block','target')):raise ValueError('Aligned bounded sample data required')
        if any(not isinstance(v,str) or not v or len(v)>100 for k in ('id','block') for v in d[k]) or len(set(d['id']))!=n or len(np.unique(xy,axis=0))!=n:raise ValueError('Unique sample IDs and coordinates; explicit spatial blocks required')
        if task=='classification':
            if any(not isinstance(v,str) or not v or len(v)>100 for v in d['target']):raise ValueError('Explicit string class labels required')
            y=np.asarray(d['target'])
        else:
            y=np.asarray(d['target'],dtype=float)
            if y.shape!=(n,) or not np.isfinite(y).all() or np.max(np.abs(y))>1e20:raise ValueError('Finite regression targets required')
        return xy,X,y
    a,X,y=partition(train);b,T,z=partition(test)
    if set(train['id'])&set(test['id']) or set(train['block'])&set(test['block']):raise ValueError('Training and test IDs/blocks overlap')
    separation=float(cKDTree(a).query(b,k=1)[0].min())
    if separation<minimum_separation_m:raise ValueError('Training and test spatial separation too small')
    if task=='classification':
        labels=sorted(set(y.tolist()))
        if not 2<=len(labels)<=50 or not set(z.tolist())<=set(labels):raise ValueError('At least two train classes and no unknown test classes required')
        code={v:i for i,v in enumerate(labels)};Y=np.array([code[v] for v in y]);Z=np.array([code[v] for v in z])
    else:Y,Z=y,z
    if algorithm=='random-forest':
        from sklearn.ensemble import RandomForestClassifier,RandomForestRegressor
        cls=RandomForestClassifier if task=='classification' else RandomForestRegressor
        model=cls(n_estimators=n_estimators,max_depth=max_depth,random_state=seed,n_jobs=1)
        engine_version=version('scikit-learn')
    else:
        import xgboost as xgb
        cls=xgb.XGBClassifier if task=='classification' else xgb.XGBRegressor
        model=cls(n_estimators=n_estimators,max_depth=max_depth,random_state=seed,n_jobs=1,tree_method='hist',device='cpu',verbosity=0)
        engine_version=xgb.__version__
    model.fit(X,Y);pred=model.predict(T)
    if task=='classification':
        majority=int(np.argmax(np.bincount(Y,minlength=len(labels))));baseline=np.full(len(Z),majority)
        metrics={'accuracy':float(accuracy_score(Z,pred)),'baseline_accuracy':float(accuracy_score(Z,baseline)),'labels':labels,'confusion_matrix':confusion_matrix(Z,pred,labels=list(range(len(labels)))).tolist()}
        predictions=[labels[int(v)] for v in pred]
    else:
        baseline=np.full(len(Z),float(Y.mean()));metrics={'mae':float(mean_absolute_error(Z,pred)),'rmse':float(math.sqrt(mean_squared_error(Z,pred))),'baseline_mae':float(mean_absolute_error(Z,baseline)),'baseline_rmse':float(math.sqrt(mean_squared_error(Z,baseline)))};predictions=[float(v) for v in pred]
    return {'status':'PARTIAL','algorithm':algorithm,'task':task,'engine_version':engine_version,'feature_names':feature_names,'parameters':{'seed':seed,'n_estimators':n_estimators,'max_depth':max_depth},'train_count':len(Y),'test_count':len(Z),'minimum_observed_separation_m':separation,'test_predictions':list(zip(test['id'],predictions)),'metrics':metrics,'limitations':'One predeclared disjoint spatial holdout; no hyperparameter optimization, probability calibration, area-adjusted accuracy, regional generalization or final model deployment. Block identity/feature leakage and sampling design still require review.'}

OPS={'spatial-error':spatial_error,'fit-model':fit_model}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('operation',choices=OPS);p.add_argument('input');a=p.parse_args();f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError('JSON input cap exceeded')
    print(json.dumps(OPS[a.operation](**json.loads(f.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2,allow_nan=False))

"""Explicit design-gated tests with effect estimates and selected confidence intervals."""
import argparse,json,math
from inspect import signature
from pathlib import Path

def inference(method,groups=None,table=None,assumptions=None,confidence=.95):
    import numpy as np
    from scipy import stats
    methods={'paired-t':('paired_observations','difference_normality_reviewed'),'anova':('independent_groups','normality_reviewed','equal_variance_reviewed'),'welch-anova':('independent_groups','normality_reviewed'),'mann-whitney':('independent_groups','ordinal_or_continuous_reviewed'),'kruskal':('independent_groups','ordinal_or_continuous_reviewed'),'chi-square':('independent_counts','mutually_exclusive_categories')}
    if method not in methods or not math.isfinite(confidence) or not 0<confidence<1:raise ValueError('Explicit supported test and confidence required')
    required=('sampling_design_reviewed','independent_units','no_unmodeled_spatial_temporal_dependence','missingness_reviewed')+methods[method]
    if not isinstance(assumptions,dict) or any(assumptions.get(k) is not True for k in required):return {'status':'BLOCKED','test_executed':False,'reason':'Review required: '+', '.join(k for k in required if not isinstance(assumptions,dict) or assumptions.get(k) is not True)}
    out={'status':'PARTIAL','test_executed':True,'method':method,'confidence':confidence,'confidence_interval':None,'limitations':'Declared assumptions are not independently verified; inference is not causal. CI omitted for effect measures without implemented interval estimator; post-hoc/multiplicity review required.'}
    if method=='chi-square':
        a=np.asarray(table,dtype=float)
        if a.ndim!=2 or not 2<=min(a.shape) or max(a.shape)>50 or not np.isfinite(a).all() or np.any(a<0) or np.any(a!=np.floor(a)) or a.sum()>1e8 or np.any(a.sum(axis=0)==0) or np.any(a.sum(axis=1)==0):raise ValueError('Nonnegative integer counts and nonempty margins required')
        t,p,df,expected=stats.chi2_contingency(a,correction=False)
        if np.any(expected<5):return {'status':'BLOCKED','test_executed':False,'reason':'Conservative expected-count rule: use an appropriate exact or simulation-based test'}
        out.update(statistic=float(t),p_value=float(p),degrees_of_freedom=int(df),expected_counts=expected.tolist(),effect={'name':'Cramer V','value':float(math.sqrt(t/(a.sum()*min(a.shape[0]-1,a.shape[1]-1))))})
        return out
    if not isinstance(groups,list) or not 2<=len(groups)<=20:raise ValueError('Explicit group arrays required')
    arrays=[np.asarray(g,dtype=float) for g in groups]
    if any(a.ndim!=1 or not 3<=len(a)<=100000 or not np.isfinite(a).all() or np.max(np.abs(a))>1e50 for a in arrays):raise ValueError('Finite bounded samples required')
    if method in ('paired-t','mann-whitney') and len(arrays)!=2:raise ValueError('Exactly two groups required')
    out['n']=[len(a) for a in arrays]
    if method=='paired-t':
        a,b=arrays
        if len(a)!=len(b):raise ValueError('Aligned pairs required')
        d=a-b;se=float(d.std(ddof=1)/math.sqrt(len(d)))
        if se==0:raise ValueError('Zero variance in paired differences')
        diff=float(d.mean());df=len(d)-1;t=diff/se;p=2*stats.t.sf(abs(t),df);c=stats.t.ppf((1+confidence)/2,df)
        out.update(statistic=float(t),p_value=float(p),degrees_of_freedom=df,effect={'name':'mean paired difference','value':diff},confidence_interval=[float(diff-c*se),float(diff+c*se)])
    elif method in ('anova','welch-anova'):
        if any(a.var(ddof=1)==0 for a in arrays):raise ValueError('Constant group')
        if method=='anova':
            t,p=stats.f_oneway(*arrays)
        elif 'equal_var' in signature(stats.f_oneway).parameters:
            t,p=stats.f_oneway(*arrays,equal_var=False)
        else:
            try:
                from statsmodels.stats.oneway import anova_oneway
            except ImportError:
                return {'status':'BLOCKED','test_executed':False,'reason':'Welch ANOVA requires SciPy >= 1.16 or statsmodels'}
            welch=anova_oneway(arrays,use_var='unequal')
            t,p=welch.statistic,welch.pvalue
        out.update(statistic=float(t),p_value=float(p),group_means=[float(a.mean()) for a in arrays])
        if method=='anova':
            allv=np.concatenate(arrays);ss=sum(len(a)*(a.mean()-allv.mean())**2 for a in arrays);total=np.sum((allv-allv.mean())**2)
            out.update(degrees_of_freedom=[len(arrays)-1,len(allv)-len(arrays)],effect={'name':'eta squared','value':float(ss/total)})
        else:out['effect']={'name':'group means in original units','value':out['group_means']}
    elif method=='mann-whitney':
        a,b=arrays;t,p=stats.mannwhitneyu(a,b,alternative='two-sided',method='asymptotic')
        out.update(statistic=float(t),p_value=float(p),effect={'name':'rank biserial (first vs second)','value':float(2*t/(len(a)*len(b))-1)},null='Equal underlying distributions; not automatically equal medians')
    else:
        if len(np.unique(np.concatenate(arrays)))<2:raise ValueError('All observations identical')
        t,p=stats.kruskal(*arrays);n=sum(len(a) for a in arrays);k=len(arrays)
        out.update(statistic=float(t),p_value=float(p),degrees_of_freedom=k-1,effect={'name':'epsilon squared H/(n-1)','value':float(t/(n-1))},null='Equal underlying distributions subject to test assumptions')
    if not math.isfinite(out['statistic']) or not math.isfinite(out['p_value']):raise ValueError('Nonfinite test statistic')
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');a=p.parse_args();f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError('Input limit')
    print(json.dumps(inference(**json.loads(f.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2,allow_nan=False))

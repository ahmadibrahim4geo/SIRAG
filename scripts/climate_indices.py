"""Monthly precipitation SPI with explicit gamma fit and baseline; no invented missing data."""
import argparse,json,math
from pathlib import Path

def spi_monthly(records,scale_months,baseline_start,baseline_end,fit_reviewed,minimum_years=30):
    import numpy as np
    from scipy.stats import gamma,norm
    if type(scale_months) is not int or not 1<=scale_months<=24 or type(baseline_start) is not int or type(baseline_end) is not int or not 1900<=baseline_start<=baseline_end<=2200 or type(minimum_years) is not int or not 30<=minimum_years<=100 or baseline_end-baseline_start+1<minimum_years or fit_reviewed is not True:raise ValueError('Explicit 1–24 month scale and reviewed baseline >=30 years required')
    if not isinstance(records,list) or not 12<=len(records)<=3612:raise ValueError('Bounded monthly series required')
    vals={}
    for r in records:
        y,m=r['year'],r['month'];v=r['precip_mm']
        if type(y) is not int or not 1900<=y<=2200 or type(m) is not int or not 1<=m<=12 or v is not None and (not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) or not 0<=v<=1e6):raise ValueError('Valid Gregorian month and nonnegative mm or null required')
        k=y*12+m-1
        if k in vals:raise ValueError('Duplicate month')
        vals[k]=v
    lo=min(vals);hi=max(vals);totals={}
    for k in range(lo,hi+1):
        window=[vals.get(j) for j in range(k-scale_months+1,k+1)]
        totals[k]=sum(window) if all(v is not None for v in window) else None
    models={};fits=[]
    for m in range(1,13):
        sample=[totals.get(y*12+m-1) for y in range(baseline_start,baseline_end+1)]
        complete=[v for v in sample if v is not None];positive=np.array([v for v in complete if v>0],dtype=float)
        fit={'month':m,'baseline_valid':len(complete),'baseline_missing':len(sample)-len(complete),'positive_count':len(positive),'status':'BLOCKED'}
        fits.append(fit)
        if len(complete)<minimum_years or len(positive)<15 or np.ptp(positive)<=1e-12:fit['reason']='Insufficient complete/variable positive accumulations';continue
        shape,loc,scale=gamma.fit(positive,floc=0)
        if not all(math.isfinite(v) and v>0 for v in (shape,scale)):fit['reason']='Invalid fitted gamma';continue
        zero=(len(complete)-len(positive))/len(complete);models[m]=(shape,scale,zero)
        fit.update(status='FITTED',shape=float(shape),scale_mm=float(scale),zero_probability=zero)
    out=[]
    for k,v in totals.items():
        y,m=divmod(k,12);m+=1;row={'year':y,'month':m,'accumulation_mm':v,'spi':None,'status':'MISSING_ACCUMULATION' if v is None else 'BASELINE_FIT_UNAVAILABLE'}
        if v is not None and m in models:
            shape,scale,zero=models[m]
            # Midpoint probability for exact zeros; positive mixture CDF; no silent clipping.
            p=zero/2 if v==0 else zero+(1-zero)*float(gamma.cdf(v,shape,loc=0,scale=scale))
            if 0<p<1:
                row.update(spi=float(norm.ppf(p)),status='COMPUTED')
            else:row['status']='TAIL_OUTSIDE_NUMERIC_OR_CALIBRATION_SUPPORT'
        out.append(row)
    return {'status':'PARTIAL','index':'SPI gamma MLE; zero midpoint convention','scale_months':scale_months,'baseline':[baseline_start,baseline_end],'fits':fits,'series':out,'limitations':'Meteorological precipitation deficit only; not SPEI, agricultural or hydrological drought. Calendar-month calibration, complete rolling sums, zero midpoint convention explicitly stated. Distribution suitability, stationarity, goodness-of-fit and comparison to regional reference series remain necessary.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');a=p.parse_args();f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError('Input limit')
    print(json.dumps(spi_monthly(**json.loads(f.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2,allow_nan=False))

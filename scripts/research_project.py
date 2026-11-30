"""Build an authorized local descriptive research project; no network or source copying."""
import argparse,csv,hashlib,json,math,platform,statistics,sys,uuid
from datetime import datetime,timezone
from pathlib import Path
from xml.sax.saxutils import escape
FOLDERS=('00_Research_Plan','01_Original_Sources','02_Raw_Data','03_Processed_Data','04_Methodology','05_Analysis','06_Maps','07_Tables','08_Charts','09_Illustrations','10_Manuscript','11_References','12_Appendices','13_Review_Reports','14_Revision_History','15_Reproducibility','16_Final_Delivery')
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def build(config,source,target):
    if config.get('mode')!='full-project' or config.get('authorized') is not True or config.get('network_policy')!='DENY' or config.get('data_policy')!='LOCAL_ONLY' or config.get('contains_personal_data') is not False:raise ValueError('Explicit local full-project authorization and non-personal data confirmation required')
    for k in ('question','source_id','producer','period','geography','units','value_field','source_description'):
        if not isinstance(config.get(k),str) or not config[k].strip() or len(config[k])>1000:raise ValueError('Required bounded metadata: '+k)
    allowed={'mode','authorized','network_policy','data_policy','contains_personal_data','question','source_id','producer','period','geography','units','value_field','source_description'}
    if set(config)-allowed:raise ValueError('Unknown configuration fields; do not include secrets or personal metadata')
    s=Path(source).resolve(strict=True); t=Path(target); parent=t.parent.resolve(strict=True)
    if s.suffix.lower()!='.csv' or not s.is_file() or s.stat().st_size>20*1024*1024:raise ValueError('Local CSV <=20 MiB required')
    if t.exists() or t.is_symlink() or any((p/'.git').exists() for p in (parent,*parent.parents)):raise ValueError('New private research directory outside any Git checkout required')
    before=sha(s); start=now(); field=config['value_field']; values=[]; missing=0
    with s.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames) or field not in reader.fieldnames:raise ValueError('Missing or duplicate CSV columns')
        for i,row in enumerate(reader):
            if i>=100000 or None in row or any(v is None for v in row.values()):raise ValueError('Row cap or malformed CSV')
            raw=row[field].strip()
            if not raw:missing+=1;continue
            v=float(raw)
            if not math.isfinite(v) or abs(v)>1e100:raise ValueError('Nonfinite or excessively large numeric value')
            values.append(v)
    if not values:raise ValueError('No valid numeric observations')
    if sha(s)!=before:raise RuntimeError('Source changed during read')
    stats={'count':len(values),'missing':missing,'min':min(values),'max':max(values),'range':max(values)-min(values),'mean':statistics.mean(values),'median':statistics.median(values),'sample_sd':statistics.stdev(values) if len(values)>1 else None}
    run_id=str(uuid.uuid4()); artifacts=[]; t=parent/t.name;t.mkdir(exist_ok=False)
    def write(relative,text,kind):
        p=t/relative
        with p.open('x',encoding='utf-8',newline='') as f:f.write(text)
        artifacts.append({'artifact_id':f'A-{len(artifacts)+1:02d}','path':relative,'kind':kind,'checksum':sha(p),'run_id':run_id,'status':'PARTIAL','verification':'CREATED_CHECKSUMMED','source_ids':[config['source_id']]})
    def js(relative,value,kind):write(relative,json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',kind)
    try:
        for name in FOLDERS:(t/name).mkdir()
        js('00_Research_Plan/task.json',config,'contract')
        js('01_Original_Sources/source_record.json',{'source_id':config['source_id'],'producer':config['producer'],'description':config['source_description'],'source_sha256':before,'access':'USER_PROVIDED','rights':'not independently verified','raw_copied':False},'source_record')
        write('04_Methodology/method.md','# Method\n\nUnweighted descriptive statistics of the explicitly selected numeric CSV field. Empty values are excluded and counted; no imputation. Sample standard deviation uses n−1. No spatial, temporal or causal inference.\n','method')
        js('05_Analysis/results.json',stats,'computed_results')
        # Only numeric derived values and controlled statistic names in CSV; no user strings as spreadsheet formulas.
        write('07_Tables/summary.csv','statistic,value\n'+''.join(f'{k},{v if v is not None else ""}\n' for k,v in stats.items()),'table')
        low=min(0,stats['min']);high=max(0,stats['max']);span=high-low or 1
        px=lambda v:120+(v-low)/span*500
        bars=[]
        for i,k in enumerate(('min','mean','median','max')):
            v=stats[k];a,b=sorted((px(0),px(v)));y=90+i*56
            bars.append(f'<text x="15" y="{y+18}">{k}</text><rect x="{a:.5f}" y="{y}" width="{max(b-a,.5):.5f}" height="25" fill="#30678d"/><text x="640" y="{y+18}">{v:.6g}</text>')
        svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 380"><rect width="800" height="380" fill="white"/><g font-family="sans-serif" font-size="15" fill="#142434"><text x="15" y="30">Descriptive summary (unweighted)</text><line x1="'+f'{px(0):.5f}'+'" y1="60" x2="'+f'{px(0):.5f}'+'" y2="315" stroke="black"/>'+''.join(bars)+'<text x="15" y="338">Units: '+escape(config['units'])+'</text><text x="15" y="360">Source: '+escape(config['source_id'])+'</text></g></svg>'
        write('08_Charts/descriptive.svg',svg,'chart')
        claims=[{'claim_id':'F-'+str(i+1),'statistic':k,'value':stats[k],'units':config['units'],'source_id':config['source_id'],'source_sha256':before,'method':'descriptive statistics','locator':'05_Analysis/results.json#'+k} for i,k in enumerate(('min','max','range','mean','median'))]
        js('11_References/claim_evidence.json',claims,'claim_ledger')
        write('10_Manuscript/results_draft.md','# Results draft\n\n'+f"Question: {config['question']}\n\nArea: {config['geography']} | Period: {config['period']}\n\n"+f"The supplied field contains {stats['count']} finite observations and {missing} missing values. The range is {stats['range']:.6g} {config['units']}, mean {stats['mean']:.6g} {config['units']}. See claim ledger.\n\nNo external literature, map, representativeness, causal inference or regional conclusion is asserted. Researcher review required.\n",'manuscript_draft')
        write('13_Review_Reports/limitations.md','# Limits\n\nSource metadata provided by user; not independently verified. Unweighted descriptive workflow only; no maps, literature review, ethics approval, statistical inference or full publication-ready manuscript. Raw data remain at the supplied local path and are not copied.\n','limitations')
        js('15_Reproducibility/run.json',{'run_id':run_id,'method_id':'descriptive-csv','input_checksums':{config['source_id']:before},'code_sha256':sha(__file__),'environment_versions':{'python':platform.python_version()},'parameters':{'field':field,'missing':'exclude and count'},'start':start,'end':now(),'random_seed':None,'status':'PARTIAL'},'run_record')
        if sha(s)!=before or any(sha(t/a['path'])!=a['checksum'] for a in artifacts):raise RuntimeError('Source/output hash validation failed')
        write('16_Final_Delivery/FINAL_RESEARCH_REPORT.md','# Research delivery\n\nDescriptive CSV results, table, SVG chart, draft text, source record, claim ledger and run metadata created. Unperformed: external literature, maps, full thesis, inference and independent scientific review.\n','delivery_report')
        manifest={'status':'PARTIAL','run_id':run_id,'source_sha256':before,'artifacts':artifacts,'raw_data_copied':False,'publication_allowed':False,'limitations':'Manifest omits its own hash; all listed artifacts checksummed. Draft, not complete scientific research.'}
        with (t/'16_Final_Delivery/DELIVERY_MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
        return {'status':'PARTIAL','project':str(t),'results':stats,'manifest':manifest}
    except Exception:
        with (t/'FAILED.txt').open('x',encoding='utf-8') as f:f.write('Execution failed; inspect partial outputs locally. Do not publish.\n')
        raise
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('config');p.add_argument('source');p.add_argument('target');a=p.parse_args();print(json.dumps(build(json.loads(Path(a.config).read_text(encoding='utf-8')),a.source,a.target),ensure_ascii=False,indent=2))

"""Optional local Hunspell/AyaSpell dictionary screening, never auto-correct.
Requires an already approved installed executable and dictionary. No network."""
import argparse,json,os,re,shutil,subprocess,tempfile
from pathlib import Path
from arabic_proofread import WORD,protect_ranges
from docx_review import digest
def dictionary_review(text,dictionary,local_execution_approved,protected_terms=None,protected_ranges=None):
    if local_execution_approved is not True or not isinstance(text,str) or len(text)>200000 or not isinstance(dictionary,str) or not re.fullmatch(r'ar(?:_[A-Za-z]{2})?',dictionary):raise ValueError('Approved local Arabic dictionary and bounded text required')
    exe=shutil.which('hunspell')
    if not exe:return {'status':'BLOCKED','reason':'Approved local Hunspell unavailable','issues':[]}
    ranges=protect_ranges_fn(text,protected_ranges or [],protected_terms or [])
    words=[m for m in WORD.finditer(text) if 2<=len(m.group())<=60 and not any(m.start()<b and m.end()>a for a,b in ranges)]
    unique=sorted({m.group() for m in words})
    if len(unique)>5000:raise ValueError('Dictionary batch limit')
    # Pass words only, one per line: no control commands, file paths, or raw
    # document structures. Isolate HOME and personal dictionary.
    with tempfile.TemporaryDirectory() as d:
        personal=Path(d)/'personal.dic';personal.write_text('',encoding='utf-8')
        env={**os.environ,'HOME':d,'USERPROFILE':d}
        run=subprocess.run([exe,'-d',dictionary,'-i','UTF-8','-p',str(personal),'-l'],input='\n'.join(unique)+'\n',encoding='utf-8',capture_output=True,timeout=60,env=env,cwd=d)
        if run.returncode!=0 or run.stderr.strip():return {'status':'BLOCKED','reason':'Dictionary unavailable or engine reported an error','issues':[]}
        unknown=set(run.stdout.splitlines())
        if not unknown<=set(unique):return {'status':'UNVERIFIED','reason':'Engine tokenization differs from supplied words','issues':[]}
        version=subprocess.run([exe,'--version'],encoding='utf-8',capture_output=True,timeout=10,env=env,cwd=d).stdout.splitlines()
    issues=[{'start':m.start(),'end':m.end(),'original':m.group(),'category':'spelling','confidence':'DICTIONARY_UNKNOWN_REVIEW','suggestion':None,'explanation':'الكلمة غير معروفة للقاموس؛ قد تكون مصطلحًا أو اسمًا صحيحًا. راجع السياق.'} for m in words if m.group() in unknown]
    return {'status':'PARTIAL','engine_version':version[0] if version else None,'dictionary':dictionary,'checked_tokens':len(words),'issues':issues,'auto_apply':False,'limitations':'Dictionary out-of-vocabulary screening only, not grammar or confirmed spelling errors. No dictionary files distributed.'}
protect_ranges_fn=protect_ranges
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');a=p.parse_args();f=Path(a.input).resolve(strict=True)
    if f.stat().st_size>2*1024*1024:raise ValueError('Input limit')
    print(json.dumps(dictionary_review(**json.loads(f.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2))

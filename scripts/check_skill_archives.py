"""Verify generated framework and standalone in isolated directories (not host install)."""
import argparse,json,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
def verify(directory):
    root=Path(directory).resolve(strict=True);result=[]
    for name in ('sirag-standalone-dev.zip','sirag-framework-dev.zip'):
        with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(root/name) as z:
            names=z.namelist()
            if len(names)!=len(set(names)) or z.testzip() is not None or any(PurePosixPath(n).is_absolute() or '..' in PurePosixPath(n).parts or '\\' in n for n in names):raise ValueError('Unsafe archive')
            z.extractall(d);p=Path(d)/'sirag';skill=(p/'SKILL.md').read_text(encoding='utf-8')
            if 'Scientific Intelligence for Research and Analysis in Geography' not in skill:raise ValueError('Identity missing')
            if name=='sirag-standalone-dev.zip':
                if set(names)!={'sirag/SKILL.md','sirag/NOTICE.md'}:raise ValueError('Unexpected standalone contents')
            else:
                manifest=json.loads((p/'plugins/full-bundle-files.json').read_text(encoding='utf-8'))
                if set(names)!={'sirag/'+x for x in manifest}:raise ValueError('Manifest mismatch')
                subprocess.run(['node','--test','tests/core.test.mjs'],cwd=p,check=True,capture_output=True,text=True)
                subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_build_skill_bundle.py'],cwd=p,check=True,capture_output=True,text=True)
            result.append({'archive':name,'entries':len(names),'status':'PASS_ISOLATED_STRUCTURE_AND_CORE_FIXTURE','host_install':'NOT_RUN'})
    print(json.dumps(result,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory');a=p.parse_args();verify(a.directory)

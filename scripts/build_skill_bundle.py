"""Build development archives from an explicit repository manifest; never publish."""
import argparse, hashlib, json, os, re, tempfile, zipfile
from pathlib import Path, PurePosixPath
if __package__:
    from .native_plugin_profiles import PROFILES, bundled_reference_paths, native_files, skill_sources
else:
    from native_plugin_profiles import PROFILES, bundled_reference_paths, native_files, skill_sources
ROOT=Path(__file__).resolve().parents[1]
EXT={'.md','.json','.jsonl','.csv','.mjs','.py','.pyt','.geojson','.svg','.html'}
TEXT_EXT=EXT | {'.yaml'}
BINARY_EXT={'.webp','.ico','.png'}
SPECIAL_TEXT_FILES={'LICENSE','requirements-ci.txt','requirements-core-ci.txt','requirements-optional-research-geo.txt','.gitattributes','.gitignore','.nojekyll'}
SECRET=re.compile(rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)')
MAX_FILE=20*1024*1024
MAX_TOTAL=150*1024*1024
ZIP_TIMESTAMP=(1980, 1, 1, 0, 0, 0)

def canonical_bytes(path,n):
    data=path.read_bytes()
    if Path(n).suffix.lower() in TEXT_EXT or n in SPECIAL_TEXT_FILES:
        return data.replace(b'\r\n',b'\n')
    return data

def path_parts(rel):
    if not isinstance(rel,str) or not rel or '\\' in rel or ':' in rel or '\x00' in rel or any(x in ('','.','..') for x in rel.split('/')):
        raise ValueError('Unsafe relative path')
    return PurePosixPath(rel).parts

def reject_dependency_payload(rel):
    parts = path_parts(rel)
    blocked = {'site-packages', 'dist-packages', 'node_modules', '.venv', 'venv',
               '__pypackages__', 'vendor', 'vendored', 'wheels'}
    for part in parts:
        normalized = part.casefold()
        if (normalized in blocked or normalized.endswith(('.dist-info', '.egg-info', '.data'))):
            raise ValueError('Dependency payload excluded: '+rel)

def safe(root,rel):
    parts=path_parts(rel); root=Path(root).resolve(strict=True); p=root
    for part in parts:
        p=p/part
        if p.is_symlink():raise ValueError('Symlink excluded: '+rel)
    if not p.is_file() or not p.resolve().is_relative_to(root) or p.stat().st_size>MAX_FILE:raise ValueError('Unsafe, missing or oversized file: '+rel)
    return p

def root_skill(source):
    return source.replace('## Capability limits','## Framework resources\nRead only the relevant `skills/<mode>/SKILL.md`; detailed source specification is `docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md`. Optional executable validators: `scripts/core.mjs`; run `node --test tests/core.test.mjs`. Platform-specific runtime support remains unverified.\n\n## Capability limits').replace('This standalone skill supplies','The portable rules supply')

def build(out,root=ROOT,*,native=False):
    root=Path(root).resolve(strict=True); out=Path(out)
    if out.is_symlink() or out.exists() and not out.is_dir():raise ValueError('Invalid output directory')
    source=safe(root,'standalone/SKILL.md').read_text(encoding='utf-8')
    if safe(root,'SKILL.md').read_text(encoding='utf-8')!=root_skill(source):raise ValueError('Root/standalone divergence')
    modes=re.findall(r'^- \*\*([a-z0-9-]+)\*\* —',source,re.M)
    if len(modes)!=61 or len(set(modes))!=61:raise ValueError('Invalid mode registry')
    explicit=json.loads(safe(root,'plugins/full-bundle-files.json').read_text(encoding='utf-8'))
    if not isinstance(explicit,list) or any(not isinstance(n,str) for n in explicit) or len(explicit)!=len(set(explicit)):raise ValueError('Invalid explicit package manifest')
    mandatory={'SKILL.md','standalone/SKILL.md','NOTICE.md','plugins/full-bundle-files.json','plugins/platforms.json'}
    if not mandatory<=set(explicit):raise ValueError('Missing mandatory manifest entry')
    if not all('skills/'+n+'/SKILL.md' in explicit for n in modes):raise ValueError('Missing specialist in manifest')
    for n in explicit:
        reject_dependency_payload(n)
        parts=path_parts(n)
        suffix=Path(n).suffix.lower()
        allowed_asset=suffix in BINARY_EXT and parts[0]=='SIRAG_Brand_Kit'
        allowed_agent_metadata = n == 'integrations/literature-review-assistant/agents/openai.yaml'
        if (suffix not in EXT and not allowed_asset and not allowed_agent_metadata and n not in SPECIAL_TEXT_FILES) or any(x.lower() in {'.git','.env','__pycache__','research-private','participants','secrets','credentials'} for x in parts):raise ValueError('Excluded manifest entry: '+n)
    # Read and inspect every allowed file before creating any archive.
    cache={};total=0
    for n in explicit:
        data=canonical_bytes(safe(root,n),n);total+=len(data)
        if total>MAX_TOTAL:raise ValueError('Package size limit exceeded')
        if SECRET.search(data):raise ValueError('Potential secret in '+n)
        cache[n]=data
    portable=[('standalone/SKILL.md','SKILL.md'),('NOTICE.md','NOTICE.md'),*((r,r) for r in bundled_reference_paths(cache))]
    full=[(n,n) for n in explicit]
    targets=[('sirag-standalone-dev.zip','sirag',portable),('sirag-framework-dev.zip','sirag',full)]
    profiles=json.loads(cache['plugins/platforms.json'])
    ids=set()
    for profile in profiles:
        name=profile['id'];prefix=profile['staging_path'];path_parts(prefix)
        if not isinstance(name,str) or not re.fullmatch(r'[a-z0-9-]+',name) or name in ids or name in ('standalone','framework'):raise ValueError('Invalid platform id')
        ids.add(name)
        skill_entries=[(src,dest) for dest,src in skill_sources(name,cache).items()]
        targets.append(('sirag-'+name+'-dev.zip',prefix,skill_entries))
    if native:
        framework_cache=cache.copy()
        for host in PROFILES:
            entries=native_files(host,framework_cache)
            prefix=f'sirag-{host}-plugin'
            relative_entries=[]
            for dest,data in entries.items():
                path_parts(dest)
                key=f'{prefix}/{dest}'
                if key in cache:raise ValueError('Native package entry collision: '+key)
                cache[key]=data
                relative_entries.append((key,dest))
            targets.append((prefix+'-dev.zip',prefix,relative_entries))
    out.mkdir(parents=True,exist_ok=True)
    if any((out/name).exists() or (out/name).is_symlink() for name,_,_ in targets):raise FileExistsError('Existing archive; use a new output directory')
    results=[];published=[]
    with tempfile.TemporaryDirectory(prefix='.sirag-build-',dir=out) as tmp:
        temp=Path(tmp)
        try:
            for name,prefix,entries in targets:
                path=temp/name; expected={prefix+'/'+dest:hashlib.sha256(cache[src]).hexdigest() for src,dest in entries}
                with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
                    for src,dest in entries:
                        entry=zipfile.ZipInfo(prefix+'/'+dest,ZIP_TIMESTAMP)
                        entry.create_system=3
                        entry.external_attr=(0o100644 << 16)
                        z.writestr(entry,cache[src],compress_type=zipfile.ZIP_DEFLATED)
                with zipfile.ZipFile(path) as z:
                    if z.testzip() is not None or set(z.namelist())!=set(expected) or len(z.namelist())!=len(expected):raise ValueError('ZIP structure failure')
                    for entry,digest in expected.items():
                        if hashlib.sha256(z.read(entry)).hexdigest()!=digest:raise ValueError('ZIP content hash mismatch')
                results.append({'path':str(out/name),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'entries':len(entries),'status':'BUILT_NOT_HOST_TESTED'})
            for name,_,_ in targets:
                dest=out/name
                staged=temp/name
                identity=staged.stat()
                # Windows rename refuses an existing destination and needs no hard link.
                if os.name=='nt':os.rename(staged,dest)
                else:os.link(staged,dest)
                published.append((dest,identity))
        except Exception:
            for p,identity in published:
                try:
                    if os.path.samestat(p.lstat(),identity):p.unlink()
                except FileNotFoundError:
                    pass
            raise
    return results
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',default=str(ROOT/'dist'));p.add_argument('--native',action='store_true');a=p.parse_args();print(json.dumps(build(a.out,native=a.native),indent=2))

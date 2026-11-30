"""Build allowlisted development archives, no network/install/publish."""
import argparse, hashlib, json, re, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def safe(rel):
    p=ROOT/rel
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(ROOT.resolve()): raise ValueError("Unsafe or missing: "+rel)
    return p
def build(out):
    out=Path(out)
    if out.exists() and (out.is_symlink() or not out.is_dir()): raise ValueError("Invalid output directory")
    out.mkdir(parents=True,exist_ok=True)
    source=safe("standalone/SKILL.md").read_text(encoding="utf-8")
    expected=source.replace("## Capability limits","## Framework resources\nRead only the relevant `skills/<mode>/SKILL.md`; detailed source specification is `docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md`. Optional executable validators: `scripts/core.mjs`; run `node --test tests/core.test.mjs`. Platform-specific runtime support remains unverified.\n\n## Capability limits").replace("This standalone skill supplies","The portable rules supply")
    if safe("SKILL.md").read_text(encoding="utf-8")!=expected: raise ValueError("Root/standalone divergence")
    modes=re.findall(r"^- \*\*([a-z0-9-]+)\*\* —",source,re.M)
    if len(modes)!=54 or len(set(modes))!=54: raise ValueError("Invalid mode registry")
    dirs=("skills","docs","core","knowledge","libraries","templates","integrations","scripts","tests","examples","workflows","plugins","assets")
    allow_ext={".md",".json",".csv",".mjs",".py",".geojson",".svg"}
    explicit=["SKILL.md","AGENTS.md","README.md","README.ar.md","NOTICE.md","SECURITY.md","CHANGELOG.md","standalone/SKILL.md"]
    for d in dirs:
        for p in (ROOT/d).rglob("*"):
            if p.is_file() and p.suffix.lower() in allow_ext and not any(x.startswith(".") or x=="__pycache__" for x in p.relative_to(ROOT).parts):
                explicit.append(p.relative_to(ROOT).as_posix())
    explicit=sorted(set(explicit))
    portable=[("standalone/SKILL.md","SKILL.md"),("NOTICE.md","NOTICE.md")]
    full=[(n,n) for n in explicit]
    targets=[("sirag-standalone-dev.zip","sirag",portable),("sirag-framework-dev.zip","sirag",full)]
    for profile in json.loads(safe("plugins/platforms.json").read_text(encoding="utf-8")):
        targets.append(("sirag-"+profile["id"]+"-dev.zip",profile["staging_path"],portable))
    if any((out/name).exists() for name,_,_ in targets): raise FileExistsError("Existing archive; use a new output directory")
    results=[]
    # Conservative secret heuristic. This is not a full security audit.
    secret=re.compile(rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
    for name,prefix,entries in targets:
        path=out/name
        with zipfile.ZipFile(path,"x",zipfile.ZIP_DEFLATED) as z:
            for src,dest in entries:
                data=safe(src).read_bytes()
                if secret.search(data): raise ValueError("Potential secret in "+src)
                z.writestr(prefix+"/"+dest,data)
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None: raise ValueError("ZIP integrity failure")
        results.append({"path":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"entries":len(entries),"status":"BUILT_NOT_HOST_TESTED"})
    print(json.dumps(results,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--out",default=str(ROOT/"dist")); build(p.parse_args().out)

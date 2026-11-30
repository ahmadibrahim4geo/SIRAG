"""Build portable and full development archives from an explicit file allowlist."""
from pathlib import Path
import hashlib, re, zipfile, argparse
ROOT=Path(__file__).resolve().parents[1]
def expected_root(text):
    return text.replace("## Capability limits","## Framework resources\nRead only the relevant `skills/<mode>/SKILL.md`; detailed source specification is `docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md`. Optional executable validators: `scripts/core.mjs`; run `node --test tests/core.test.mjs`. Platform-specific runtime support remains unverified.\n\n## Capability limits").replace("This standalone skill supplies","The portable rules supply")
def safe_file(rel):
    path=ROOT/rel
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("Unsafe or missing source: "+rel)
    return path
def write_archive(name, entries):
    out=ROOT/"dist"
    out.mkdir(exist_ok=True)
    target=out/name
    if target.exists():
        raise FileExistsError("Refusing to overwrite "+str(target))
    with zipfile.ZipFile(target,"x",zipfile.ZIP_DEFLATED) as z:
        for source,destination in entries:
            z.write(safe_file(source),"sirag/"+destination)
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None:
            raise ValueError("Archive integrity failure")
    print(target,hashlib.sha256(target.read_bytes()).hexdigest())
def build(sync=False):
    source=safe_file("standalone/SKILL.md").read_text(encoding="utf-8")
    if not source.startswith("---\nname: sirag\n") or "\ndescription:" not in source:
        raise ValueError("Invalid skill metadata")
    root=safe_file("SKILL.md")
    expected=expected_root(source)
    if sync:
        root.write_text(expected,encoding="utf-8")
    elif root.read_text(encoding="utf-8")!=expected:
        raise ValueError("Root and portable guidance differ; review --sync-root")
    skills=re.findall(r"^- \*\*([a-z0-9]+(?:-[a-z0-9]+)*)\*\* —",source,re.M)
    if len(skills)!=len(set(skills)) or not skills:
        raise ValueError("Invalid mode list")
    portable=[("standalone/SKILL.md","SKILL.md"),("NOTICE.md","NOTICE.md")]
    full_names=["standalone/SKILL.md","docs/IMPLEMENTATION_TRACKER.md","docs/REQUIREMENTS_TRACEABILITY.md","scripts/build_skill_bundle.py","SKILL.md","AGENTS.md","README.md","README.ar.md","NOTICE.md","SECURITY.md","docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md","docs/HOW_TO_USE.md","docs/HOW_TO_USE.ar.md","docs/PLATFORM_COMPATIBILITY.md","docs/SKILL_DISTRIBUTION.md","integrations/registry.json","integrations/gis-development-skills/README.md","integrations/gis-data-repositories/README.md","integrations/gis-style-collection/README.md","scripts/core.mjs","scripts/catalog.mjs","scripts/query_catalog.mjs","tests/core.test.mjs","tests/catalog.test.mjs","core/scope-contracts/task-contract.schema.json","core/evidence-contracts/claim-evidence.schema.json","examples/task-contract.local-only.json"]
    full_names += ["skills/"+s+"/SKILL.md" for s in skills]
    full=[(x,x) for x in full_names]
    for path,_ in portable+full: safe_file(path)
    write_archive("sirag-standalone-dev.zip",portable)
    write_archive("sirag-framework-dev.zip",full)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--sync-root",action="store_true")
    build(p.parse_args().sync_root)

"""Build an offline, allowlisted development ZIP; no external downloads."""
from pathlib import Path
import zipfile, hashlib
ROOT=Path(__file__).resolve().parents[1]
def build():
    source=ROOT/"standalone"/"SKILL.md"
    text=source.read_text(encoding="utf-8")
    if not text.startswith("---\nname: sirag\n") or "\ndescription:" not in text:
        raise ValueError("Invalid portable skill metadata")
    out=ROOT/"dist"
    out.mkdir(exist_ok=True)
    path=out/"sirag-standalone-dev.zip"
    with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as archive:
        archive.write(source,"sirag/SKILL.md")
        archive.write(ROOT/"NOTICE.md","sirag/NOTICE.md")
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Invalid archive")
    print(path,hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=="__main__":
    build()

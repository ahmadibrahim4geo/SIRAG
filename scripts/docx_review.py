"""Scoped DOCX run edits. Requires optional lxml. No macros, no source overwrite.
Supports document.xml single-run clean/red/red-underline and report-only.
No claims of native Word Track Changes, comments or visual fidelity."""
import argparse, hashlib, json, zipfile
from pathlib import Path
from lxml import etree
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS={"w":W}
XML_SPACE="{http://www.w3.org/XML/1998/namespace}space"
def tag(name): return "{"+W+"}"+name
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def safe_members(z):
    seen=set(); total=0
    for item in z.infolist():
        name=item.filename
        if not name or name in seen or name.startswith("/") or "\\" in name or ".." in name.split("/") or ":" in name or "\x00" in name: raise ValueError("Unsafe ZIP entry")
        seen.add(name); total+=item.file_size
        if item.file_size>64*1024*1024 or total>256*1024*1024: raise ValueError("Document exceeds inspection limits")
        if item.flag_bits & 1: raise ValueError("Encrypted document")
        if "vbaproject" in name.lower() or name.lower().startswith("_xmlsignatures/"): raise ValueError("Macros/signed packages unsupported")
    if "word/document.xml" not in seen or "[Content_Types].xml" not in seen: raise ValueError("Not a supported DOCX package")
def parser(): return etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,remove_blank_text=False)
def load_main(z):
    data=z.read("word/document.xml")
    if b"<!DOCTYPE" in data.upper(): raise ValueError("DTD not allowed")
    return etree.fromstring(data,parser())
def editable_runs(root):
    # Refuse fields, tracked revisions, deleted text and content controls.
    return [t for t in root.xpath(".//w:p/w:r/w:t",namespaces=NS)
        if len(t.getparent().xpath("./w:t",namespaces=NS))==1
        and not t.getparent().xpath("./w:fldChar|./w:instrText|./w:tab|./w:br|./w:drawing",namespaces=NS)
        and not t.xpath("ancestor::w:ins|ancestor::w:del|ancestor::w:sdt|ancestor::w:fldSimple",namespaces=NS)
        and not t.getparent().getparent().xpath(".//w:fldChar|.//w:instrText",namespaces=NS)]
def report(source):
    with zipfile.ZipFile(source) as z:
        safe_members(z); root=load_main(z)
        return {"sha256":digest(source),"coverage":"eligible text runs in word/document.xml only","runs":[{"index":i,"text":t.text or ""} for i,t in enumerate(editable_runs(root))],"limitations":"Headers, footnotes, embedded objects, fields, mixed runs and native rendering not reviewed"}
def edit(source,target,edits,category,mode="clean-copy"):
    source=Path(source).resolve(strict=True); target=Path(target)
    if source.suffix.lower()!=".docx" or target.suffix.lower()!=".docx": raise ValueError("DOCX only")
    if target.resolve()==source or target.exists() or target.is_symlink(): raise ValueError("New output path required")
    if mode not in {"clean-copy","red-replacement","red-underline"}: raise ValueError("Requested mode unsupported; do not simulate native features")
    if category not in {"spelling","grammar","punctuation","style"} or not edits: raise ValueError("Explicit edit scope required")
    before=digest(source)
    import re
    tokens=lambda text:re.findall(r"(?:https?://\S+|10\.\d{4,9}/\S+|\d+(?:[.,٫٬]\d+)*(?:%|٪)?)",text)
    with zipfile.ZipFile(source) as src:
        safe_members(src); root=load_main(src); runs=editable_runs(root); used=set()
        for e in edits:
            i=e["index"]
            if type(i) is not int or i<0 or i>=len(runs) or i in used or e.get("category")!=category: raise ValueError("Invalid scope or run locator")
            used.add(i); t=runs[i]; old=t.text or ""; new=e["replacement"]
            if not isinstance(new,str) or e.get("original")!=old or tokens(old)!=tokens(new): raise ValueError("Stale locator or numeric/URL change")
            t.text=new
            if new!=new.strip(): t.set(XML_SPACE,"preserve")
            if mode!="clean-copy":
                run=t.getparent(); props=run.find(tag("rPr"))
                if props is None: props=etree.Element(tag("rPr")); run.insert(0,props)
                color=props.find(tag("color"))
                if color is None: color=etree.SubElement(props,tag("color"))
                for k in list(color.attrib):
                    if k!=tag("val"): del color.attrib[k]
                color.set(tag("val"),"C00000")
                if mode=="red-underline":
                    u=props.find(tag("u"))
                    if u is None: u=etree.SubElement(props,tag("u"))
                    u.set(tag("val"),"single")
        main=etree.tostring(root,encoding="UTF-8",xml_declaration=True,standalone=True)
        with zipfile.ZipFile(target,"x",compression=zipfile.ZIP_DEFLATED) as out:
            for item in src.infolist():
                out.writestr(item,main if item.filename=="word/document.xml" else src.read(item.filename))
    if digest(source)!=before: raise RuntimeError("Source changed externally during operation")
    with zipfile.ZipFile(source) as a,zipfile.ZipFile(target) as c:
        if c.testzip() is not None or a.namelist()!=c.namelist(): raise RuntimeError("Output ZIP invalid")
        for n in a.namelist():
            if n!="word/document.xml" and a.read(n)!=c.read(n): raise RuntimeError("Unexpected package part change")
    return {"status":"PARTIAL","source_sha256":before,"output_sha256":digest(target),"edited_runs":len(used),"mode":mode,"limitations":"Full run replacements only; whole run colored. OOXML structural checks only; native Word rendering and acceptance NOT_RUN."}
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("source"); p.add_argument("--target"); p.add_argument("--edits"); p.add_argument("--category"); p.add_argument("--mode",default="report-only"); a=p.parse_args()
    if a.mode=="report-only": result=report(a.source)
    else:
        if not a.target or not a.edits: p.error("New target and JSON edit list required")
        result=edit(a.source,a.target,json.loads(Path(a.edits).read_text(encoding="utf-8")),a.category,a.mode)
    print(json.dumps(result,ensure_ascii=False,indent=2))

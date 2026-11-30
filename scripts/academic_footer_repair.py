"""Add a missing live page footer to an explicitly approved single-section DOCX.
Existing header/footer, sections, scientific content and citation fields are not replaced."""
import argparse,json,re,zipfile
from pathlib import Path
from lxml import etree
from docx_review import NS,tag,safe_members,load_main,parser,digest
from academic_docx import SECT_ORDER,setprop
from academic_document_repair import PAGE_FORMATS,section_state,xml
REL="http://schemas.openxmlformats.org/package/2006/relationships"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CT="http://schemas.openxmlformats.org/package/2006/content-types"
def q(ns,name):return "{"+ns+"}"+name
def repair_footer(source,target,plan):
    s=Path(source).resolve(strict=True);t=Path(target)
    if s.suffix.lower()!=".docx" or t.suffix.lower()!=".docx" or t.exists() or t.is_symlink() or t.resolve()==s:raise ValueError("New DOCX copy required")
    if not isinstance(plan,dict) or plan.get("approved") is not True or plan.get("scope")!="missing-page-footer" or plan.get("source_sha256")!=digest(s) or plan.get("position") not in ("left","center","right") or plan.get("format") not in PAGE_FORMATS or type(plan.get("start")) is not int or not (0 if plan["format"]=="decimal" else 1)<=plan["start"]<=9999:raise ValueError("Explicit approved page-footer plan and exact source required")
    before=digest(s);parts={}
    with zipfile.ZipFile(s) as z:
        safe_members(z);root=load_main(z);sections=root.xpath(".//w:sectPr",namespaces=NS)
        if len(sections)!=1 or sections[0].find(tag("sectPrChange")) is not None:raise ValueError("Only untracked single-section documents supported")
        sec=sections[0]
        if sec.xpath("./w:footerReference|./w:titlePg",namespaces=NS):raise ValueError("Existing footer or first-page policy requires native review")
        if section_state(sec)!=plan.get("original_state"):raise ValueError("Stale section state")
        if "word/settings.xml" in z.namelist():
            settings=xml(z,"word/settings.xml")
            if settings.xpath(".//w:evenAndOddHeaders|.//w:documentProtection",namespaces=NS):raise ValueError("Protected or odd/even layout needs native review")
        rels=xml(z,"word/_rels/document.xml.rels");types=xml(z,"[Content_Types].xml")
        names=set(z.namelist());i=1
        while "word/footer%d.xml"%i in names:i+=1
        name="word/footer%d.xml"%i;rid=1;existing={e.get("Id") for e in rels}
        while "rId%d"%rid in existing:rid+=1
        rid="rId%d"%rid
        rel=etree.SubElement(rels,q(REL,"Relationship"));rel.set("Id",rid);rel.set("Type",R+"/footer");rel.set("Target",name.split("/")[-1])
        ov=etree.SubElement(types,q(CT,"Override"));ov.set("PartName","/"+name);ov.set("ContentType","application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml")
        ref=etree.Element(tag("footerReference"));ref.set(tag("type"),"default");ref.set(q(R,"id"),rid)
        idx=0
        while idx<len(sec) and sec[idx].tag==tag("headerReference"):idx+=1
        sec.insert(idx,ref);setprop(sec,"pgNumType",{"fmt":plan["format"],"start":plan["start"]},SECT_ORDER)
        footer=etree.Element(tag("ftr"),nsmap={"w":NS["w"]});p=etree.SubElement(footer,tag("p"));pp=etree.SubElement(p,tag("pPr"));jc=etree.SubElement(pp,tag("jc"));jc.set(tag("val"),plan["position"])
        field=etree.SubElement(p,tag("fldSimple"));field.set(tag("instr"),"PAGE");field.set(tag("dirty"),"true")
        parts={"word/document.xml":root,"word/_rels/document.xml.rels":rels,"[Content_Types].xml":types,name:footer}
        # Check only explicitly authorized section changes.
        old=load_main(z);newsec=root.xpath(".//w:sectPr",namespaces=NS)[0];oldsec=old.xpath(".//w:sectPr",namespaces=NS)[0]
        parent=newsec.getparent();at=parent.index(newsec);parent.remove(newsec)
        import copy
        parent.insert(at,copy.deepcopy(oldsec))
        if etree.tostring(old,method="c14n")!=etree.tostring(root,method="c14n"):raise RuntimeError("Unexpected non-section modification")
        parent.remove(parent[at]);parent.insert(at,newsec)
        with zipfile.ZipFile(t,"x",compression=zipfile.ZIP_DEFLATED) as out:
            for item in z.infolist():
                out.writestr(item,etree.tostring(parts[item.filename],encoding="UTF-8",xml_declaration=True,standalone=True) if item.filename in parts else z.read(item.filename))
            out.writestr(name,etree.tostring(footer,encoding="UTF-8",xml_declaration=True,standalone=True))
    with zipfile.ZipFile(s) as a,zipfile.ZipFile(t) as b:
        if b.testzip() is not None or set(b.namelist())!=set(a.namelist())|{name} or any(a.read(n)!=b.read(n) for n in a.namelist() if n not in parts):raise RuntimeError("Package integrity failure")
    if digest(s)!=before:raise RuntimeError("Original changed")
    return {"status":"PARTIAL","source_sha256":before,"output_sha256":digest(t),"changed_parts":sorted(parts),"field_refresh":"REQUIRED","native_rendering":"NOT_RUN","limitations":"Single-section default footer only; no existing footer replacement, cover/odd-even or section creation. No cached page number invented."}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source");a.add_argument("target");a.add_argument("plan");x=a.parse_args();print(json.dumps(repair_footer(x.source,x.target,json.loads(Path(x.plan).read_text(encoding="utf-8"))),ensure_ascii=False,indent=2))

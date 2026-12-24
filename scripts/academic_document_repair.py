"""Existing DOCX numbering diagnosis and conservative reviewed repair.

CLI: source.docx (read-only inventory), or source.docx --plan plan.json --target fixed.docx.
Plan: scope=numbering-repair, approved=true, source_sha256; headings [{index,original,prefix,level,id}],
captions [{index,original,prefix,kind,id}], indexes [{kind,rows:[{index,original}]}],
references [{index,original,old,target,mode}], sections [{index,original_format,original_start,format,start}].
All indices zero-based direct-body paragraph or section ordinals. 'prefix' is exact manual
numbering text only; 'old' exact selected reference number. Never guess roles or page labels.
"""
import argparse
import copy
import hashlib
import json
import re
import zipfile
from pathlib import Path
from lxml import etree
from academic_docx import (text, outline_level, heading_levels, plain, props,
                           setprop, P_ORDER, SECT_ORDER)
from docx_review import tag, NS, safe_members, load_main, parser, digest

KINDS = {"table":"Table","figure":"Figure","map":"Map","photo":"Photo",
         "chart":"Chart","plate":"Plate","equation":"Equation","appendix":"Appendix","satellite":"Satellite"}
NUMBER = re.compile(r"^\s*[\d٠-٩۰-۹]+(?:[.\-–][\d٠-٩۰-۹]+)*[.)\-–:]?\s+")
CAPTION = re.compile(r"^\s*(جدول|شكل بياني|شكل|صورة فوتوغرافية|صورة|خريطة|رسم بياني|مرئية فضائية|مرئية|لوحة|معادلة|ملحق|table|figure|map|photo|chart|plate|equation|appendix|satellite(?:\s+image)?)\s*[\s(]*[\d٠-٩۰-۹]", re.I)
INDEX_ROW = re.compile(r"(?:\.{2,}|\t)\s*[\d٠-٩۰-۹ivxlcdmأبجدهوزحطيكلمنسعفصقرشتثخذضظغ]+\s*$",re.I)
INDEX_TITLE = re.compile(r"^\s*(?:فهرس|قائمة)\s+(?:المحتويات|الجداول|الأشكال|الخرائط|الصور|الرسوم البيانية|المرئيات(?:\s+الفضائية)?|اللوحات|المعادلات|الملاحق)|^\s*(?:table of contents|list of (?:tables|figures|maps|photos|charts|plates|equations|appendices|satellite images))\s*$",re.I)
PAGE_FORMATS={"decimal","lowerRoman","upperRoman","lowerLetter","upperLetter","arabicAbjad","arabicAlpha"}

def xml(z,name):
    raw=z.read(name)
    if b"<!DOCTYPE" in raw.upper():raise ValueError("DTD not allowed")
    return etree.fromstring(raw,parser())

def codes(root):
    return root.xpath(".//w:instrText/text()|.//w:fldSimple/@w:instr",namespaces=NS)

def index_kind(code):
    if not re.match(r"^\s*TOC(?:\s|$)",code,re.I):return None
    m=re.search(r'\\c\s+"?(\w+)',code,re.I)
    if not m:return "contents"
    return next((k for k,v in KINDS.items() if v.lower()==m.group(1).lower()),"unknown")

def body_paragraphs(root):return root.find(tag("body")).findall(tag("p"))

def section_state(sec):
    node=sec.find(tag("pgNumType"))
    return {"format":node.get(tag("fmt")) if node is not None else None,
            "start":node.get(tag("start")) if node is not None else None}

def inventory(source):
    s=Path(source);before=digest(s)
    with zipfile.ZipFile(s) as z:
        safe_members(z);root=load_main(z);levels=heading_levels(z)
        rows=[]
        for i,p in enumerate(body_paragraphs(root)):
            value=text(p);level=outline_level(p,levels);fs=codes(p)
            visible="".join(v if isinstance(v,str) else "\t" for v in p.xpath(".//w:t/text()|.//w:tab",namespaces=NS))
            hints=[]
            if NUMBER.match(value):hints.append("manual_number_candidate")
            if CAPTION.match(value):hints.append("manual_caption_candidate")
            if INDEX_ROW.search(visible):hints.append("manual_index_row_candidate")
            if INDEX_TITLE.search(value):hints.append("index_title_candidate")
            if level:hints.append("semantic_heading")
            if fs:hints.append("live_fields")
            if hints:rows.append({"index":i,"text":value,"level":level,"hints":hints,"fields":fs,"protected":not plain(p)})
        findings=[]
        # Repeated caption labels/numbers are candidates, not certain errors:
        # chapter numbering and separate approved sequences may legitimately repeat.
        from collections import defaultdict
        numbered=defaultdict(list)
        for row in rows:
            if "manual_caption_candidate" in row["hints"]:
                m=re.match(r"^\s*(جدول|شكل بياني|شكل|صورة فوتوغرافية|صورة|خريطة|رسم بياني|مرئية فضائية|مرئية|لوحة|معادلة|ملحق|table|figure|map|photo|chart|plate|equation|appendix|satellite(?:\s+image)?)\s*[\s(]*([\d]+(?:[.\-–][\d]+)*)",row["text"],re.I)
                if m:
                    number="".join(str(int(c)) if c.isdecimal() else c for c in m.group(2))
                    numbered[(m.group(1).casefold(),number)].append(row["index"])
        for (label,number),indices in numbered.items():
            if len(indices)>1:findings.append({"code":"POSSIBLE_DUPLICATE_MANUAL_CAPTION","label":label,"number":number,"paragraph_indices":indices})
        previous=0
        for row in rows:
            if row["level"]:
                if row["level"]>previous+1:findings.append({"code":"HEADING_LEVEL_JUMP","paragraph_index":row["index"],"level":row["level"]})
                previous=row["level"]
        native=[k for c in codes(root) if (k:=index_kind(c)) is not None]
        secs=[{"index":i,**section_state(s)} for i,s in enumerate(root.xpath(".//w:sectPr",namespaces=NS))]
        footer_fields={n:codes(xml(z,n)) for n in z.namelist() if re.fullmatch(r"word/(header|footer)\d+\.xml",n)}
        result={"status":"PARTIAL","source_sha256":before,"candidates":rows,"findings":findings,"native_indexes":native,
                "duplicate_native_indexes":sorted({k for k in native if native.count(k)>1}),
                "sections":secs,"header_footer_fields":footer_fields,
                "tables":len(root.xpath(".//w:tbl",namespaces=NS)),"drawings":len(root.xpath(".//w:drawing",namespaces=NS)),
                "native_rendering":"NOT_RUN","limitations":"Candidate hints only; roles, missing elements and actual pages require reviewed evidence."}
    if digest(s)!=before:raise RuntimeError("Source changed")
    return result

def field(p,code,at=None):
    runs=[]
    for kind in ("begin","instruction","separate","end"):
        r=etree.Element(tag("r"))
        if kind=="instruction":
            e=etree.SubElement(r,tag("instrText"));e.set("{http://www.w3.org/XML/1998/namespace}space","preserve");e.text=" "+code+" "
        else:
            e=etree.SubElement(r,tag("fldChar"));e.set(tag("fldCharType"),kind)
            if kind=="begin":e.set(tag("dirty"),"true")
        runs.append(r)
    pos=len(p) if at is None else at
    for r in runs:p.insert(pos,r);pos+=1
    return pos

def strict_plain(p):
    if not plain(p) or p.xpath(".//w:bookmarkStart|.//w:bookmarkEnd|.//w:commentRangeStart|.//w:commentRangeEnd|.//w:commentReference|.//w:footnoteReference|.//w:endnoteReference|.//w:sectPr|.//w:permStart|.//w:permEnd",namespaces=NS):
        raise ValueError("Protected paragraph; native reviewed repair required")
    if any(x.tag not in {tag("pPr"),tag("r")} for x in p):raise ValueError("Complex paragraph")
    for r in p.findall(tag("r")):
        if any(x.tag not in {tag("rPr"),tag("t"),tag("tab")} for x in r):raise ValueError("Complex run")

def trim_prefix(p,prefix):
    if not isinstance(prefix,str) or not text(p).startswith(prefix):raise ValueError("Exact manual prefix required")
    if prefix and not re.fullmatch(r"[\d.()\-–:\s]+",prefix):raise ValueError("Numeric prefix required; review word-number labels manually")
    if prefix and not any(c.isdecimal() for c in prefix):raise ValueError("Numeric prefix required")
    if p.xpath(".//w:tab",namespaces=NS):raise ValueError("Heading tabs require reviewed native repair")
    left=len(prefix)
    for t in p.xpath("./w:r/w:t",namespaces=NS):
        value=t.text or "";n=min(left,len(value));t.text=value[n:];left-=n
        if left==0:break
    if left or not text(p).strip():raise ValueError("Prefix consumes title")

def anchor_name(ident):
    if not isinstance(ident,str) or not ident:raise ValueError("Stable ID required")
    return "SIRAG_"+hashlib.sha256(ident.encode()).hexdigest()[:30]

def bookmark(p,name,bid,start,end=None):
    a=etree.Element(tag("bookmarkStart"));a.set(tag("id"),str(bid));a.set(tag("name"),name)
    b=etree.Element(tag("bookmarkEnd"));b.set(tag("id"),str(bid))
    p.insert(start,a);p.insert(len(p) if end is None else end+1,b)

def new_numbering(root, direction="rtl"):
    aid=max([int(x.get(tag("abstractNumId"))) for x in root.findall(tag("abstractNum"))]+[-1])+1
    nid=max([int(x.get(tag("numId"))) for x in root.findall(tag("num"))]+[0])+1
    a=etree.Element(tag("abstractNum"));a.set(tag("abstractNumId"),str(aid))
    etree.SubElement(a,tag("multiLevelType")).set(tag("val"),"multilevel")
    lvl_jc="start" if direction=="rtl" else "left"
    for i in range(9):
        l=etree.SubElement(a,tag("lvl"));l.set(tag("ilvl"),str(i))
        for k,v in [("start","1"),("numFmt","decimal"),("lvlText",".".join("%"+str(j+1) for j in range(i+1))),("lvlJc",lvl_jc)]:
            etree.SubElement(l,tag(k)).set(tag("val"),v)
    first=root.find(tag("num"))
    root.insert(root.index(first) if first is not None else len(root),a)
    n=etree.SubElement(root,tag("num"));n.set(tag("numId"),str(nid));etree.SubElement(n,tag("abstractNumId")).set(tag("val"),str(aid))
    return nid

def repair(source,target,plan):
    s,t=Path(source),Path(target)
    before=digest(s)
    if s.suffix.lower()!=".docx" or t.suffix.lower()!=".docx" or t.exists() or t.is_symlink() or s.resolve()==t.resolve():raise ValueError("New DOCX copy required")
    if plan.get("scope")!="numbering-repair" or plan.get("approved") is not True or plan.get("source_sha256")!=before:raise ValueError("Reviewed numbering scope and current SHA required")
    allowed={"scope","approved","source_sha256","headings","captions","indexes","references","sections","chapter_captions","direction"}
    if set(plan)-allowed:raise ValueError("Unknown repair operation")
    if plan.get("direction","rtl") not in ("rtl","ltr"):raise ValueError("Invalid direction")
    if type(plan.get("chapter_captions",False)) is not bool:raise ValueError("Explicit chapter caption mode")
    groups=[plan.get(k,[]) for k in ("headings","captions","indexes","references","sections")]
    if not all(isinstance(g,list) for g in groups) or not any(groups):raise ValueError("Nonempty reviewed repair operations required")
    headings,captions,indexes,refs,sections=groups
    with zipfile.ZipFile(s) as z:
        safe_members(z);root=load_main(z);body=root.find(tag("body"));ps=body_paragraphs(root)
        old=copy.deepcopy(root);used=set();changed=[];targets={};parts={}
        bookmarks=root.xpath(".//w:bookmarkStart",namespaces=NS)
        names={b.get(tag("name")) for b in bookmarks}
        bid=max([int(b.get(tag("id"))) for b in bookmarks]+[0])
        def select(row):
            i=row["index"]
            if type(i) is not int or not 0<=i<len(ps) or i in used or row["original"]!=text(ps[i]):raise ValueError("Stale, duplicate or invalid paragraph operation")
            p=ps[i];strict_plain(p);used.add(i);return p
        def new_anchor(ident,kind):
            nonlocal bid
            name=anchor_name(ident)
            if ident in targets or name in names:raise ValueError("Duplicate stable target")
            bid+=1;names.add(name);targets[ident]=(name,kind);return name,bid
        if headings:
            if "word/numbering.xml" not in z.namelist():raise ValueError("Missing numbering infrastructure; native repair required")
            nr=xml(z,"word/numbering.xml");nid=new_numbering(nr,direction=plan.get("direction","rtl"));parts["word/numbering.xml"]=nr
        prior=0;last=-1
        for row in headings:
            p=select(row);level=row["level"]
            if type(level) is not int or not 1<=level<=9 or level>prior+1 or row["index"]<=last:raise ValueError("Ordered valid heading hierarchy required")
            prior=level;last=row["index"]
            trim_prefix(p,row["prefix"]);pp=props(p,"pPr")
            # Direct outline is recognized by TOC \\u; use existing Heading style
            # for STYLEREF chapter resets when that mode is requested.
            if plan.get("chapter_captions"):
                style="Heading"+str(level)
                if heading_levels(z).get(style)!=level-1:raise ValueError("Missing semantic Heading style")
                setprop(pp,"pStyle",{"val":style},P_ORDER)
            setprop(pp,"outlineLvl",{"val":level-1},P_ORDER)
            n=setprop(pp,"numPr",{},P_ORDER)
            for child in list(n):n.remove(child)
            etree.SubElement(n,tag("ilvl")).set(tag("val"),str(level-1))
            etree.SubElement(n,tag("numId")).set(tag("val"),str(nid))
            name,i=new_anchor(row["id"],"heading");bookmark(p,name,i,1);changed.append({"operation":"heading","index":row["index"]})
        for row in captions:
            p=select(row);kind=row["kind"]
            if kind not in KINDS:raise ValueError("Unknown caption category")
            # Preserve caption label separately; only approved numeric substring is replaced.
            prefix=row["prefix"]
            if not isinstance(prefix,str) or not prefix or not re.fullmatch(r"[\d.\-–]+",prefix) or not any(c.isdecimal() for c in prefix):raise ValueError("Exact numeric caption substring required")
            label=row.get("label","")
            if not isinstance(label,str) or not label or not text(p).startswith(label+prefix):raise ValueError("Caption label and number must match")
            runs=p.findall(tag("r"))
            if len(runs)!=1 or len(runs[0].findall(tag("t")))!=1 or runs[0].find(tag("tab")) is not None:raise ValueError("Complex caption runs; native reviewed repair required")
            r=runs[0];tail=text(p)[len(label+prefix):]
            if not tail.strip():raise ValueError("Caption title required")
            def run_with(value):
                q=copy.deepcopy(r);q.find(tag("t")).text=value;q.find(tag("t")).set("{http://www.w3.org/XML/1998/namespace}space","preserve");return q
            at=p.index(r);p.remove(r);p.insert(at,run_with(label));at+=1
            name,i=new_anchor(row["id"],"caption");begin=at
            if plan.get("chapter_captions"):
                sep="\u200f-\u200f" if AR.search(label) else "-"
                at=field(p,"STYLEREF 1 \\s",at);p.insert(at,run_with(sep));at+=1
            at=field(p,"SEQ "+KINDS[kind]+" \\* ARABIC"+(" \\s 1" if plan.get("chapter_captions") else ""),at)
            p.insert(at,run_with(tail));bookmark(p,name,i,begin,at);changed.append({"operation":"caption","index":row["index"]})
        native={index_kind(c) for c in codes(root)}-{None}
        for row in indexes:
            kind=row["kind"]
            if kind!="contents" and kind not in KINDS:raise ValueError("Unknown index category")
            if kind in native:raise ValueError("Existing native index; refresh rather than duplicate")
            entries=row["rows"]
            if not isinstance(entries,list) or not entries:raise ValueError("Reviewed index rows required")
            indices=[a["index"] for a in entries]
            if indices!=list(range(indices[0],indices[0]+len(indices))):raise ValueError("Contiguous index rows required")
            selected=[select(a) for a in entries]
            if any(body.index(b)!=body.index(a)+1 for a,b in zip(selected,selected[1:])):raise ValueError("Index selection crosses nonparagraph content")
            for p in selected:
                v="".join(x if isinstance(x,str) else "\t" for x in p.xpath(".//w:t/text()|.//w:tab",namespaces=NS))
                if not INDEX_ROW.search(v):raise ValueError("Not a reviewed manual index row")
            q=etree.Element(tag("p"));pp=props(q,"pPr")
            setprop(pp,"bidi",{"val":int(row.get("direction","rtl")=="rtl")},P_ORDER)
            field(q,'TOC \\o "1-9" \\h \\z \\u' if kind=="contents" else 'TOC \\c "'+KINDS[kind]+'" \\h \\z')
            body.insert(body.index(selected[0]),q)
            for p in selected:body.remove(p)
            native.add(kind);changed.append({"operation":"index","kind":kind,"rows":indices})
        for row in refs:
            p=select(row);target_id=row["target"];mode=row["mode"];old_value=row["old"]
            if target_id not in targets or mode not in ("number","page") or not isinstance(old_value,str) or not old_value or not re.fullmatch(r"[\d.\-–]+",old_value) or not any(c.isdecimal() for c in old_value):raise ValueError("Unknown target or nonnumeric reviewed reference")
            if text(p).count(old_value)!=1:raise ValueError("Ambiguous reference text")
            runs=p.findall(tag("r"))
            if len(runs)!=1 or len(runs[0].findall(tag("t")))!=1 or runs[0].find(tag("tab")) is not None:raise ValueError("Complex reference run")
            r=runs[0];a,b=text(p).split(old_value);at=p.index(r);p.remove(r)
            def insert_text(value,pos):
                q=copy.deepcopy(r);q.find(tag("t")).text=value;q.find(tag("t")).set("{http://www.w3.org/XML/1998/namespace}space","preserve");p.insert(pos,q)
            insert_text(a,at);name,kind=targets[target_id]
            at=field(p,("PAGEREF " if mode=="page" else "REF ")+name+" \\h"+(" \\n" if mode=="number" and kind=="heading" else ""),at+1)
            insert_text(b,at);changed.append({"operation":"reference","index":row["index"]})
        sec_nodes=root.xpath(".//w:sectPr",namespaces=NS);seen=set()
        for row in sections:
            i=row["index"]
            if type(i) is not int or not 0<=i<len(sec_nodes) or i in seen:raise ValueError("Invalid section index")
            seen.add(i);sec=sec_nodes[i];state=section_state(sec)
            if state!={"format":row["original_format"],"start":row["original_start"]}:raise ValueError("Stale section state")
            fmt,start=row["format"],row["start"]
            if fmt not in PAGE_FORMATS or (start is not None and (type(start) is not int or not (0 if fmt=="decimal" else 1)<=start<=9999)):raise ValueError("Invalid page format/start")
            if sec.find(tag("sectPrChange")) is not None:raise ValueError("Protected section")
            # Require explicit live page field in an existing header/footer part.
            rels=xml(z,"word/_rels/document.xml.rels")
            relmap={r.get("Id"):r.get("Target") for r in rels if r.get("TargetMode")!="External"}
            effective={}
            for earlier in sec_nodes[:i+1]:
                for ref in earlier.xpath("./w:headerReference|./w:footerReference",namespaces=NS):
                    effective[(etree.QName(ref).localname,ref.get(tag("type")))]=ref.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            active=[]
            for (kind,variant),rid in effective.items():
                if variant!="default":continue
                dest=relmap.get(rid,"")
                name=dest.lstrip("/") if dest.startswith("/") else "word/"+dest
                if re.fullmatch(r"word/(header|footer)\d+\.xml",name) and name in z.namelist():active.append(name)
            if not any(any(re.match(r"^\s*PAGE(?:\s|$)",c,re.I) for c in codes(xml(z,n))) for n in active):
                raise ValueError("No linked default live PAGE field; native footer repair required")
            node=setprop(sec,"pgNumType",{"fmt":fmt},SECT_ORDER)
            if start is None:node.attrib.pop(tag("start"),None)
            else:node.set(tag("start"),str(start))
            changed.append({"operation":"section","index":i})
        # No unauthorized paragraph content or scientific object changes.
        original_ps=body_paragraphs(old)
        for i,p in enumerate(ps):
            if i in used:continue
            if etree.tostring(p,method="c14n")!=etree.tostring(original_ps[i],method="c14n"):
                # Section property changes are the only authorized exception.
                a,b=copy.deepcopy(p),copy.deepcopy(original_ps[i])
                for el in (a,b):
                    for n in el.xpath(".//w:sectPr/w:pgNumType",namespaces=NS):n.getparent().remove(n)
                if etree.tostring(a,method="c14n")!=etree.tostring(b,method="c14n"):raise RuntimeError("Unapproved paragraph change")
        parts["word/document.xml"]=root
        with zipfile.ZipFile(t,"x",compression=zipfile.ZIP_DEFLATED) as out:
            for item in z.infolist():
                value=etree.tostring(parts[item.filename],encoding="UTF-8",xml_declaration=True,standalone=True) if item.filename in parts else z.read(item.filename)
                out.writestr(item,value)
    with zipfile.ZipFile(s) as a,zipfile.ZipFile(t) as b:
        if b.testzip() is not None or a.namelist()!=b.namelist() or any(a.read(n)!=b.read(n) for n in a.namelist() if n not in parts):raise RuntimeError("Unexpected package change")
    if digest(s)!=before:raise RuntimeError("Source changed")
    return {"status":"PARTIAL","source_sha256":before,"output_sha256":digest(t),"operations":changed,
            "changed_parts":sorted(parts),"native_rendering":"NOT_RUN","field_refresh":"REQUIRED","index_accuracy":"NOT_VERIFIED",
            "limitations":"Reviewed structural copy only; native rendering and independent final evidence required."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source");p.add_argument("--plan");p.add_argument("--target");p.add_argument("--v10-contract");a=p.parse_args()
    if bool(a.plan)!=bool(a.target):p.error("Provide both plan and target, or neither")
    if a.v10_contract:
        from v10_local_policy import require_v10_cli_contract
        actions=("read","run","write") if a.target else ("read","run")
        require_v10_cli_contract(a.v10_contract,actions=actions,read_paths=(a.source,a.plan) if a.plan else (a.source,),write_paths=(a.target,) if a.target else ())
    result=repair(a.source,a.target,json.loads(Path(a.plan).read_text(encoding="utf-8"))) if a.target else inventory(a.source)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":main()

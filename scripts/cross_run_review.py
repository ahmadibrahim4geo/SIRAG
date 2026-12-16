"""Approved exact-span Word correction across equivalent plain text runs.
No protected fields, incompatible styles, numeric changes or implicit edits."""
import argparse,copy,json,re,zipfile
from pathlib import Path
from lxml import etree
from docx_review import NS,tag,safe_members,load_main,digest
from academic_docx import R_ORDER,setprop,props
from arabic_proofread import scan_docx,protect_ranges,CATS

def signature(run):
    rp=run.find(tag("rPr"))
    return b"" if rp is None or not len(rp) and not rp.attrib else etree.tostring(rp,method="c14n",exclusive=True)

def run_fragment(run,value,mode=None,*,color_hex=None,strike=False):
    r=copy.deepcopy(run);t=r.find(tag("t"));t.text=value
    if value!=value.strip():t.set("{http://www.w3.org/XML/1998/namespace}space","preserve")
    if color_hex and not re.fullmatch(r"[0-9A-Fa-f]{6}",str(color_hex)):raise ValueError(f"Invalid hex color: {color_hex}")
    if (mode and mode!="clean") or color_hex or strike:
        rp=props(r,"rPr")
        if mode=="highlight" and not color_hex:setprop(rp,"highlight",{"val":"yellow"},R_ORDER)
        if color_hex or (mode and mode not in ("clean","highlight")):
            val=(color_hex or "C00000").upper()
            c=setprop(rp,"color",{"val":val},R_ORDER)
            for k in list(c.attrib):
                if k!=tag("val"):del c.attrib[k]
            if mode=="red-underline":setprop(rp,"u",{"val":"single"},R_ORDER)
        if strike:setprop(rp,"strike",{"val":"1"},R_ORDER)
    return r

def apply_spans(source,target,config):
    s=Path(source).resolve(strict=True);t=Path(target)
    if s.suffix.lower()!=".docx" or t.suffix.lower()!=".docx" or t.exists() or t.is_symlink() or t.resolve()==s:raise ValueError("New DOCX copy required")
    if config.get("approved") is not True or config.get("source_sha256")!=digest(s) or config.get("category") not in CATS or config.get("mode") not in ("clean","red","red-underline","highlight"):raise ValueError("Exact source, approved category and mode required")
    edits=config.get("edits")
    if not isinstance(edits,list) or not 1<=len(edits)<=1000:raise ValueError("Bounded reviewed spans required")
    category=config["category"];mode=config["mode"];report=scan_docx(s,[category],config.get("protected_terms"),config.get("skip_paragraph_indices"));before=report["source_sha256"]
    excluded=set(report["paragraphs_excluded"]);groups={};ids=set()
    for e in edits:
        if not isinstance(e,dict) or set(e)!={"id","paragraph_index","start","end","original","replacement","rationale","meaning_reviewed"} or not isinstance(e["id"],str) or not e["id"] or e["id"] in ids or e["meaning_reviewed"] is not True or not isinstance(e["rationale"],str) or not e["rationale"].strip() or not isinstance(e["original"],str) or not isinstance(e["replacement"],str) or len(e["replacement"])>2000 or any(ord(c)<32 for c in e["replacement"]) or mode in ("red","red-underline") and not e["replacement"]:raise ValueError("Explicit reviewed span with rationale required")
        i,a,b=e["paragraph_index"],e["start"],e["end"]
        if type(i) is not int or not 0<=i<report["paragraphs_total"] or i in excluded or type(a) is not int or type(b) is not int or not 0<=a<b:raise ValueError("Protected or invalid paragraph span")
        ids.add(e["id"]);groups.setdefault(i,[]).append(e)
    def tokens(v):return re.findall(r"https?://\S+|10\.\d{4,9}/\S+|[+\-−]?\d+(?:[.,٫٬]\d+)*(?:[%٪])?",v)
    with zipfile.ZipFile(s) as z:
        safe_members(z);root=load_main(z);paragraphs=root.xpath(".//w:body//w:p",namespaces=NS)
        for i,group in groups.items():
            p=paragraphs[i];original="".join(p.xpath("./w:r/w:t/text()",namespaces=NS));expected=original
            # Work right-to-left; earlier approved offsets remain unchanged.
            limit=len(original)
            for e in sorted(group,key=lambda q:q["start"],reverse=True):
                a,b=e["start"],e["end"]
                if b>limit or original[a:b]!=e["original"] or any(a<hi and b>lo for lo,hi in protect_ranges(original,[],config.get("protected_terms",[]))):raise ValueError("Stale, overlapping or protected span")
                limit=a;runs=p.findall(tag("r"));spans=[];pos=0
                for rr in runs:
                    v=rr.find(tag("t")).text or "";end=pos+len(v)
                    if pos<b and end>a:spans.append((rr,v,pos,end))
                    pos=end
                if not spans or len({signature(rr) for rr,_,_,_ in spans})!=1:raise ValueError("Different run formatting; native reviewed editing required")
                first,first_text,lo,_=spans[0];last,last_text,last_lo,_=spans[-1]
                head=first_text[:a-lo];tail=last_text[b-last_lo:]
                insert_at=p.index(first)
                for rr,_,_,_ in spans:p.remove(rr)
                middle=e["original"] if mode=="highlight" else e["replacement"]
                for template,value,mark in [(first,head,None),(first,middle,mode),(last,tail,None)]:
                    if value:p.insert(insert_at,run_fragment(template,value,mark));insert_at+=1
                expected=expected[:a]+middle+expected[b:]
            observed="".join(p.xpath("./w:r/w:t/text()",namespaces=NS))
            if observed!=expected or tokens(original)!=tokens(observed) or mode=="highlight" and original!=observed:raise RuntimeError("Unexpected text or protected factual token change")
        data=etree.tostring(root,encoding="UTF-8",xml_declaration=True,standalone=True)
        with zipfile.ZipFile(t,"x",compression=zipfile.ZIP_DEFLATED) as out:
            for item in z.infolist():out.writestr(item,data if item.filename=="word/document.xml" else z.read(item.filename))
    with zipfile.ZipFile(s) as a,zipfile.ZipFile(t) as b:
        if b.testzip() is not None or a.namelist()!=b.namelist() or any(a.read(n)!=b.read(n) for n in a.namelist() if n!="word/document.xml"):raise RuntimeError("Unexpected package part change")
    if digest(s)!=before:raise RuntimeError("Original changed")
    return {"status":"PARTIAL","source_sha256":before,"output_sha256":digest(t),"selected_ids":[e["id"] for e in edits],"mode":mode,"category":category,"native_rendering":"NOT_RUN","limitations":"Approved exact spans in ordinary main-body paragraphs, including table cells. Cross-run edits require equivalent OOXML run formatting. No native tracked changes, field repair or scientific rewrite."}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source");a.add_argument("target");a.add_argument("config");x=a.parse_args()
    print(json.dumps(apply_spans(x.source,x.target,json.loads(Path(x.config).read_text(encoding="utf-8"))),ensure_ascii=False,indent=2))

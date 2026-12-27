"""Explicit Arabic academic DOCX formatting; only document.xml changes.
No automatic scientific rewrite, fake page numbers, or host-rendering claims."""
import argparse,copy,json,math,re,zipfile,hashlib
from pathlib import Path
from lxml import etree
from docx_review import tag,NS,safe_members,load_main,parser,digest

P_ORDER="pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE autoSpaceDN bidi adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection textAlignment textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange".split()
R_ORDER="rStyle rFonts b bCs i iCs caps smallCaps strike dstrike outline shadow emboss imprint noProof snapToGrid vanish webHidden color spacing w kern position sz szCs highlight u effect bdr shd fitText vertAlign rtl cs em lang eastAsianLayout specVanish oMath rPrChange".split()
T_ORDER="tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize tblStyleColBandSize tblW jc tblCellSpacing tblInd tblBorders shd tblLayout tblCellMar tblLook tblCaption tblDescription tblPrChange".split()
TR_ORDER="cnfStyle divId gridBefore gridAfter wBefore wAfter cantSplit trHeight tblHeader tblCellSpacing jc hidden ins del trPrChange".split()
SECT_ORDER="headerReference footerReference footnotePr endnotePr type pgSz pgMar paperSrc pgBorders lnNumType pgNumType cols formProt vAlign noEndnote titlePg textDirection bidi rtlGutter docGrid printerSettings sectPrChange".split()
AR=re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]")
LAT=re.compile(r"[A-Za-z]")
def norm(s):return " ".join(s.split())
def text(p):return "".join(p.xpath(".//w:t/text()",namespaces=NS))
def local(el):return etree.QName(el).localname
def setprop(parent,name,attrs,order):
    found=parent.findall(tag(name))
    if len(found)>1:raise ValueError("Duplicate existing property: "+name)
    if found:el=found[0]
    else:
        el=etree.Element(tag(name));rank=order.index(name)
        for i,ch in enumerate(parent):
            n=local(ch)
            if n in order and order.index(n)>rank:parent.insert(i,el);break
        else:parent.append(el)
    for k,v in attrs.items():el.set(tag(k),str(v))
    return el
def props(el,name):
    p=el.find(tag(name))
    if p is None:p=etree.Element(tag(name));el.insert(0,p)
    return p
def plain(p):
    # Live citations, fields, content controls, revisions, equations, drawings
    # and hyperlinks are preserved byte-for-byte at subtree level.
    return not p.xpath(".//w:fldChar|.//w:instrText|.//w:fldSimple|.//w:sdt|.//w:ins|.//w:del|.//w:hyperlink|.//w:drawing|.//w:object|.//w:pPrChange|.//w:rPrChange|.//*[local-name()='oMath' or local-name()='oMathPara']",namespaces=NS)
def heading_levels(z):
    if "word/styles.xml" not in z.namelist():return {}
    raw=z.read("word/styles.xml")
    if b"<!DOCTYPE" in raw.upper():raise ValueError("DTD not allowed")
    root=etree.fromstring(raw,parser());styles={}
    for el in root.findall(tag("style")):
        key=el.get(tag("styleId"));ol=el.find("w:pPr/w:outlineLvl",NS);base=el.find(tag("basedOn"))
        if key:styles[key]=(int(ol.get(tag("val"))) if ol is not None else None,base.get(tag("val")) if base is not None else None)
    def resolve(key,seen):
        if key in seen or key not in styles:return None
        val,base=styles[key]
        return val if val is not None else resolve(base,seen|{key})
    return {k:resolve(k,set()) for k in styles}
def outline_level(p,levels):
    ol=p.find("w:pPr/w:outlineLvl",NS);style=p.find("w:pPr/w:pStyle",NS)
    if ol is not None:n=int(ol.get(tag("val")))
    elif style is not None:n=levels.get(style.get(tag("val")))
    else:n=None
    return n+1 if n is not None and 0<=n<=8 else None
def expected_outline(headings,expected):
    if not isinstance(expected,list) or len(expected)>1000:raise ValueError("Expected outline must be an ordered list")
    keys=[]
    for row in expected:
        if not isinstance(row,dict) or set(row)!={"title","level"} or not isinstance(row["title"],str) or not norm(row["title"]) or type(row["level"]) is not int or not 1<=row["level"]<=9:raise ValueError("Explicit expected heading title and level required")
        keys.append((norm(row["title"]),row["level"]))
    actual=[(norm(x["title"]),x["level"]) for x in headings]
    from collections import Counter
    missing=list((Counter(keys)-Counter(actual)).elements());extra=list((Counter(actual)-Counter(keys)).elements())
    return {"matches_exactly":actual==keys,"missing":[{"title":a,"level":b} for a,b in missing],"unexpected":[{"title":a,"level":b} for a,b in extra],"order_or_level_mismatch":actual!=keys,"duplicate_actual":[{"title":a,"level":b,"count":n} for (a,b),n in Counter(actual).items() if n>1]}
def audit_root(z,root,expected=None):
    levels=heading_levels(z);body=root.find(tag("body"));ps=body.findall(tag("p"));headings=[]
    for i,p in enumerate(ps):
        level=outline_level(p,levels)
        if level and norm(text(p)):headings.append({"paragraph_index":i,"title":text(p),"level":level})
    for i,row in enumerate(headings):
        start=row["paragraph_index"]+1;end=headings[i+1]["paragraph_index"] if i+1<len(headings) else len(ps)
        # A parent heading can legitimately introduce a subsection immediately.
        row["direct_text_paragraphs"]=sum(bool(norm(text(p))) for p in ps[start:end])
    jumps=[{"title":row["title"],"level":row["level"]} for i,row in enumerate(headings) if row["level"]>(headings[i-1]["level"]+1 if i else 1)]
    toc=any(re.search(r"\bTOC\b",s,re.I) for s in root.xpath(".//w:instrText/text()|.//w:fldSimple/@w:instr",namespaces=NS))
    omml_count=len(root.xpath(".//*[local-name()='oMathPara' or local-name()='oMath']",namespaces=NS))
    return {"status":"PARTIAL","body_paragraphs":len(ps),"headings":headings,"hierarchy_jumps":jumps,"table_count":len(root.xpath(".//w:tbl",namespaces=NS)),"drawing_count":len(root.xpath(".//w:drawing",namespaces=NS)),"omml_count":omml_count,"toc_field_present":toc,"protected_body_paragraphs":[i for i,p in enumerate(ps) if not plain(p)],"outline_comparison":expected_outline(headings,expected) if expected is not None else None,"native_rendering":"NOT_RUN","limitations":"Main-body semantic heading audit only; empty direct text may have child sections, tables or figures; no scientific completeness or pagination inferred."}
def audit(source,expected=None):
    p=Path(source).resolve(strict=True)
    if p.suffix.lower()!=".docx":raise ValueError("DOCX only")
    before=digest(p)
    with zipfile.ZipFile(p) as z:
        safe_members(z);result=audit_root(z,load_main(z),expected)
    if digest(p)!=before:raise RuntimeError("Source changed")
    return {**result,"source_sha256":before}

def bounded(v,lo,hi):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError("Invalid profile number")
    return v
def validate_profile(p):
    required={"profile_id","arabic_font","latin_font","body_pt","heading_pts","caption_pt","table_pt","line_spacing","space_after_pt","page_margins_cm","page_size_cm","body_alignment","locale"}
    if not isinstance(p,dict) or not required<=set(p):raise ValueError("Explicit academic profile required")
    for k in ("profile_id","arabic_font","latin_font","locale"):
        if not isinstance(p[k],str) or not p[k].strip() or len(p[k])>100:raise ValueError("Invalid profile string")
    if not re.fullmatch(r"(?:ar|en)(?:-[A-Za-z0-9]+)*",p["locale"]) or p["body_alignment"] not in ("right","left","both"):raise ValueError("Supported locale (ar/en) and body alignment required")
    if not isinstance(p["heading_pts"],list) or len(p["heading_pts"])!=9:raise ValueError("Nine heading sizes required")
    for v in [p["body_pt"],p["caption_pt"],p["table_pt"],*p["heading_pts"]]:bounded(v,8,36)
    bounded(p["line_spacing"],1,2.5);bounded(p["space_after_pt"],0,24)
    if not isinstance(p["page_margins_cm"],dict) or set(p["page_margins_cm"])!={"top","bottom","left","right"} or not isinstance(p["page_size_cm"],list) or len(p["page_size_cm"])!=2:raise ValueError("Explicit margins and page dimensions required")
    for v in p["page_margins_cm"].values():bounded(v,.5,5)
    for v in p["page_size_cm"]:bounded(v,10,50)
    if p["page_size_cm"][0]-p["page_margins_cm"]["left"]-p["page_margins_cm"]["right"]<5 or p["page_size_cm"][1]-p["page_margins_cm"]["top"]-p["page_margins_cm"]["bottom"]<5:raise ValueError("Insufficient page area")
def format_p(p,profile,role,direction,level=None,style_id=None):
    pp=props(p,"pPr");rtl=direction=="rtl";heading=role=="heading"
    if style_id:
        setprop(pp,"pStyle",{"val":style_id},P_ORDER)
    size=profile["heading_pts"][level-1] if heading else profile["caption_pt"] if role=="caption" else profile["table_pt"] if role=="table" else profile["body_pt"]
    if role=="title":size=profile["heading_pts"][0]
    # Phase 0 (Microsoft Word 16, compatibilityMode=15) verified:
    # in RTL paragraphs (w:bidi=1), logical right-alignment MUST use "start", never "right".
    if role in ("title","caption"):
        align="center"
    elif heading or role in ("table","reference") or rtl!=profile["locale"].startswith("ar"):
        align="start" if rtl else "left"
    else:
        align={"right":"start","left":"end"}.get(profile["body_alignment"],"both") if rtl else profile["body_alignment"]
    setprop(pp,"bidi",{"val":int(rtl)},P_ORDER);setprop(pp,"jc",{"val":align},P_ORDER);setprop(pp,"widowControl",{"val":1},P_ORDER)
    setprop(pp,"spacing",{"before":240 if heading else 0,"after":round(profile["space_after_pt"]*20),"line":round(profile["line_spacing"]*240),"lineRule":"auto"},P_ORDER)
    if heading:
        setprop(pp,"outlineLvl",{"val":level-1},P_ORDER);setprop(pp,"keepNext",{"val":1},P_ORDER);setprop(pp,"keepLines",{"val":1},P_ORDER)
    # Do not replace paragraph styles, numbering, or emphasis by default;
    # direct outline level is usable by a native TOC using its outline-level switch.
    for run in p.findall(tag("r")):
        if not run.findall(tag("t")):continue
        rp=props(run,"rPr");fonts=setprop(rp,"rFonts",{"ascii":profile["latin_font"],"hAnsi":profile["latin_font"],"cs":profile["arabic_font"]},R_ORDER)
        for k in ("asciiTheme","hAnsiTheme","cstheme","csTheme","eastAsiaTheme"):
            fonts.attrib.pop(tag(k),None)
        setprop(rp,"sz",{"val":round(size*2)},R_ORDER);setprop(rp,"szCs",{"val":round(size*2)},R_ORDER)
        t=text(run)
        if rtl and AR.search(t):
            setprop(rp,"rtl",{"val":1},R_ORDER);setprop(rp,"lang",{"bidi":profile["locale"] if profile["locale"].startswith("ar") else "ar-EG"},R_ORDER)
        elif AR.search(t) and not LAT.search(t):
            setprop(rp,"rtl",{"val":1},R_ORDER);setprop(rp,"lang",{"bidi":profile["locale"] if profile["locale"].startswith("ar") else "ar-EG"},R_ORDER)
        elif LAT.search(t) and not AR.search(t):
            setprop(rp,"rtl",{"val":0},R_ORDER);setprop(rp,"lang",{"val":profile["locale"] if profile["locale"].startswith("en") else "en-US"},R_ORDER)
        if heading or role=="title":setprop(rp,"b",{"val":1},R_ORDER);setprop(rp,"bCs",{"val":1},R_ORDER)

def format_document(source,target,config):
    s=Path(source).resolve(strict=True);t=Path(target)
    if s.suffix.lower()!=".docx" or t.suffix.lower()!=".docx" or t.exists() or t.is_symlink() or t.resolve()==s:raise ValueError("New DOCX copy required")
    if not isinstance(config,dict) or config.get("formatting_approved") is not True or config.get("scope")!="format-only" or config.get("source_sha256")!=digest(s):raise ValueError("Explicit formatting-only approval and current source hash required")
    p=config["profile"];validate_profile(p);before=digest(s)
    with zipfile.ZipFile(s) as z:
        safe_members(z);root=load_main(z);body=root.find(tag("body"));ps=body.findall(tag("p"));tables=body.findall(tag("tbl"))
        original=audit_root(z,root,config.get("expected_outline"));assignments=config.get("paragraphs",[]);used=set();skipped=[]
        apply_semantic=config.get("apply_semantic_styles",False)
        if type(apply_semantic) is not bool:raise ValueError("apply_semantic_styles must be boolean")
        extra_parts={}
        doc_dir="ltr" if p["locale"].startswith("en") else "rtl"
        if apply_semantic:
            from academic_docx_styles import apply_styles_to_xml_element as _merge_styles, detect_heading_direction as _detect_dir
            if "word/styles.xml" in z.namelist():
                raw_styles=z.read("word/styles.xml")
                if b"<!DOCTYPE" in raw_styles.upper():raise ValueError("DTD not allowed in styles.xml")
                styles_root=etree.fromstring(raw_styles,parser())
                _merge_styles(styles_root,p,doc_dir)
                extra_parts["word/styles.xml"]=etree.tostring(styles_root,encoding="UTF-8",xml_declaration=True,standalone=True)
            else:
                raise ValueError("Missing word/styles.xml; cannot merge semantic styles safely")
        if not isinstance(assignments,list) or len(assignments)>len(ps):raise ValueError("Explicit paragraph plan required")
        for a in assignments:
            i=a["index"];role=a["role"];d=a["direction"];level=a.get("level")
            if type(i) is not int or not 0<=i<len(ps) or i in used or a.get("original")!=text(ps[i]) or role not in ("body","heading","title","caption","reference") or d not in ("rtl","ltr") or role=="heading" and (type(level) is not int or not 1<=level<=9):raise ValueError("Stale or invalid paragraph plan")
            used.add(i)
            if not plain(ps[i]):skipped.append(i);continue
            sid=None
            if apply_semantic:
                txt_val=text(ps[i]).strip()
                if role=="title":sid="SIRAGTitleEN" if (doc_dir=="rtl" and d=="ltr") else "Title"
                elif role=="caption":sid="Caption"
                elif role=="reference":sid="SIRAGReferenceEN" if d=="ltr" else "SIRAGReferenceAR"
                elif role=="heading":
                    hdir=_detect_dir(txt_val,doc_dir,d)
                    if doc_dir=="rtl" and txt_val in ("الملخص","ملخص الدراسة","ملخص البحث"):sid="SIRAGAbstractHeadingAR"
                    elif doc_dir=="rtl" and hdir=="ltr" and txt_val.rstrip(":").lower()=="abstract":sid="SIRAGAbstractHeadingEN"
                    elif doc_dir=="rtl" and hdir=="ltr":sid=f"SIRAGHeadingEN{level}"
                    else:sid=f"Heading{level}"
                else:sid="SIRAGBodyEN" if (doc_dir=="rtl" and d=="ltr") else "Normal"
            format_p(ps[i],p,role,d,level,style_id=sid)
        # International academic citation standard: normalize cross-run / Arabic-Indic / institutional colored citations to black (#000000)
        from word_native_review import normalize_colored_citations_to_black
        citations_normalized_to_black,_=normalize_colored_citations_to_black(root,track_rpr_change=False)
        table_ids=config.get("rtl_table_indices",[])
        if not isinstance(table_ids,list) or any(type(i) is not int or not 0<=i<len(tables) for i in table_ids) or len(set(table_ids))!=len(table_ids):raise ValueError("Explicit table indices required")
        for i in table_ids:
            table=tables[i]
            if table.xpath(".//w:tblPrChange|.//w:trPrChange|.//w:tcPrChange|.//w:ins|.//w:del|.//w:sdt",namespaces=NS):raise ValueError("Protected table; use native editor")
            tp=props(table,"tblPr");setprop(tp,"bidiVisual",{"val":1},T_ORDER)
            rows=table.findall(tag("tr"))
            if rows:
                setprop(props(rows[0],"trPr"),"tblHeader",{"val":1},TR_ORDER)
                for rnode in rows[1:]:
                    cell_texts=[norm(text(p_el)) for p_el in rnode.xpath("./w:tc/w:p",namespaces=NS)]
                    if max((len(ct) for ct in cell_texts),default=0)<=400 and len(cell_texts)<=24:
                        setprop(props(rnode,"trPr"),"cantSplit",{"val":1},TR_ORDER)
            for q in table.xpath("./w:tr/w:tc/w:p",namespaces=NS):
                if plain(q) and norm(text(q)):format_p(q,p,"table","rtl" if AR.search(text(q)) else "ltr")
        if config.get("apply_page_layout") is True:
            for sec in root.xpath(".//w:sectPr",namespaces=NS):
                if sec.find(tag("sectPrChange")) is not None:raise ValueError("Tracked section formatting unsupported")
                twips=lambda cm:round(cm*1440/2.54)
                w,h=p["page_size_cm"];setprop(sec,"pgSz",{"w":twips(w),"h":twips(h),"orient":"landscape" if w>h else "portrait"},SECT_ORDER)
                setprop(sec,"pgMar",{k:twips(v) for k,v in p["page_margins_cm"].items()},SECT_ORDER)
                if doc_dir=="rtl":setprop(sec,"bidi",{"val":1},SECT_ORDER)
        toc=config.get("insert_toc_before")
        if toc is not None:
            if original["toc_field_present"] or type(toc) is not int or not 0<=toc<len(ps):raise ValueError("Existing TOC or invalid insertion location")
            # Real complex field, no invented cached entries or page numbers.
            q=etree.Element(tag("p"));pp=props(q,"pPr");setprop(pp,"bidi",{"val":1},P_ORDER)
            for kind in ("begin","instruction","separate","end"):
                rr=etree.SubElement(q,tag("r"))
                if kind=="instruction":
                    it=etree.SubElement(rr,tag("instrText"));it.set("{http://www.w3.org/XML/1998/namespace}space","preserve");it.text=' TOC \\o "1-9" \\h \\z \\u '
                else:
                    el=etree.SubElement(rr,tag("fldChar"));el.set(tag("fldCharType"),kind)
                    if kind=="begin":el.set(tag("dirty"),"true")
            body.insert(body.index(ps[toc]),q)
        # Scientific text, including existing citations, tabs, fields, images,
        # table cells, math and deleted text, must remain exactly unchanged.
        old=load_main(z)
        def content_signature(el):
            q=copy.deepcopy(el)
            for node in q.xpath(".//w:pPr|.//w:rPr|.//w:tblPr|.//w:trPr|.//w:sectPr",namespaces=NS):
                if node.getparent() is not None:node.getparent().remove(node)
            # Coalesce adjacent plain text-only w:r nodes so formatting-only run splits (e.g., normalizing colored citations to #000000) do not trip content integrity while any text/field/image/math change still fails strictly.
            for pnode in q.xpath(".//w:p",namespaces=NS):
                kids=list(pnode)
                i=0
                while i+1<len(kids):
                    a,b=kids[i],kids[i+1]
                    if a.tag==tag("r") and b.tag==tag("r") and len(a)==1 and len(b)==1 and a[0].tag==tag("t") and b[0].tag==tag("t"):
                        a[0].text=(a[0].text or "")+(b[0].text or "")
                        a[0].attrib.pop("{http://www.w3.org/XML/1998/namespace}space",None)
                        pnode.remove(b);kids.pop(i+1)
                    else:
                        if a.tag==tag("r") and len(a)==1 and a[0].tag==tag("t"):
                            a[0].attrib.pop("{http://www.w3.org/XML/1998/namespace}space",None)
                        i+=1
                if kids and kids[-1].tag==tag("r") and len(kids[-1])==1 and kids[-1][0].tag==tag("t"):
                    kids[-1][0].attrib.pop("{http://www.w3.org/XML/1998/namespace}space",None)
            return etree.tostring(q,method="c14n")
        if toc is not None:
            parent=q.getparent();pos=parent.index(q);parent.remove(q)
            if content_signature(root)!=content_signature(old):raise RuntimeError("Unexpected content change")
            parent.insert(pos,q)
        elif content_signature(root)!=content_signature(old):raise RuntimeError("Unexpected content change")
        final=audit_root(z,root,config.get("expected_outline"))
        data=etree.tostring(root,encoding="UTF-8",xml_declaration=True,standalone=True)
        changed_parts={"word/document.xml":data,**extra_parts}
        with zipfile.ZipFile(t,"x",compression=zipfile.ZIP_DEFLATED) as out:
            written=set()
            for item in z.infolist():
                out.writestr(item,changed_parts[item.filename] if item.filename in changed_parts else z.read(item.filename))
                written.add(item.filename)
            for name,payload in changed_parts.items():
                if name not in written:out.writestr(name,payload)
        diff_manifest={
            "track_changes_type":"FORMAT_DIFF_REPORT_NOT_W_PPRCHANGE",
            "styles_merged":bool(apply_semantic),
            "formatted_paragraph_indices":sorted(i for i in used if i not in skipped),
            "protected_paragraphs_skipped":skipped,
            "rtl_tables_with_header_and_cantsplit":table_ids,
            "page_layout_applied":config.get("apply_page_layout") is True,
            "toc_inserted":toc is not None,
        }
    with zipfile.ZipFile(s) as a,zipfile.ZipFile(t) as b:
        if b.testzip() is not None or (not apply_semantic and a.namelist()!=b.namelist()) or any(a.read(n)!=b.read(n) for n in a.namelist() if n not in changed_parts):raise RuntimeError("Unexpected package part change")
    if digest(s)!=before:raise RuntimeError("Source changed")
    return {"status":"PARTIAL","source_sha256":before,"output_sha256":digest(t),"formatted_body_paragraphs":len(used)-len(skipped),"protected_paragraphs_skipped":skipped,"citations_normalized_to_black":citations_normalized_to_black,"rtl_tables":table_ids,"toc_refresh":"REQUIRED_IN_WORD" if toc is not None else "NOT_REQUESTED","profile_id":p["profile_id"],"before":original,"after":final,"formatting_diff_manifest":diff_manifest,"native_rendering":"NOT_RUN","font_availability":"NOT_RUN","limitations":"Formatting only; no scientific prose added, no fake TOC page numbers, no headers/footnotes/citation-field changes. Actual layout, fonts and TOC refresh require native rendering."}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source");a.add_argument("--config");a.add_argument("--target");x=a.parse_args()
    c=json.loads(Path(x.config).read_text(encoding="utf-8")) if x.config else {}
    result=format_document(x.source,x.target,c) if x.target else audit(x.source,c.get("expected_outline"))
    print(json.dumps(result,ensure_ascii=False,indent=2))

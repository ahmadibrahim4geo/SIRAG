"""Generate a new Arabic academic DOCX from explicitly approved section content.
This is a document assembler, not a source verifier or scientific author."""
import argparse,json,math,zipfile,hashlib,tempfile,shutil
from pathlib import Path
from academic_docx import validate_profile,audit,P_ORDER,R_ORDER,T_ORDER,TR_ORDER
from docx_review import digest,safe_members,load_main,NS
from academic_docx_styles import (
    BASE_LABELS_AR,
    BASE_LABELS_EN,
    BASE_SEQ_KEYS,
    FootnoteManager,
    LIST_TYPES,
    SUPPORTED_CAPTION_PLACEMENTS,
    SUPPORTED_CAPTION_SCHEMES,
    SUPPORTED_REF_TITLE_EMPHASIS,
    detect_heading_direction,
    detect_text_direction,
    ensure_academic_styles,
    jc_for_direction,
    language_locales,
    resolve_caption_target,
    resolve_index_layout,
    set_section_bidi,
    split_ltr_tokens,
    strip_theme_attrs,
)

def require_text(s,label,maxlen=100000):
    if not isinstance(s,str) or not s.strip() or len(s)>maxlen or any(ord(c)<32 and c not in '\n\t\r' for c in s):raise ValueError("Invalid "+label)
    return s
def create_document(target,c):
    from docx import Document
    from docx.shared import Pt,Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.section import WD_SECTION_START
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from PIL import Image
    t=Path(target)
    if t.suffix.lower()!=".docx" or t.exists() or t.is_symlink() or not t.parent.is_dir():raise ValueError("New DOCX path in existing authorized directory required")
    if not isinstance(c,dict) or c.get("creation_approved") is not True or c.get("content_approved") is not True:raise ValueError("Explicit creation and supplied-content approval required")
    if c.get("document_type") not in ("research-paper","thesis","scientific-report","research-proposal","standalone-chapter","book","book-chapter","literature-review"):raise ValueError("Explicit document type required")
    p=c["profile"];validate_profile(p);title=require_text(c["title"],"title",500)
    show_title=c.get("show_document_title",True)
    if type(show_title) is not bool or (not show_title and c.get("title_page") is True):
        raise ValueError("Document title display must agree with the title page option")
    numbering=c.get("numbering",{})
    if not isinstance(numbering,dict) or set(numbering)-{"headings","captions","page_sections","continuous_pages"} or type(numbering.get("headings",False)) is not bool or numbering.get("captions","continuous") not in ("continuous","chapter"):
        raise ValueError("Invalid optional numbering profile")
    chapter_captions=numbering.get("captions")=="chapter"
    if chapter_captions and not numbering.get("headings"):raise ValueError("Chapter captions require numbered headings")
    continuous=numbering.get("continuous_pages")
    if continuous is not None:
        if not isinstance(continuous,dict) or set(continuous)!={"start","cover"} or type(continuous["start"]) is not int or not 0<=continuous["start"]<=9999 or continuous["cover"] not in ("visible","hidden_counted","excluded") or c.get("page_number_footer") is not True or continuous["cover"]!="visible" and c.get("title_page") is not True:
            raise ValueError("Explicit continuous start and cover policy required")
    page_sections=numbering.get("page_sections")
    if continuous is not None and page_sections is not None:raise ValueError("Choose one page numbering policy")
    if page_sections is not None:
        if not isinstance(page_sections,dict) or set(page_sections)!={"preliminary_format","main_start"} or page_sections["preliminary_format"] not in ("lowerRoman","upperRoman","decimal","lowerLetter","upperLetter","arabicAbjad","arabicAlpha") or type(page_sections["main_start"]) is not int or not 0<=page_sections["main_start"]<=9999 or c.get("title_page") is not True or c.get("page_number_footer") is not True:
            raise ValueError("Page sections require cover, footer, supported preliminary format and main start")
    expected=c["expected_outline"];sections=c["sections"]
    if not isinstance(expected,list) or not isinstance(sections,list) or not 1<=len(expected)<=300:raise ValueError("Approved ordered outline required")
    caption_scheme=c.get("caption_scheme","legacy")
    if caption_scheme not in SUPPORTED_CAPTION_SCHEMES:raise ValueError("Unsupported caption_scheme")
    caption_placement=c.get("caption_placement","modern_default")
    if caption_placement not in SUPPORTED_CAPTION_PLACEMENTS:raise ValueError("Unsupported caption_placement")
    caption_labels=c.get("caption_labels")
    if caption_labels is not None and not isinstance(caption_labels,dict):raise ValueError("caption_labels must be an object")
    abstract_en_in_toc=c.get("abstract_en_in_toc",True)
    if type(abstract_en_in_toc) is not bool:raise ValueError("abstract_en_in_toc must be boolean")
    merge_photos_into_figures=c.get("merge_photos_into_figures",False)
    if type(merge_photos_into_figures) is not bool:raise ValueError("merge_photos_into_figures must be boolean")
    embed_fonts_on_save=c.get("embed_fonts_on_save",False)
    if type(embed_fonts_on_save) is not bool:raise ValueError("embed_fonts_on_save must be boolean")
    omit_empty_lists=c.get("omit_empty_lists",False)
    if type(omit_empty_lists) is not bool:raise ValueError("omit_empty_lists must be boolean")
    title_en=c.get("title_en")
    if title_en is not None:title_en=require_text(title_en,"title_en",500)
    reference_title_emphasis=c.get("reference_title_emphasis","none")
    if reference_title_emphasis not in SUPPORTED_REF_TITLE_EMPHASIS:raise ValueError("Unsupported reference_title_emphasis")
    target_editor=c.get("target_editor","word")
    if target_editor not in ("word","libreoffice","cross-editor"):
        raise ValueError("Unsupported target_editor")
    default_index_layout="classic_toc" if target_editor=="word" else "table"
    index_layout=c.get("index_layout",default_index_layout)
    if isinstance(index_layout,str):
        resolve_index_layout("contents",index_layout)
    elif isinstance(index_layout,dict):
        index_layout={**dict.fromkeys(("contents",*LIST_TYPES),default_index_layout),**index_layout}
        for lk in index_layout:resolve_index_layout(lk,index_layout)
    else:raise ValueError("index_layout must be a string or dict")
    ids=[];outline=[];outline_meta={}
    for row in expected:
        if not isinstance(row,dict) or not {"id","title","level"}<=set(row) or set(row)-{"id","title","level","direction","role","section_break"} or not isinstance(row["id"],str) or not row["id"] or row["id"] in ids or type(row["level"]) is not int or not 1<=row["level"]<=9 or row["level"]>(outline[-1]["level"]+1 if outline else 1):raise ValueError("Unique outline IDs and valid heading hierarchy required")
        if row.get("direction") is not None and row["direction"] not in ("rtl","ltr"):raise ValueError("Invalid heading direction")
        if row.get("role") is not None and (not isinstance(row["role"],str) or not row["role"].strip()):raise ValueError("Invalid heading role")
        if row.get("section_break") is not None and type(row["section_break"]) is not bool:raise ValueError("section_break must be boolean")
        htitle=require_text(row["title"],"heading",500)
        ids.append(row["id"]);outline.append({"title":htitle,"level":row["level"]})
        outline_meta[row["id"]]={"direction":row.get("direction"),"role":row.get("role"),"section_break":bool(row.get("section_break",False))}
    seen={}
    for row in sections:
        if not isinstance(row,dict) or row.get("id") not in ids or row["id"] in seen or row.get("status") not in ("COMPLETE","PARTIAL","MISSING") or not isinstance(row.get("blocks"),list):raise ValueError("Explicit section status and unique approved ID required")
        seen[row["id"]]={**row,"blocks":[dict(b) if isinstance(b,dict) else b for b in row["blocks"]]}
    if [r["id"] for r in sections]!=[i for i in ids if i in seen]:raise ValueError("Section content order does not match approved outline")
    sources=c.get("source_ids",[])
    if not isinstance(sources,list) or any(not isinstance(i,str) or not i for i in sources) or len(set(sources))!=len(sources):raise ValueError("Explicit unique source IDs required")
    approved_assets=c.get("approved_assets",[])
    if not isinstance(approved_assets,list) or len(approved_assets)>100:raise ValueError("Explicit asset list required")
    assets={}
    for a in approved_assets:
        if not isinstance(a,dict) or set(a)!={"id","path","sha256"} or not isinstance(a["id"],str) or a["id"] in assets:raise ValueError("Unique asset declaration required")
        path=Path(a["path"])
        if path.is_symlink():raise ValueError("Asset symlink unsupported")
        path=path.resolve(strict=True)
        if path.suffix.lower() not in (".png",".jpg",".jpeg") or not path.is_file() or path.stat().st_size>20*1024*1024 or digest(path)!=a["sha256"]:raise ValueError("Approved local image hash/format mismatch")
        with Image.open(path) as im:
            if im.width*im.height>30_000_000:raise ValueError("Asset dimensions exceed cap")
            im.verify()
        assets[a["id"]]=(path,a["sha256"])
    labels=BASE_LABELS_AR
    keys=BASE_SEQ_KEYS
    list_types=LIST_TYPES
    visual_kinds=("figure","map","photo","chart","plate","satellite")
    targets={i:"heading" for i in ids}
    auto_id_seq=0
    for row in seen.values():
        for b in row["blocks"]:
            if isinstance(b,dict) and (b.get("kind") in keys or b.get("kind")=="visual_placeholder"):
                if "id" in b:
                    ident=b["id"]
                    if not isinstance(ident,str) or not ident or ident in targets:raise ValueError("Unique caption target ID required")
                    targets[ident]="caption"
                elif isinstance(index_layout,str) and index_layout=="table" or (isinstance(index_layout,dict) and any(v=="table" for v in index_layout.values())):
                    auto_id_seq+=1
                    b_kind=b.get("visual_kind","map") if b.get("kind")=="visual_placeholder" else b.get("kind")
                    ident=f"auto_{b_kind}_{auto_id_seq}"
                    while ident in targets:
                        auto_id_seq+=1;ident=f"auto_{b_kind}_{auto_id_seq}"
                    b["id"]=ident;targets[ident]="caption"
    coverage=[];blocks_total=0
    for item in expected:
        row=seen.get(item["id"],{"status":"MISSING","blocks":[]})
        refs=row.get("source_ids",[])
        if not isinstance(refs,list) or any(x not in sources for x in refs):raise ValueError("Unknown source ID")
        blocks=row["blocks"];blocks_total+=len(blocks)
        if blocks_total>3000:raise ValueError("Document block limit")
        if row["status"]=="COMPLETE" and not blocks:raise ValueError("Heading-only section cannot be COMPLETE")
        if row["status"]=="MISSING" and blocks:raise ValueError("Missing section cannot contain approved content")
        if row["status"]=="COMPLETE" and row.get("content_reviewed") is not True:raise ValueError("Complete status requires supplied content review declaration")
        coverage.append({"id":item["id"],"title":item["title"],"level":item["level"],"declared_status":row["status"],"blocks":len(blocks),"source_ids":refs})
        for b in blocks:
            if not isinstance(b,dict):raise ValueError("Invalid content block")
            kind=b.get("kind")
            if "caption_direction" in b and b["caption_direction"] not in ("rtl", "ltr"):
                raise ValueError("Invalid caption direction")
            if kind=="paragraph":
                require_text(b.get("text"),"paragraph")
                if b.get("direction") not in ("rtl","ltr"):raise ValueError("Explicit paragraph direction required")
                if b.get("footnotes") is not None:
                    if not isinstance(b["footnotes"],list) or any(not isinstance(fn,dict) or not isinstance(fn.get("text"),str) or not fn["text"].strip() or fn.get("direction",b["direction"]) not in ("rtl","ltr") for fn in b["footnotes"]):raise ValueError("Invalid paragraph footnotes")
            elif kind=="table":
                require_text(b.get("caption"),"table caption",500);require_text(b.get("source"),"table source",1000)
                rows=b.get("rows")
                if not isinstance(rows,list) or not 2<=len(rows)<=200 or not isinstance(rows[0],list) or not 1<=len(rows[0])<=12 or any(not isinstance(x,list) or len(x)!=len(rows[0]) or any(not isinstance(y,str) or len(y)>1000 for y in x) for x in rows):raise ValueError("Rectangular bounded table with header required")
                if type(b.get("rtl")) is not bool:raise ValueError("Explicit table direction required")
            elif kind in visual_kinds:
                require_text(b.get("caption"),"caption",500);require_text(b.get("source"),"asset source",1000)
                if b.get("asset_id") not in assets:raise ValueError("Image not approved")
                if not isinstance(b.get("width_cm"),(int,float)) or isinstance(b["width_cm"],bool) or not math.isfinite(b["width_cm"]) or not 1<=b["width_cm"]<=p["page_size_cm"][0]-p["page_margins_cm"]["left"]-p["page_margins_cm"]["right"]:raise ValueError("Image width outside page")
                if b.get("visual_tier") is not None and b.get("visual_tier") not in ("MEASURED","LICENSED_PHOTO","SCHEMATIC_DIAGRAM","AI_CONCEPTUAL_ILLUSTRATION"):raise ValueError("Unsupported visual_tier")
            elif kind=="visual_placeholder":
                require_text(b.get("caption"),"placeholder caption",500);require_text(b.get("source"),"placeholder source",1000)
                if b.get("visual_kind","map") not in visual_kinds:raise ValueError("Unsupported visual_placeholder visual_kind")
                if b.get("suggested_specs") is not None:require_text(b.get("suggested_specs"),"suggested_specs",2000)
            elif kind=="reference":
                require_text(b.get("text"),"reference")
                if b.get("direction") not in ("rtl","ltr"):raise ValueError("Explicit reference direction required")
            elif kind=="ref_heading":
                require_text(b.get("text"),"reference heading",300)
                if b.get("direction") not in ("rtl","ltr"):raise ValueError("Explicit reference heading direction required")
            elif kind in ("equation","appendix"):
                require_text(b.get("caption"),"caption",500);require_text(b.get("source"),"source",1000);require_text(b.get("text"),"approved block text")
                if b.get("direction") not in ("rtl","ltr"):raise ValueError("Explicit block direction required")
            elif kind=="cross_reference":
                if not isinstance(b.get("target"),str) or b["target"] not in targets or b.get("mode") not in ("page","number") or b.get("direction") not in ("rtl","ltr"):raise ValueError("Invalid cross-reference target or mode")
                if b["mode"]=="number" and targets[b["target"]]=="heading" and not numbering.get("headings"):raise ValueError("Number reference requires numbered heading")
                for part in ("prefix","suffix"):
                    if not isinstance(b.get(part,""),str) or len(b.get(part,""))>10000:raise ValueError("Invalid reference text")
            else:raise ValueError("Unsupported block; do not silently omit")
    incomplete=[x["id"] for x in coverage if x["declared_status"]!="COMPLETE"]
    if incomplete and c.get("allow_partial") is not True:return {"status":"BLOCKED","reason":"Approved outline incomplete; no file created","coverage":coverage,"missing_or_partial":incomplete}
    d=Document()
    author=c.get("author")
    d.core_properties.author="" if author is None else require_text(author,"author",255)
    d.core_properties.last_modified_by=""
    d.core_properties.comments=""
    doc_dir=c.get("direction", "ltr" if p["locale"].startswith("en") else "rtl")
    if doc_dir not in ("rtl", "ltr"):raise ValueError("Invalid document direction")
    style_map=ensure_academic_styles(d,p,doc_dir,abstract_en_in_toc=abstract_en_in_toc,compatibility_mode=15,embed_fonts_on_save=embed_fonts_on_save)
    # The bundled Word template adds a decorative bottom rule to Title.
    for border in d.styles["Title"].element.xpath("./w:pPr/w:pBdr"):
        border.getparent().remove(border)
    sec=d.sections[0];sec.page_width=Cm(p["page_size_cm"][0]);sec.page_height=Cm(p["page_size_cm"][1])
    for k,v in p["page_margins_cm"].items():setattr(sec,k+"_margin",Cm(v))
    set_section_bidi(sec,doc_dir=="rtl")
    _W_NS="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    _TAG_CACHE={}
    _ORDER_RANKS={
        "pPr":{k:i for i,k in enumerate(P_ORDER)},
        "rPr":{k:i for i,k in enumerate(R_ORDER)},
        "tblPr":{k:i for i,k in enumerate(T_ORDER)},
        "trPr":{k:i for i,k in enumerate(TR_ORDER)},
    }
    def _wtag(name):
        t_=_TAG_CACHE.get(name)
        if t_ is None:t_=_W_NS+name;_TAG_CACHE[name]=t_
        return t_
    def elem(parent,name,attrs):
        wt=_wtag(name)
        q=parent.find(wt)
        if q is None:
            q=OxmlElement("w:"+name)
            ptag=parent.tag
            pname=ptag[ptag.rfind("}")+1:] if "}" in ptag else ptag
            ranks=_ORDER_RANKS.get(pname)
            if ranks is not None and name in ranks:
                rank=ranks[name]
                for i,ch in enumerate(parent):
                    ct=ch.tag
                    cname=ct[ct.rfind("}")+1:] if "}" in ct else ct
                    cr=ranks.get(cname)
                    if cr is not None and cr>rank:parent.insert(i,q);break
                else:parent.append(q)
            else:parent.append(q)
        for k,v in attrs.items():q.set(_wtag(k),str(v))
        return q
    _LAT_FONT=p["latin_font"];_AR_FONT=p["arabic_font"];_AR_LOCALE,_EN_LOCALE=language_locales(p["locale"])
    _W_RPR=_wtag("rPr");_W_RFONTS=_wtag("rFonts");_W_ASCII=_wtag("ascii");_W_HANSI=_wtag("hAnsi");_W_CS=_wtag("cs")
    def run_style(run,size,bold=False,italic=False,direction=None,force_ltr=False):
        r_el=run._r
        rp=r_el.find(_W_RPR)
        if rp is None:
            rp=OxmlElement("w:rPr");r_el.insert(0,rp)
        rf=rp.find(_W_RFONTS)
        if rf is None:
            rf=OxmlElement("w:rFonts");rp.insert(0,rf)
        else:
            strip_theme_attrs(rf)
        rf.set(_W_ASCII,_LAT_FONT);rf.set(_W_HANSI,_LAT_FONT);rf.set(_W_CS,_AR_FONT)
        hp=str(round(size*2))
        elem(rp,"sz",{"val":hp});elem(rp,"szCs",{"val":hp})
        if bold:elem(rp,"b",{"val":1});elem(rp,"bCs",{"val":1})
        if italic:elem(rp,"i",{"val":1});elem(rp,"iCs",{"val":1})
        if run.text:
            run_dir="ltr" if force_ltr else detect_text_direction(run.text,direction or doc_dir)
            elem(rp,"rtl",{"val":int(run_dir=="rtl")})
            elem(rp,"lang",{"val":_EN_LOCALE,"bidi":_AR_LOCALE})
    def add_text_runs(q,text_val,direction,size,bold=False,italic=False,include_numeric_tokens=False):
        for seg,is_ltr_tok in split_ltr_tokens(text_val,include_numeric_tokens=include_numeric_tokens):
            r=q.add_run(seg);run_style(r,size,bold=bold,italic=italic,direction=direction,force_ltr=is_ltr_tok)
    def add_reference_runs(q,text_val,direction,size,title_text=None,emphasis="none"):
        inc_num=(direction=="rtl")
        if emphasis!="none" and title_text and title_text in text_val:
            before,after=text_val.split(title_text,1)
            if before:add_text_runs(q,before,direction,size,bold=False,italic=False,include_numeric_tokens=inc_num)
            add_text_runs(q,title_text,direction,size,bold=(emphasis=="bold"),italic=(emphasis=="italic"),include_numeric_tokens=inc_num)
            if after:add_text_runs(q,after,direction,size,bold=False,italic=False,include_numeric_tokens=inc_num)
        else:
            add_text_runs(q,text_val,direction,size,bold=False,italic=False,include_numeric_tokens=inc_num)
    ref_num_ids={}
    def ref_list_num_id(group_key,ref_dir):
        if group_key in ref_num_ids:return ref_num_ids[group_key]
        n=d.part.numbering_part.element
        aid=max([int(x.get(qn("w:abstractNumId"))) for x in n.findall(qn("w:abstractNum"))]+[-1])+1
        nid=max([int(x.get(qn("w:numId"))) for x in n.findall(qn("w:num"))]+[0])+1
        a=OxmlElement("w:abstractNum");a.set(qn("w:abstractNumId"),str(aid))
        elem(a,"multiLevelType",{"val":"singleLevel"})
        l=OxmlElement("w:lvl");l.set(qn("w:ilvl"),"0");a.append(l)
        elem(l,"start",{"val":1});elem(l,"numFmt",{"val":"decimal"})
        elem(l,"lvlText",{"val":"%1-"})
        elem(l,"lvlJc",{"val":"start" if ref_dir=="rtl" else "left"})
        elem(l,"suff",{"val":"space"})
        first=n.find(qn("w:num"))
        if first is None:n.append(a)
        else:n.insert(n.index(first),a)
        num=OxmlElement("w:num");num.set(qn("w:numId"),str(nid));elem(num,"abstractNumId",{"val":aid});n.append(num)
        ref_num_ids[group_key]=nid
        return nid
    def para_style(q,direction,size,align=None,heading=False,keep_next=None,bold_runs=None):
        fmt=q.paragraph_format;fmt.space_after=Pt(p["space_after_pt"]);fmt.line_spacing=p["line_spacing"];fmt.widow_control=True
        fmt.keep_with_next=heading if keep_next is None else keep_next
        fmt.keep_together=heading
        if align is not None:
            logical_align={WD_ALIGN_PARAGRAPH.CENTER:"center",WD_ALIGN_PARAGRAPH.RIGHT:"right",WD_ALIGN_PARAGRAPH.LEFT:"left",WD_ALIGN_PARAGRAPH.JUSTIFY:"both"}.get(align,"right" if direction=="rtl" else "left")
            q.alignment=align
        else:
            leading="right" if direction=="rtl" else "left"
            logical_align=p["body_alignment"] if direction==doc_dir and not heading else leading
        pp=q._p.get_or_add_pPr();elem(pp,"bidi",{"val":int(direction=="rtl")})
        elem(pp,"jc",{"val":jc_for_direction(direction,logical_align)})
        for run in q.runs:
            rp=run._r.find(qn("w:rPr"))
            existing_rtl=rp.find(qn("w:rtl")) if rp is not None else None
            run_style(run,size,heading if bold_runs is None else bold_runs,direction=direction,
                      force_ltr=existing_rtl is not None and existing_rtl.get(qn("w:val"))=="0")
    def apply_pstyle(q,style_id):
        if style_id:
            pp=q._p.get_or_add_pPr()
            ps_el=pp.find(qn("w:pStyle"))
            if ps_el is None:
                ps_el=OxmlElement("w:pStyle");pp.insert(0,ps_el)
            ps_el.set(qn("w:val"),style_id)
    def paragraph(s,dir="rtl",size=None,style=None,align=None,keep_next=None,split_urls=False):
        if style is None:
            style=style_map["body_en"] if (dir=="ltr" and doc_dir=="rtl") else style_map["normal"]
        if split_urls and s:
            q=d.add_paragraph("");apply_pstyle(q,style);add_text_runs(q,s,dir,size or p["body_pt"],include_numeric_tokens=True)
            para_style(q,dir,size or p["body_pt"],align,keep_next=keep_next,bold_runs=False)
            return q
        q=d.add_paragraph(s);apply_pstyle(q,style);para_style(q,dir,size or p["body_pt"],align,keep_next=keep_next);return q
    def field(q,instruction,force_ltr=False):
        for kind in ("begin","instruction","separate","end"):
            rr=q.add_run()._r
            if force_ltr:
                rp=OxmlElement("w:rPr");rtl_el=OxmlElement("w:rtl");rtl_el.set(qn("w:val"),"0");rp.append(rtl_el);rr.append(rp)
            if kind=="instruction":
                e=OxmlElement("w:instrText");e.set("{http://www.w3.org/XML/1998/namespace}space","preserve");e.text=" "+instruction+" "
            else:
                e=OxmlElement("w:fldChar");e.set(qn("w:fldCharType"),kind)
                if kind=="begin":e.set(qn("w:dirty"),"true")
            rr.append(e)
    def bookmark_name(ident):
        return "SIRAG_"+hashlib.sha256(ident.encode("utf-8")).hexdigest()[:30]
    bookmark_counter=0
    def begin_bookmark(q,ident,before_text=False):
        nonlocal bookmark_counter
        bookmark_counter+=1
        e=OxmlElement("w:bookmarkStart");e.set(qn("w:id"),str(bookmark_counter));e.set(qn("w:name"),bookmark_name(ident))
        if before_text:q._p.insert(1 if q._p.pPr is not None else 0,e)
        else:q._p.append(e)
        return bookmark_counter
    def end_bookmark(q,bid):
        e=OxmlElement("w:bookmarkEnd");e.set(qn("w:id"),str(bid));q._p.append(e)
    def heading_numbering():
        n=d.part.numbering_part.element
        aid=max([int(x.get(qn("w:abstractNumId"))) for x in n.findall(qn("w:abstractNum"))]+[-1])+1
        nid=max([int(x.get(qn("w:numId"))) for x in n.findall(qn("w:num"))]+[0])+1
        a=OxmlElement("w:abstractNum");a.set(qn("w:abstractNumId"),str(aid))
        elem(a,"multiLevelType",{"val":"multilevel"})
        for level in range(9):
            l=OxmlElement("w:lvl");l.set(qn("w:ilvl"),str(level));a.append(l)
            elem(l,"start",{"val":1});elem(l,"numFmt",{"val":"decimal"})
            elem(l,"pStyle",{"val":"Heading"+str(level+1)})
            elem(l,"suff",{"val":"space"})
            elem(l,"lvlText",{"val":".".join("%"+str(i+1) for i in range(level+1))})
            elem(l,"lvlJc",{"val":"start"})
        first=n.find(qn("w:num"))
        if first is None:n.append(a)
        else:n.insert(n.index(first),a)
        num=OxmlElement("w:num");num.set(qn("w:numId"),str(nid));elem(num,"abstractNumId",{"val":aid});n.append(num)
        return nid
    heading_num_id=heading_numbering() if numbering.get("headings") else None
    def caption_dir(b):
        return detect_text_direction(b["caption"],doc_dir,b.get("caption_direction"))
    def source_line_for(b,kind,keep_next=False):
        line_dir=detect_text_direction(b["source"],caption_dir(b))
        tier_notes={
            "AI_CONCEPTUAL_ILLUSTRATION":("Note. AI-generated conceptual illustration for explanation only." if line_dir=="ltr" else "ملاحظة: رسم توضيحي مفاهيمي مولَّد للشرح فقط."),
            "SCHEMATIC_DIAGRAM":("Note. Conceptual schematic for explanation only." if line_dir=="ltr" else "ملاحظة: مخطط مفاهيمي توضيحي لأغراض الشرح فقط."),
            "LICENSED_PHOTO":("Licensed documentary photo. See source and license." if line_dir=="ltr" else "صورة توثيقية مرخّصة (انظر المصدر والرخصة)."),
        }
        if caption_placement=="apa7_top_caption":
            prefix="Note. " if line_dir=="ltr" else "ملاحظة/المصدر: "
        else:
            prefix="Source: " if line_dir=="ltr" else "المصدر: "
        src_line=prefix+b["source"]
        if b.get("visual_tier") in tier_notes:
            src_line=src_line+"\n"+tier_notes[b["visual_tier"]]
        return paragraph(src_line,dir=line_dir,size=max(8,p["caption_pt"]-1),style=style_map["visual_source"],align=WD_ALIGN_PARAGRAPH.CENTER,keep_next=keep_next,split_urls=True)
    def caption(b,kind,keep_next=False):
        direction=caption_dir(b)
        label,seq_key,_=resolve_caption_target(kind,direction,caption_scheme=caption_scheme,caption_labels=caption_labels,merge_photos_into_figures=merge_photos_into_figures)
        rtl_cap=direction=="rtl"
        cap_style_id=style_map.get(f"caption_{kind}",style_map["caption"])
        q=paragraph(label+" (",dir=direction,size=p["caption_pt"],style=cap_style_id,align=WD_ALIGN_PARAGRAPH.CENTER,keep_next=keep_next)
        bid=begin_bookmark(q,b["id"]) if "id" in b else None
        if chapter_captions:
            field(q,"STYLEREF 1 \\s")
            # Word 16 prepends RLM (\u200f) to STYLEREF 1 \s in RTL paragraphs;
            # wrapping "-" with matching RLM (\u200f-\u200f) prevents "-21" BiDi reordering
            # without legacy LRE/PDF controls.
            r_sep=q.add_run("\u200f-\u200f" if rtl_cap else "-")
            run_style(r_sep,p["caption_pt"],bold=True,direction=direction)
        field(q,"SEQ "+seq_key+" \\* ARABIC"+(" \\s 1" if chapter_captions else ""))
        if bid is not None:end_bookmark(q,bid)
        add_text_runs(q,"): "+b["caption"],direction,p["caption_pt"],bold=True,include_numeric_tokens=True)
        q.paragraph_format.keep_with_next=keep_next
        return q
    def apply_page_number(section,fmt,start,hide_first=False):
        section.footer.is_linked_to_previous=False
        section.different_first_page_header_footer=hide_first
        set_section_bidi(section,doc_dir=="rtl")
        pg=section._sectPr.find(qn("w:pgNumType"))
        if pg is None:
            pg=OxmlElement("w:pgNumType")
            section._sectPr.insert_element_before(pg,"w:cols","w:formProt","w:vAlign","w:noEndnote","w:titlePg","w:textDirection","w:bidi","w:rtlGutter","w:docGrid")
        pg.set(qn("w:fmt"),fmt);pg.set(qn("w:start"),str(start))
        q=section.footer.paragraphs[0];para_style(q,doc_dir,p["caption_pt"],WD_ALIGN_PARAGRAPH.CENTER);field(q,"PAGE")
    if show_title:
        q=d.add_paragraph(title,style="Title");para_style(q,detect_text_direction(title,doc_dir),p["heading_pts"][0],WD_ALIGN_PARAGRAPH.CENTER,True)
        if title_en is not None:
            q_en=d.add_paragraph(title_en);apply_pstyle(q_en,style_map["title_en"])
            para_style(q_en,"ltr",p["heading_pts"][0],WD_ALIGN_PARAGRAPH.CENTER,True)
    if author is not None and c.get("title_page") is True:
        paragraph(author,dir=doc_dir,align=WD_ALIGN_PARAGRAPH.CENTER)
    if continuous is not None:
        if continuous["cover"]=="excluded":
            d.add_section(WD_SECTION_START.NEW_PAGE)
            apply_page_number(d.sections[-1],"decimal",continuous["start"])
        else:
            apply_page_number(d.sections[0],"decimal",continuous["start"],continuous["cover"]=="hidden_counted")
            if c.get("title_page") is True:d.add_page_break()
    elif c.get("title_page") is True and page_sections is None:d.add_page_break()
    requested_lists=c.get("lists",[])
    if not isinstance(requested_lists,list) or len(set(requested_lists))!=len(requested_lists) or any(x not in {"contents",*list_types} for x in requested_lists):raise ValueError("Explicit supported list names required")
    def numbered_section(fmt,start):
        d.add_section(WD_SECTION_START.NEW_PAGE)
        apply_page_number(d.sections[-1],fmt,start)
    def _collect_list_entries(list_key):
        entries=[]
        if list_key=="contents":
            for item in expected:
                meta=outline_meta.get(item["id"],{})
                h_dir=detect_heading_direction(item["title"],doc_dir,meta.get("direction"))
                is_abs_en=(meta.get("role")=="abstract_en" or (doc_dir=="rtl" and h_dir=="ltr" and item["title"].strip().rstrip(":").lower()=="abstract"))
                if is_abs_en and not abstract_en_in_toc:continue
                entries.append({"id":item["id"],"title":item["title"],"level":item["level"],"direction":h_dir})
            return entries
        _,want_seq,_=resolve_caption_target(list_types[list_key],doc_dir,caption_scheme=caption_scheme,caption_labels=caption_labels,merge_photos_into_figures=merge_photos_into_figures)
        for item in expected:
            row=seen.get(item["id"],{"blocks":[]})
            for b in row["blocks"]:
                bkind=b.get("kind")
                if bkind=="visual_placeholder":bkind=b.get("visual_kind","map")
                if bkind not in keys:continue
                _,b_seq,_=resolve_caption_target(bkind,doc_dir,caption_scheme=caption_scheme,caption_labels=caption_labels,merge_photos_into_figures=merge_photos_into_figures)
                if b_seq==want_seq:
                    entries.append({"id":b["id"],"title":b["caption"],"kind":bkind,"direction":caption_dir(b)})
        return entries
    def _style_index_cell_bg(cell,fill_hex):
        tcPr=cell._tc.get_or_add_tcPr()
        shd=OxmlElement("w:shd");shd.set(qn("w:val"),"clear");shd.set(qn("w:color"),"auto");shd.set(qn("w:fill"),fill_hex);tcPr.append(shd)
    def _set_cell_width_cm(cell,width_cm):
        tcPr=cell._tc.get_or_add_tcPr()
        tcW=tcPr.find(qn("w:tcW"))
        if tcW is None:tcW=OxmlElement("w:tcW");tcPr.append(tcW)
        tcW.set(qn("w:w"),str(round(width_cm*1440/2.54)));tcW.set(qn("w:type"),"dxa")
    def _render_table_index(list_key):
        entries=_collect_list_entries(list_key)
        is_rtl=doc_dir=="rtl"
        usable_w=p["page_size_cm"][0]-p["page_margins_cm"]["left"]-p["page_margins_cm"]["right"]
        if list_key=="contents":
            headers=["الموضوع / العنوان","الصفحة"] if is_rtl else ["Heading / Topic","Page"]
            widths=[usable_w-2.2,2.2]
        else:
            headers=["الرقم","العنوان","الصفحة"] if is_rtl else ["No.","Title","Page"]
            widths=[2.0,usable_w-4.2,2.2]
        tbl=d.add_table(rows=max(2,1+len(entries)),cols=len(headers));tbl.style="Table Grid"
        if is_rtl:elem(tbl._tbl.tblPr,"bidiVisual",{"val":1})
        # Subtle institutional border palette
        tblBorders=tbl._tbl.tblPr.find(qn("w:tblBorders"))
        if tblBorders is not None:tbl._tbl.tblPr.remove(tblBorders)
        tb=OxmlElement("w:tblBorders")
        for side in ("top","left","bottom","right","insideH","insideV"):
            bd=OxmlElement("w:"+side);bd.set(qn("w:val"),"single");bd.set(qn("w:sz"),"6");bd.set(qn("w:space"),"0");bd.set(qn("w:color"),"8A9BB0");tb.append(bd)
        tbl._tbl.tblPr.append(tb)
        tblLayout=OxmlElement("w:tblLayout");tblLayout.set(qn("w:type"),"fixed");tbl._tbl.tblPr.append(tblLayout)
        tblGrid=tbl._tbl.tblGrid
        if tblGrid is not None:
            for gc,w_cm in zip(tblGrid.findall(qn("w:gridCol")),widths):
                gc.set(qn("w:w"),str(round(w_cm*1440/2.54)))
        elem(tbl.rows[0]._tr.get_or_add_trPr(),"tblHeader",{"val":1})
        elem(tbl.rows[0]._tr.get_or_add_trPr(),"cantSplit",{"val":1})
        for j,(htxt,w_cm) in enumerate(zip(headers,widths)):
            cell=tbl.rows[0].cells[j];_set_cell_width_cm(cell,w_cm);_style_index_cell_bg(cell,"EAF0F7")
            cell.text=htxt;q=cell.paragraphs[0]
            para_style(q,doc_dir,p["table_pt"],WD_ALIGN_PARAGRAPH.CENTER,keep_next=True,bold_runs=True)
            q.paragraph_format.space_after=Pt(2);q.paragraph_format.line_spacing=1.15
        if not entries:
            elem(tbl.rows[1]._tr.get_or_add_trPr(),"cantSplit",{"val":1})
            msg="—"
            row1_cells=tbl.rows[1].cells
            for j,w_cm in enumerate(widths):
                cell=row1_cells[j];_set_cell_width_cm(cell,w_cm)
                cell.text=msg;q=cell.paragraphs[0]
                para_style(q,doc_dir,p["table_pt"],WD_ALIGN_PARAGRAPH.CENTER,bold_runs=False)
                q.paragraph_format.space_after=Pt(2);q.paragraph_format.line_spacing=1.15
            return
        for ri,ent in enumerate(entries,start=1):
            trow=tbl.rows[ri];rcells=trow.cells
            elem(trow._tr.get_or_add_trPr(),"cantSplit",{"val":1})
            if list_key=="contents":
                c0=rcells[0];_set_cell_width_cm(c0,widths[0])
                q0=c0.paragraphs[0];q0.text=""
                indent_prefix="   "*max(0,ent["level"]-1)
                add_text_runs(q0,indent_prefix+ent["title"],ent["direction"],p["table_pt"],bold=(ent["level"]==1))
                para_style(q0,ent["direction"],p["table_pt"],WD_ALIGN_PARAGRAPH.RIGHT if ent["direction"]=="rtl" else WD_ALIGN_PARAGRAPH.LEFT,bold_runs=(ent["level"]==1))
                q0.paragraph_format.space_after=Pt(2);q0.paragraph_format.line_spacing=1.15
                c1=rcells[1];_set_cell_width_cm(c1,widths[1])
                q1=c1.paragraphs[0];q1.text=""
                field(q1,"PAGEREF "+bookmark_name(ent["id"])+" \\h")
                para_style(q1,doc_dir,p["table_pt"],WD_ALIGN_PARAGRAPH.CENTER,bold_runs=(ent["level"]==1))
                q1.paragraph_format.space_after=Pt(2);q1.paragraph_format.line_spacing=1.15
            else:
                c0=rcells[0];_set_cell_width_cm(c0,widths[0])
                q0=c0.paragraphs[0];q0.text=""
                field(q0,"REF "+bookmark_name(ent["id"])+" \\h")
                para_style(q0,doc_dir,p["table_pt"],WD_ALIGN_PARAGRAPH.CENTER,bold_runs=False)
                q0.paragraph_format.space_after=Pt(2);q0.paragraph_format.line_spacing=1.15
                c1=rcells[1];_set_cell_width_cm(c1,widths[1])
                q1=c1.paragraphs[0];q1.text=""
                entry_dir=ent["direction"]
                add_text_runs(q1,ent["title"],entry_dir,p["table_pt"],bold=False)
                para_style(q1,entry_dir,p["table_pt"],WD_ALIGN_PARAGRAPH.RIGHT if entry_dir=="rtl" else WD_ALIGN_PARAGRAPH.LEFT,bold_runs=False)
                q1.paragraph_format.space_after=Pt(2);q1.paragraph_format.line_spacing=1.15
                c2=rcells[2];_set_cell_width_cm(c2,widths[2])
                q2=c2.paragraphs[0];q2.text=""
                field(q2,"PAGEREF "+bookmark_name(ent["id"])+" \\h")
                para_style(q2,doc_dir,p["table_pt"],WD_ALIGN_PARAGRAPH.CENTER,bold_runs=False)
                q2.paragraph_format.space_after=Pt(2);q2.paragraph_format.line_spacing=1.15
    if omit_empty_lists:
        requested_lists=[k for k in requested_lists if k=="contents" or _collect_list_entries(k)]
    if page_sections is not None and requested_lists:numbered_section(page_sections["preliminary_format"],1)
    for k in requested_lists:
        label_map={"contents":"Table of Contents","tables":"List of Tables","figures":"List of Figures","maps":"List of Maps","photos":"List of Photos","charts":"List of Charts","plates":"List of Plates","equations":"List of Equations","appendices":"List of Appendices","satellites":"List of Satellite Images"} if doc_dir=="ltr" else {"contents":"فهرس المحتويات","tables":"قائمة الجداول","figures":"قائمة الأشكال","maps":"قائمة الخرائط","photos":"قائمة الصور","charts":"قائمة الرسوم البيانية","plates":"قائمة اللوحات","equations":"قائمة المعادلات","appendices":"قائمة الملاحق","satellites":"قائمة المرئيات الفضائية"}
        label=label_map[k]
        paragraph(label,dir=doc_dir,size=p["heading_pts"][0],style=style_map["front_heading"],align=WD_ALIGN_PARAGRAPH.CENTER,keep_next=True)
        if resolve_index_layout(k,index_layout)=="table":
            _render_table_index(k)
        else:
            q=paragraph("",dir=doc_dir,align=WD_ALIGN_PARAGRAPH.LEFT if doc_dir=="ltr" else WD_ALIGN_PARAGRAPH.RIGHT)
            if k=="contents":
                field(q,'TOC \\o "1-9" \\h \\z \\u')
            else:
                _,list_seq_key,_=resolve_caption_target(list_types[k],doc_dir,caption_scheme=caption_scheme,caption_labels=caption_labels,merge_photos_into_figures=merge_photos_into_figures)
                field(q,'TOC \\c "'+list_seq_key+'" \\h \\z')
    if page_sections is not None:numbered_section("decimal",page_sections["main_start"])
    elif requested_lists:d.add_page_break()
    if c.get("page_number_footer") is True and page_sections is None and continuous is None:
        q=sec.footer.paragraphs[0];para_style(q,doc_dir,p["caption_pt"],WD_ALIGN_PARAGRAPH.CENTER);field(q,"PAGE")
    expected_in_toc=[]
    fn_mgr=None
    def ensure_fn_mgr():
        nonlocal fn_mgr
        if fn_mgr is None:fn_mgr=FootnoteManager(d,p)
        return fn_mgr
    active_sec_dir=doc_dir
    def change_section_direction(direction):
        # Word clones the section properties. Preserve the format and footer,
        # but consume the explicit reset and cover-only settings just once.
        old_last=d.paragraphs[-1] if d.paragraphs else None
        if old_last is not None and old_last._p.xpath('./w:pPr/w:sectPr'):
            set_section_bidi(d.sections[-1],direction=="rtl")
            return
        new_sec=d.add_section(WD_SECTION_START.NEW_PAGE)
        if old_last is not None and old_last._p.xpath('./w:r/w:br[@w:type="page"]') and not old_last.text.strip():
            old_last._p.getparent().remove(old_last._p)
        pg=new_sec._sectPr.find(qn("w:pgNumType"))
        if pg is not None:pg.attrib.pop(qn("w:start"),None)
        new_sec.different_first_page_header_footer=False
        set_section_bidi(new_sec,direction=="rtl")
    for s_idx,item in enumerate(expected):
        row=seen.get(item["id"],{"status":"MISSING","blocks":[]});level=item["level"]
        meta=outline_meta.get(item["id"],{})
        h_role=meta.get("role")
        h_dir=detect_heading_direction(item["title"],doc_dir,meta.get("direction"))
        if h_role in ("abstract_ar","abstract_en"):
            h_dir="rtl" if h_role=="abstract_ar" else "ltr"
        has_prior_content=s_idx>0 or show_title or c.get("title_page") is True or bool(requested_lists)
        if meta.get("section_break") and has_prior_content:
            change_section_direction(h_dir)
            active_sec_dir=h_dir
        elif meta.get("section_break") and not has_prior_content:
            set_section_bidi(d.sections[0],h_dir=="rtl")
            active_sec_dir=h_dir
        elif h_dir==doc_dir and active_sec_dir!=doc_dir:
            change_section_direction(doc_dir)
            active_sec_dir=doc_dir
        if h_role=="abstract_ar" or (doc_dir=="rtl" and item["title"].strip() in ("الملخص","ملخص الدراسة","ملخص البحث")):
            h_style=style_map["abstract_heading_ar"];h_dir="rtl"
        elif h_role=="abstract_en" or (doc_dir=="rtl" and h_dir=="ltr" and item["title"].strip().rstrip(":").lower()=="abstract"):
            h_style=style_map["abstract_heading_en"];h_dir="ltr"
        elif doc_dir=="rtl" and h_dir=="ltr":
            h_style=style_map[f"heading_en_{level}"]
        else:
            h_style=style_map[f"heading_{level}"]
        is_excluded=(h_style==style_map["abstract_heading_en"] and not abstract_en_in_toc)
        q=d.add_paragraph(item["title"]);apply_pstyle(q,h_style)
        para_style(q,h_dir,p["heading_pts"][level-1],align=WD_ALIGN_PARAGRAPH.RIGHT if h_dir=="rtl" else WD_ALIGN_PARAGRAPH.LEFT,heading=True)
        if not is_excluded:
            expected_in_toc.append({"title":item["title"],"level":level})
        if heading_num_id is not None and not is_excluded:
            numpr=q._p.get_or_add_pPr().get_or_add_numPr()
            numpr.get_or_add_ilvl().val=level-1;numpr.get_or_add_numId().val=heading_num_id
        bid=begin_bookmark(q,item["id"],True);end_bookmark(q,bid)
        if row["status"]!="COMPLETE":
            message="This section is incomplete according to the coverage record." if doc_dir=="ltr" else "تنبيه: هذا القسم غير مكتمل وفق سجل التغطية المعتمد."
            paragraph(message,dir=doc_dir,size=p["caption_pt"])
        for b in row["blocks"]:
            kind=b["kind"]
            if kind=="paragraph":
                qp=paragraph(b["text"],b["direction"],split_urls=True)
                for fn in (b.get("footnotes") or []):
                    fn_dir=detect_text_direction(fn["text"],b["direction"],fn.get("direction"))
                    ensure_fn_mgr().add_footnote(qp,fn["text"],direction=fn_dir)
            elif kind=="ref_heading":
                rstyle=style_map["ref_section_en"] if b["direction"]=="ltr" else style_map["ref_section_ar"]
                q=d.add_paragraph(b["text"]);apply_pstyle(q,rstyle)
                para_style(q,b["direction"],p["heading_pts"][1],align=WD_ALIGN_PARAGRAPH.LEFT if b["direction"]=="ltr" else WD_ALIGN_PARAGRAPH.RIGHT,heading=True)
            elif kind=="reference":
                rstyle=style_map["ref_en"] if b["direction"]=="ltr" else style_map["ref_ar"]
                ref_sz=p["body_pt"]-1 if p["body_pt"]>=12 else p["body_pt"]
                q=d.add_paragraph("");apply_pstyle(q,rstyle)
                add_reference_runs(q,b["text"],b["direction"],ref_sz,title_text=b.get("title_text"),emphasis=b.get("title_emphasis",reference_title_emphasis))
                pp=q._p.get_or_add_pPr()
                elem(pp,"bidi",{"val":int(b["direction"]=="rtl")})
                elem(pp,"jc",{"val":jc_for_direction(b["direction"],"left" if b["direction"]=="ltr" else "right")})
                q.paragraph_format.space_after=Pt(4);q.paragraph_format.line_spacing=1.25;q.paragraph_format.widow_control=True
                if b.get("list_group"):
                    rnid=ref_list_num_id(b["list_group"],b["direction"])
                    numpr=pp.get_or_add_numPr()
                    numpr.get_or_add_ilvl().val=0;numpr.get_or_add_numId().val=rnid
            elif kind=="cross_reference":
                q=paragraph(b.get("prefix",""),b["direction"])
                instruction=("PAGEREF " if b["mode"]=="page" else "REF ")+bookmark_name(b["target"])+" \\h"
                if b["mode"]=="number" and targets[b["target"]]=="heading":instruction+=" \\n"
                field(q,instruction);run_style(q.add_run(b.get("suffix","")),p["body_pt"],direction=b["direction"])
            elif kind=="table":
                caption(b,kind,keep_next=True);table=d.add_table(rows=len(b["rows"]),cols=len(b["rows"][0]));table.style="Table Grid"
                if b["rtl"]:elem(table._tbl.tblPr,"bidiVisual",{"val":1})
                t_rows=table.rows
                elem(t_rows[0]._tr.get_or_add_trPr(),"tblHeader",{"val":1})
                for i,rowvals in enumerate(b["rows"]):
                    trow=t_rows[i];rcells=trow.cells
                    is_short_row=max((len(v) for v in rowvals),default=0)<=400 and max((v.count("\n") for v in rowvals),default=0)<=3
                    if i>0 and is_short_row:
                        elem(trow._tr.get_or_add_trPr(),"cantSplit",{"val":1})
                    is_hdr=(i==0)
                    for j,value in enumerate(rowvals):
                        cell=rcells[j];cell.text=value;q=cell.paragraphs[0]
                        cdir=detect_text_direction(value,"rtl" if b["rtl"] else "ltr")
                        numeric_value=bool(value.strip()) and not detect_text_direction(value,"")
                        align=WD_ALIGN_PARAGRAPH.RIGHT if numeric_value or cdir=="rtl" else WD_ALIGN_PARAGRAPH.LEFT
                        if numeric_value:cdir="ltr"
                        q.clear();add_text_runs(q,value,cdir,p["table_pt"],bold=is_hdr,include_numeric_tokens=True)
                        para_style(q,cdir,p["table_pt"],align,keep_next=is_hdr,bold_runs=is_hdr)
                source_line_for(b,kind,keep_next=False)
            elif kind=="equation":
                if b.get("omml") is True:
                    from lxml import etree as LET
                    M_NS="http://schemas.openxmlformats.org/officeDocument/2006/math"
                    q=d.add_paragraph();para_style(q,b["direction"],p["body_pt"],WD_ALIGN_PARAGRAPH.CENTER,keep_next=True)
                    om_para=LET.Element(f"{{{M_NS}}}oMathPara",nsmap={"m":M_NS})
                    om=LET.SubElement(om_para,f"{{{M_NS}}}oMath")
                    mr=LET.SubElement(om,f"{{{M_NS}}}r")
                    mt=LET.SubElement(mr,f"{{{M_NS}}}t");mt.text=b["text"]
                    q._p.append(om_para)
                else:
                    paragraph(b["text"],b["direction"],align=WD_ALIGN_PARAGRAPH.CENTER,keep_next=True)
                caption(b,kind,keep_next=True)
                source_line_for(b,kind,keep_next=False)
            elif kind=="appendix":
                caption(b,kind,keep_next=True)
                paragraph(b["text"],b["direction"],keep_next=True)
                source_line_for(b,kind,keep_next=False)
            elif kind=="visual_placeholder":
                vkind=b.get("visual_kind","map")
                if caption_placement=="apa7_top_caption":
                    caption(b,vkind,keep_next=True)
                box=d.add_table(rows=1,cols=1);box.style="Table Grid"
                if doc_dir=="rtl":elem(box._tbl.tblPr,"bidiVisual",{"val":1})
                elem(box.rows[0]._tr.get_or_add_trPr(),"cantSplit",{"val":1})
                cell=box.cell(0,0)
                tcPr=cell._tc.get_or_add_tcPr()
                shd=OxmlElement("w:shd");shd.set(qn("w:val"),"clear");shd.set(qn("w:color"),"auto");shd.set(qn("w:fill"),"F2F6FA");tcPr.append(shd)
                tcB=OxmlElement("w:tcBorders")
                for side in ("top","left","bottom","right"):
                    bd=OxmlElement("w:"+side);bd.set(qn("w:val"),"dashed");bd.set(qn("w:sz"),"12");bd.set(qn("w:space"),"0");bd.set(qn("w:color"),"5B7FA6");tcB.append(bd)
                tcPr.append(tcB)
                p0=cell.paragraphs[0]
                hdr="[Reserved Visual Placeholder — Insert by Researcher]" if doc_dir=="ltr" else "[موضع محجوز — يُدرج الباحث الخريطة/الشكل هنا لاحقًا]"
                p0.text=hdr;para_style(p0,doc_dir,p["caption_pt"],WD_ALIGN_PARAGRAPH.CENTER,True,keep_next=True)
                p1=cell.add_paragraph((("Title: " if doc_dir=="ltr" else "العنوان المعتمد: ")+b["caption"]))
                para_style(p1,doc_dir,p["table_pt"],WD_ALIGN_PARAGRAPH.CENTER,keep_next=True)
                if b.get("suggested_specs"):
                    p2=cell.add_paragraph((("Suggested specifications: " if doc_dir=="ltr" else "المواصفات المقترحة: ")+b["suggested_specs"]))
                    para_style(p2,doc_dir,p["table_pt"],WD_ALIGN_PARAGRAPH.CENTER,keep_next=True)
                p3=cell.add_paragraph((("Planned source/citation: " if doc_dir=="ltr" else "التوثيق والمصدر المخطَّط: ")+b["source"]))
                para_style(p3,doc_dir,p["caption_pt"],WD_ALIGN_PARAGRAPH.CENTER,keep_next=True)
                if caption_placement=="apa7_top_caption":
                    source_line_for(b,vkind,keep_next=False)
                elif caption_placement=="traditional_source_above":
                    source_line_for(b,vkind,keep_next=True);caption(b,vkind,keep_next=False)
                else:
                    caption(b,vkind,keep_next=True);source_line_for(b,vkind,keep_next=False)
            else:
                top_caption=caption_placement=="apa7_top_caption"
                if top_caption:caption(b,kind,keep_next=True)
                q=paragraph("",dir=caption_dir(b),align=WD_ALIGN_PARAGRAPH.CENTER,keep_next=True)
                path=assets[b["asset_id"]][0]
                with Image.open(path) as im:
                    page_height=p["page_size_cm"][1]-p["page_margins_cm"]["top"]-p["page_margins_cm"]["bottom"]
                    width=min(b["width_cm"],page_height*0.75*im.width/im.height)
                picture=q.add_run().add_picture(str(path),width=Cm(width))
                picture._inline.docPr.set("descr",b["caption"])
                if caption_placement=="traditional_source_above":
                    source_line_for(b,kind,keep_next=True);caption(b,kind,keep_next=False)
                else:
                    if not top_caption:caption(b,kind,keep_next=True)
                    source_line_for(b,kind,keep_next=False)
    if any(digest(path)!=sha for path,sha in assets.values()):raise RuntimeError("Asset changed")
    with tempfile.TemporaryDirectory(dir=t.parent) as tmp:
        staged=Path(tmp)/"output.docx";d.save(staged)
        check=audit(staged,expected_in_toc)
        if not check["outline_comparison"]["matches_exactly"]:raise RuntimeError("Generated outline differs")
        with zipfile.ZipFile(staged) as z:
            safe_members(z)
            if z.testzip() is not None:raise RuntimeError("Invalid output package")
        with t.open("xb") as out,staged.open("rb") as src:shutil.copyfileobj(src,out)
    requires_fields=bool(requested_lists) or c.get("page_number_footer") is True or any(
        block.get("kind") in (*keys,"visual_placeholder","cross_reference")
        for row in sections for block in row["blocks"])
    field_refresh=("REQUIRED_IN_WORD" if target_editor=="word" else "REQUIRED_IN_TARGET_EDITOR") if requires_fields else "NOT_REQUESTED"
    return {"status":"PARTIAL","document_type":c["document_type"],"output_sha256":digest(t),"coverage":coverage,"missing_or_partial":incomplete,"all_declared_sections_complete":not incomplete,"outline":check,"target_editor":target_editor,"index_layout":{k:resolve_index_layout(k,index_layout) for k in requested_lists},"field_refresh":field_refresh,"embed_fonts_flag_set":embed_fonts_on_save,"font_embedding_note":"OOXML embedTrueTypeFonts/saveSubsetFonts flags written; actual font bytes are embedded when saved/exported via Word." if embed_fonts_on_save else "Font embedding flag not requested.","native_rendering":"NOT_RUN","scientific_review":"NOT_RUN","limitations":"Assembled explicitly supplied content only; declarations and source IDs do not prove factual support. Verify actual fonts, page count, layout, lists and field results in the target editor."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("config");p.add_argument("target");p.add_argument("--v10-contract");a=p.parse_args()
    if a.v10_contract:
        from v10_local_policy import require_v10_cli_contract
        require_v10_cli_contract(a.v10_contract,actions=("read","run","write"),read_paths=(a.config,),write_paths=(a.target,))
    f=Path(a.config).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError("Config limit")
    result=create_document(a.target,json.loads(f.read_text(encoding="utf-8")));print(json.dumps(result,ensure_ascii=False,indent=2))
    if result["status"]=="BLOCKED":raise SystemExit(1)

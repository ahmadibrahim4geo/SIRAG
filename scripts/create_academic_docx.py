"""Generate a new Arabic academic DOCX from explicitly approved section content.
This is a document assembler, not a source verifier or scientific author."""
import argparse,json,math,zipfile,hashlib,tempfile,shutil
from pathlib import Path
from academic_docx import validate_profile,audit,AR,LAT,norm,P_ORDER,R_ORDER,T_ORDER,TR_ORDER,local
from docx_review import digest,safe_members,load_main,NS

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
    ids=[];outline=[]
    for row in expected:
        if not isinstance(row,dict) or set(row)!={"id","title","level"} or not isinstance(row["id"],str) or not row["id"] or row["id"] in ids or type(row["level"]) is not int or not 1<=row["level"]<=9 or row["level"]>(outline[-1]["level"]+1 if outline else 1):raise ValueError("Unique outline IDs and valid heading hierarchy required")
        ids.append(row["id"]);outline.append({"title":require_text(row["title"],"heading",500),"level":row["level"]})
    seen={}
    for row in sections:
        if not isinstance(row,dict) or row.get("id") not in ids or row["id"] in seen or row.get("status") not in ("COMPLETE","PARTIAL","MISSING") or not isinstance(row.get("blocks"),list):raise ValueError("Explicit section status and unique approved ID required")
        seen[row["id"]]=row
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
    labels={"table":"جدول","figure":"شكل","map":"خريطة","photo":"صورة","chart":"رسم بياني","plate":"لوحة","equation":"معادلة","appendix":"ملحق"}
    keys={"table":"Table","figure":"Figure","map":"Map","photo":"Photo","chart":"Chart","plate":"Plate","equation":"Equation","appendix":"Appendix"}
    list_types={"tables":"table","figures":"figure","maps":"map","photos":"photo","charts":"chart","plates":"plate","equations":"equation","appendices":"appendix"}
    targets={i:"heading" for i in ids}
    for row in sections:
        for b in row["blocks"]:
            if isinstance(b,dict) and (b.get("kind") in keys or b.get("kind")=="visual_placeholder") and "id" in b:
                ident=b["id"]
                if not isinstance(ident,str) or not ident or ident in targets:raise ValueError("Unique caption target ID required")
                targets[ident]="caption"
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
            if kind=="paragraph":
                require_text(b.get("text"),"paragraph")
                if b.get("direction") not in ("rtl","ltr"):raise ValueError("Explicit paragraph direction required")
            elif kind=="table":
                require_text(b.get("caption"),"table caption",500);require_text(b.get("source"),"table source",1000)
                rows=b.get("rows")
                if not isinstance(rows,list) or not 2<=len(rows)<=200 or not isinstance(rows[0],list) or not 1<=len(rows[0])<=12 or any(not isinstance(x,list) or len(x)!=len(rows[0]) or any(not isinstance(y,str) or len(y)>1000 for y in x) for x in rows):raise ValueError("Rectangular bounded table with header required")
                if type(b.get("rtl")) is not bool:raise ValueError("Explicit table direction required")
            elif kind in ("figure","map","photo","chart","plate"):
                require_text(b.get("caption"),"caption",500);require_text(b.get("source"),"asset source",1000)
                if b.get("asset_id") not in assets:raise ValueError("Image not approved")
                if not isinstance(b.get("width_cm"),(int,float)) or isinstance(b["width_cm"],bool) or not math.isfinite(b["width_cm"]) or not 1<=b["width_cm"]<=p["page_size_cm"][0]-p["page_margins_cm"]["left"]-p["page_margins_cm"]["right"]:raise ValueError("Image width outside page")
                if b.get("visual_tier") is not None and b.get("visual_tier") not in ("MEASURED","LICENSED_PHOTO","SCHEMATIC_DIAGRAM","AI_CONCEPTUAL_ILLUSTRATION"):raise ValueError("Unsupported visual_tier")
            elif kind=="visual_placeholder":
                require_text(b.get("caption"),"placeholder caption",500);require_text(b.get("source"),"placeholder source",1000)
                if b.get("visual_kind","map") not in ("figure","map","photo","chart","plate"):raise ValueError("Unsupported visual_placeholder visual_kind")
                if b.get("suggested_specs") is not None:require_text(b.get("suggested_specs"),"suggested_specs",2000)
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
    sec=d.sections[0];sec.page_width=Cm(p["page_size_cm"][0]);sec.page_height=Cm(p["page_size_cm"][1])
    for k,v in p["page_margins_cm"].items():setattr(sec,k+"_margin",Cm(v))
    def elem(parent,name,attrs):
        q=parent.find(qn("w:"+name))
        if q is None:
            q=OxmlElement("w:"+name)
            order={"pPr":P_ORDER,"rPr":R_ORDER,"tblPr":T_ORDER,"trPr":TR_ORDER}.get(local(parent),[])
            if name in order:
                rank=order.index(name)
                for i,ch in enumerate(parent):
                    if local(ch) in order and order.index(local(ch))>rank:parent.insert(i,q);break
                else:parent.append(q)
            else:parent.append(q)
        for k,v in attrs.items():q.set(qn("w:"+k),str(v))
        return q
    def run_style(run,size,bold=False):
        run.font.name=p["latin_font"];run.font.size=Pt(size)
        rp=run._r.get_or_add_rPr();rf=rp.get_or_add_rFonts();rf.set(qn("w:cs"),p["arabic_font"]);elem(rp,"szCs",{"val":round(size*2)})
        if bold:run.bold=True;elem(rp,"bCs",{"val":1})
        if AR.search(run.text) and not LAT.search(run.text):elem(rp,"rtl",{"val":1});elem(rp,"lang",{"bidi":p["locale"]})
    def para_style(q,direction,size,align=None,heading=False):
        fmt=q.paragraph_format;fmt.space_after=Pt(p["space_after_pt"]);fmt.line_spacing=p["line_spacing"];fmt.widow_control=True
        fmt.keep_with_next=heading;fmt.keep_together=heading
        q.alignment=align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY if direction=="rtl" and p["body_alignment"]=="both" and not heading else WD_ALIGN_PARAGRAPH.RIGHT if direction=="rtl" else WD_ALIGN_PARAGRAPH.LEFT
        pp=q._p.get_or_add_pPr();elem(pp,"bidi",{"val":int(direction=="rtl")})
        if direction=="rtl" and q.alignment==WD_ALIGN_PARAGRAPH.RIGHT:
            elem(pp,"jc",{"val":"start"})
        for run in q.runs:run_style(run,size,heading)
    def paragraph(s,dir="rtl",size=None,style=None,align=None):
        q=d.add_paragraph(s,style=style);para_style(q,dir,size or p["body_pt"],align);return q
    def field(q,instruction):
        for kind in ("begin","instruction","separate","end"):
            rr=q.add_run()._r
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
            elem(l,"lvlJc",{"val":"right"})
        first=n.find(qn("w:num"))
        if first is None:n.append(a)
        else:n.insert(n.index(first),a)
        num=OxmlElement("w:num");num.set(qn("w:numId"),str(nid));elem(num,"abstractNumId",{"val":aid});n.append(num)
        return nid
    heading_num_id=heading_numbering() if numbering.get("headings") else None
    doc_dir="ltr" if c.get("direction")=="ltr" or p["locale"].startswith("en") else "rtl"
    def caption(b,kind):
        rtl_chapter = chapter_captions and doc_dir=="rtl"
        label = (keys if doc_dir=="ltr" else labels)[kind]
        q=paragraph(label+(" " if rtl_chapter else " ("),dir=doc_dir,size=p["caption_pt"],align=WD_ALIGN_PARAGRAPH.CENTER)
        bid=begin_bookmark(q,b["id"]) if "id" in b else None
        if chapter_captions:
            if rtl_chapter:run_style(q.add_run("\u202a"),p["caption_pt"])
            field(q,"STYLEREF 1 \\s");q.add_run("-")
        field(q,"SEQ "+keys[kind]+" \\* ARABIC"+(" \\s 1" if chapter_captions else ""))
        if rtl_chapter:run_style(q.add_run("\u202c"),p["caption_pt"])
        if bid is not None:end_bookmark(q,bid)
        r=q.add_run((" — " if rtl_chapter else "): ")+b["caption"]);run_style(r,p["caption_pt"])
        q.paragraph_format.keep_with_next=True
        tier_notes={
            "AI_CONCEPTUAL_ILLUSTRATION":("Note: AI-generated conceptual illustration for explanation only — not measured data." if doc_dir=="ltr" else "ملاحظة: رسم توضيحي مفاهيمي مولَّد للشرح فقط — غير قياسي ولا يُعد دليلًا ميدانيًا."),
            "SCHEMATIC_DIAGRAM":("Note: Conceptual/schematic diagram — not measured geographic data." if doc_dir=="ltr" else "ملاحظة: مخطط منهجي/مفاهيمي توضيحي — ليس بيانات جغرافية مقيسة."),
            "LICENSED_PHOTO":("Visual classification: Licensed documentary photo (see source & license)." if doc_dir=="ltr" else "التصنيف البصري: صورة توثيقية مرخّصة (انظر المصدر والرخصة)."),
        }
        if kind!="table":
            src_line=("Source: " if doc_dir=="ltr" else "المصدر: ")+b["source"]
            if b.get("visual_tier") in tier_notes:
                src_line=src_line+" | "+tier_notes[b["visual_tier"]]
            paragraph(src_line,dir=doc_dir,size=p["caption_pt"],align=WD_ALIGN_PARAGRAPH.CENTER)
    def apply_page_number(section,fmt,start,hide_first=False):
        section.footer.is_linked_to_previous=False
        section.different_first_page_header_footer=hide_first
        pg=section._sectPr.find(qn("w:pgNumType"))
        if pg is None:
            pg=OxmlElement("w:pgNumType")
            section._sectPr.insert_element_before(pg,"w:cols","w:formProt","w:vAlign","w:noEndnote","w:titlePg","w:textDirection","w:bidi","w:rtlGutter","w:docGrid")
        pg.set(qn("w:fmt"),fmt);pg.set(qn("w:start"),str(start))
        q=section.footer.paragraphs[0];para_style(q,doc_dir,p["caption_pt"],WD_ALIGN_PARAGRAPH.CENTER);field(q,"PAGE")
    if show_title:
        q=d.add_paragraph(title,style="Title");para_style(q,doc_dir,p["heading_pts"][0],WD_ALIGN_PARAGRAPH.CENTER,True)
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
    if page_sections is not None and requested_lists:numbered_section(page_sections["preliminary_format"],1)
    for k in requested_lists:
        label_map={"contents":"Table of Contents","tables":"List of Tables","figures":"List of Figures","maps":"List of Maps","photos":"List of Photos","charts":"List of Charts","plates":"List of Plates","equations":"List of Equations","appendices":"List of Appendices"} if doc_dir=="ltr" else {"contents":"فهرس المحتويات","tables":"قائمة الجداول","figures":"قائمة الأشكال","maps":"قائمة الخرائط","photos":"قائمة الصور","charts":"قائمة الرسوم البيانية","plates":"قائمة اللوحات","equations":"قائمة المعادلات","appendices":"قائمة الملاحق"}
        label=label_map[k]
        paragraph(label,dir=doc_dir,size=p["heading_pts"][0],align=WD_ALIGN_PARAGRAPH.CENTER)
        q=paragraph("",dir=doc_dir,align=WD_ALIGN_PARAGRAPH.LEFT if doc_dir=="ltr" else WD_ALIGN_PARAGRAPH.RIGHT);field(q,'TOC \\o "1-9" \\h \\z \\u' if k=="contents" else 'TOC \\c "'+keys[list_types[k]]+'" \\h \\z')
    if page_sections is not None:numbered_section("decimal",page_sections["main_start"])
    elif requested_lists:d.add_page_break()
    if c.get("page_number_footer") is True and page_sections is None and continuous is None:
        q=sec.footer.paragraphs[0];para_style(q,doc_dir,p["caption_pt"],WD_ALIGN_PARAGRAPH.CENTER);field(q,"PAGE")
    for item in expected:
        row=seen.get(item["id"],{"status":"MISSING","blocks":[]});level=item["level"]
        q=d.add_heading(item["title"],level=level);para_style(q,doc_dir,p["heading_pts"][level-1],heading=True)
        if heading_num_id is not None:
            numpr=q._p.get_or_add_pPr().get_or_add_numPr()
            numpr.get_or_add_ilvl().val=level-1;numpr.get_or_add_numId().val=heading_num_id
        bid=begin_bookmark(q,item["id"],True);end_bookmark(q,bid)
        if row["status"]!="COMPLETE":
            message="This section is incomplete according to the coverage record." if doc_dir=="ltr" else "تنبيه: هذا القسم غير مكتمل وفق سجل التغطية المعتمد."
            paragraph(message,dir=doc_dir,size=p["caption_pt"])
        for b in row["blocks"]:
            kind=b["kind"]
            if kind=="paragraph":paragraph(b["text"],b["direction"])
            elif kind=="cross_reference":
                q=paragraph(b.get("prefix",""),b["direction"])
                instruction=("PAGEREF " if b["mode"]=="page" else "REF ")+bookmark_name(b["target"])+" \\h"
                if b["mode"]=="number" and targets[b["target"]]=="heading":instruction+=" \\n"
                field(q,instruction);run_style(q.add_run(b.get("suffix","")),p["body_pt"])
            elif kind=="table":
                caption(b,kind);table=d.add_table(rows=len(b["rows"]),cols=len(b["rows"][0]));table.style="Table Grid"
                if b["rtl"]:elem(table._tbl.tblPr,"bidiVisual",{"val":1})
                elem(table.rows[0]._tr.get_or_add_trPr(),"tblHeader",{"val":1})
                for i,rowvals in enumerate(b["rows"]):
                    for j,value in enumerate(rowvals):
                        cell=table.cell(i,j);cell.text=value;q=cell.paragraphs[0];para_style(q,"rtl" if AR.search(value) else "ltr",p["table_pt"])
                        if i==0:
                            for run in q.runs:run_style(run,p["table_pt"],True)
                paragraph(("Source: " if doc_dir=="ltr" else "المصدر: ")+b["source"],dir=doc_dir,size=p["caption_pt"],align=WD_ALIGN_PARAGRAPH.CENTER)
            elif kind=="equation":
                if b.get("omml") is True:
                    from lxml import etree as LET
                    M_NS="http://schemas.openxmlformats.org/officeDocument/2006/math"
                    q=d.add_paragraph();para_style(q,b["direction"],p["body_pt"],WD_ALIGN_PARAGRAPH.CENTER)
                    om_para=LET.Element(f"{{{M_NS}}}oMathPara",nsmap={"m":M_NS})
                    om=LET.SubElement(om_para,f"{{{M_NS}}}oMath")
                    mr=LET.SubElement(om,f"{{{M_NS}}}r")
                    mt=LET.SubElement(mr,f"{{{M_NS}}}t");mt.text=b["text"]
                    q._p.append(om_para)
                else:
                    paragraph(b["text"],b["direction"],align=WD_ALIGN_PARAGRAPH.CENTER)
                caption(b,kind)
            elif kind=="appendix":
                paragraph(b["text"],b["direction"]);caption(b,kind)
            elif kind=="visual_placeholder":
                vkind=b.get("visual_kind","map")
                box=d.add_table(rows=1,cols=1);box.style="Table Grid"
                if doc_dir=="rtl":elem(box._tbl.tblPr,"bidiVisual",{"val":1})
                cell=box.cell(0,0)
                tcPr=cell._tc.get_or_add_tcPr()
                shd=OxmlElement("w:shd");shd.set(qn("w:val"),"clear");shd.set(qn("w:color"),"auto");shd.set(qn("w:fill"),"F2F6FA");tcPr.append(shd)
                tcB=OxmlElement("w:tcBorders")
                for side in ("top","left","bottom","right"):
                    bd=OxmlElement("w:"+side);bd.set(qn("w:val"),"dashed");bd.set(qn("w:sz"),"12");bd.set(qn("w:space"),"0");bd.set(qn("w:color"),"5B7FA6");tcB.append(bd)
                tcPr.append(tcB)
                p0=cell.paragraphs[0]
                hdr="[Reserved Visual Placeholder — Insert by Researcher]" if doc_dir=="ltr" else "[موضع محجوز — يُدرج الباحث الخريطة/الشكل هنا لاحقًا]"
                p0.text=hdr;para_style(p0,doc_dir,p["caption_pt"],WD_ALIGN_PARAGRAPH.CENTER,True)
                p1=cell.add_paragraph((("Title: " if doc_dir=="ltr" else "العنوان المعتمد: ")+b["caption"]))
                para_style(p1,doc_dir,p["table_pt"],WD_ALIGN_PARAGRAPH.CENTER)
                if b.get("suggested_specs"):
                    p2=cell.add_paragraph((("Suggested specifications: " if doc_dir=="ltr" else "المواصفات المقترحة: ")+b["suggested_specs"]))
                    para_style(p2,doc_dir,p["table_pt"],WD_ALIGN_PARAGRAPH.CENTER)
                p3=cell.add_paragraph((("Planned source/citation: " if doc_dir=="ltr" else "التوثيق والمصدر المخطَّط: ")+b["source"]))
                para_style(p3,doc_dir,p["caption_pt"],WD_ALIGN_PARAGRAPH.CENTER)
                caption(b,vkind)
            else:
                q=paragraph("",dir=doc_dir,align=WD_ALIGN_PARAGRAPH.CENTER)
                q.paragraph_format.keep_with_next=True
                q.add_run().add_picture(str(assets[b["asset_id"]][0]),width=Cm(b["width_cm"]))
                caption(b,kind)
    if any(digest(path)!=sha for path,sha in assets.values()):raise RuntimeError("Asset changed")
    with tempfile.TemporaryDirectory(dir=t.parent) as tmp:
        staged=Path(tmp)/"output.docx";d.save(staged)
        check=audit(staged,outline)
        if not check["outline_comparison"]["matches_exactly"]:raise RuntimeError("Generated outline differs")
        with zipfile.ZipFile(staged) as z:
            safe_members(z)
            if z.testzip() is not None:raise RuntimeError("Invalid output package")
        with t.open("xb") as out,staged.open("rb") as src:shutil.copyfileobj(src,out)
    return {"status":"PARTIAL","document_type":c["document_type"],"output_sha256":digest(t),"coverage":coverage,"missing_or_partial":incomplete,"all_declared_sections_complete":not incomplete,"outline":check,"field_refresh":"REQUIRED_IN_WORD" if requested_lists or c.get("page_number_footer") is True or any(b.get("kind") in keys or b.get("kind")=="cross_reference" for row in sections for b in row["blocks"]) else "NOT_REQUESTED","native_rendering":"NOT_RUN","scientific_review":"NOT_RUN","limitations":"Assembled explicitly supplied content only; declarations and source IDs do not prove factual support. Actual fonts, page count, layout, lists and field results need Word/renderer verification."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("config");p.add_argument("target");p.add_argument("--v10-contract");a=p.parse_args()
    if a.v10_contract:
        from v10_local_policy import require_v10_cli_contract
        require_v10_cli_contract(a.v10_contract,actions=("read","run","write"),read_paths=(a.config,),write_paths=(a.target,))
    f=Path(a.config).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError("Config limit")
    result=create_document(a.target,json.loads(f.read_text(encoding="utf-8")));print(json.dumps(result,ensure_ascii=False,indent=2))
    if result["status"]=="BLOCKED":raise SystemExit(1)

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
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from PIL import Image
    t=Path(target)
    if t.suffix.lower()!=".docx" or t.exists() or t.is_symlink() or not t.parent.is_dir():raise ValueError("New DOCX path in existing authorized directory required")
    if not isinstance(c,dict) or c.get("creation_approved") is not True or c.get("content_approved") is not True:raise ValueError("Explicit creation and supplied-content approval required")
    if c.get("document_type") not in ("research-paper","thesis","scientific-report","research-proposal","standalone-chapter"):raise ValueError("Explicit document type required")
    p=c["profile"];validate_profile(p);title=require_text(c["title"],"title",500)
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
            elif kind in ("figure","map"):
                require_text(b.get("caption"),"caption",500);require_text(b.get("source"),"asset source",1000)
                if b.get("asset_id") not in assets:raise ValueError("Image not approved")
                if not isinstance(b.get("width_cm"),(int,float)) or isinstance(b["width_cm"],bool) or not math.isfinite(b["width_cm"]) or not 1<=b["width_cm"]<=p["page_size_cm"][0]-p["page_margins_cm"]["left"]-p["page_margins_cm"]["right"]:raise ValueError("Image width outside page")
            else:raise ValueError("Unsupported block; do not silently omit")
    incomplete=[x["id"] for x in coverage if x["declared_status"]!="COMPLETE"]
    if incomplete and c.get("allow_partial") is not True:return {"status":"BLOCKED","reason":"Approved outline incomplete; no file created","coverage":coverage,"missing_or_partial":incomplete}
    d=Document();sec=d.sections[0];sec.page_width=Cm(p["page_size_cm"][0]);sec.page_height=Cm(p["page_size_cm"][1])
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
    def caption(b,kind):
        labels={"table":"جدول","figure":"شكل","map":"خريطة"};keys={"table":"Table","figure":"Figure","map":"Map"}
        q=paragraph(labels[kind]+" (",size=p["caption_pt"],align=WD_ALIGN_PARAGRAPH.CENTER);field(q,"SEQ "+keys[kind]+" \\* ARABIC");r=q.add_run("): "+b["caption"]);run_style(r,p["caption_pt"])
        if kind!="table":paragraph("المصدر: "+b["source"],size=p["caption_pt"],align=WD_ALIGN_PARAGRAPH.CENTER)
    q=d.add_paragraph(title,style="Title");para_style(q,"rtl",p["heading_pts"][0],WD_ALIGN_PARAGRAPH.CENTER,True)
    if c.get("title_page") is True:d.add_page_break()
    requested_lists=c.get("lists",[])
    if not isinstance(requested_lists,list) or len(set(requested_lists))!=len(requested_lists) or any(x not in ("contents","tables","figures","maps") for x in requested_lists):raise ValueError("Explicit supported list names required")
    for k in requested_lists:
        label={"contents":"فهرس المحتويات","tables":"قائمة الجداول","figures":"قائمة الأشكال","maps":"قائمة الخرائط"}[k]
        paragraph(label,size=p["heading_pts"][0],align=WD_ALIGN_PARAGRAPH.CENTER)
        q=paragraph("",align=WD_ALIGN_PARAGRAPH.RIGHT);field(q,'TOC \\o "1-9" \\h \\z \\u' if k=="contents" else 'TOC \\c "'+{"tables":"Table","figures":"Figure","maps":"Map"}[k]+'" \\h \\z')
    if requested_lists:d.add_page_break()
    if c.get("page_number_footer") is True:
        q=sec.footer.paragraphs[0];para_style(q,"rtl",p["caption_pt"],WD_ALIGN_PARAGRAPH.CENTER);field(q,"PAGE")
    for item in expected:
        row=seen.get(item["id"],{"status":"MISSING","blocks":[]});level=item["level"]
        q=d.add_heading(item["title"],level=level);para_style(q,"rtl",p["heading_pts"][level-1],heading=True)
        if row["status"]!="COMPLETE":
            paragraph("تنبيه: هذا القسم غير مكتمل وفق سجل التغطية المعتمد.",size=p["caption_pt"])
        for b in row["blocks"]:
            kind=b["kind"]
            if kind=="paragraph":paragraph(b["text"],b["direction"])
            elif kind=="table":
                caption(b,kind);table=d.add_table(rows=len(b["rows"]),cols=len(b["rows"][0]));table.style="Table Grid"
                if b["rtl"]:elem(table._tbl.tblPr,"bidiVisual",{"val":1})
                elem(table.rows[0]._tr.get_or_add_trPr(),"tblHeader",{"val":1})
                for i,rowvals in enumerate(b["rows"]):
                    for j,value in enumerate(rowvals):
                        cell=table.cell(i,j);cell.text=value;q=cell.paragraphs[0];para_style(q,"rtl" if AR.search(value) else "ltr",p["table_pt"])
                        if i==0:
                            for run in q.runs:run_style(run,p["table_pt"],True)
                paragraph("المصدر: "+b["source"],size=p["caption_pt"],align=WD_ALIGN_PARAGRAPH.CENTER)
            else:
                q=paragraph("",align=WD_ALIGN_PARAGRAPH.CENTER);q.add_run().add_picture(str(assets[b["asset_id"]][0]),width=Cm(b["width_cm"]));caption(b,kind)
    if any(digest(path)!=sha for path,sha in assets.values()):raise RuntimeError("Asset changed")
    with tempfile.TemporaryDirectory(dir=t.parent) as tmp:
        staged=Path(tmp)/"output.docx";d.save(staged)
        check=audit(staged,outline)
        if not check["outline_comparison"]["matches_exactly"]:raise RuntimeError("Generated outline differs")
        with zipfile.ZipFile(staged) as z:
            safe_members(z)
            if z.testzip() is not None:raise RuntimeError("Invalid output package")
        with t.open("xb") as out,staged.open("rb") as src:shutil.copyfileobj(src,out)
    return {"status":"PARTIAL","document_type":c["document_type"],"output_sha256":digest(t),"coverage":coverage,"missing_or_partial":incomplete,"all_declared_sections_complete":not incomplete,"outline":check,"field_refresh":"REQUIRED_IN_WORD" if requested_lists or c.get("page_number_footer") is True else "NOT_REQUESTED","native_rendering":"NOT_RUN","scientific_review":"NOT_RUN","limitations":"Assembled explicitly supplied content only; declarations and source IDs do not prove factual support. Actual fonts, page count, layout, lists and field results need Word/renderer verification."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("config");p.add_argument("target");a=p.parse_args()
    f=Path(a.config).resolve(strict=True)
    if f.stat().st_size>20*1024*1024:raise ValueError("Config limit")
    result=create_document(a.target,json.loads(f.read_text(encoding="utf-8")));print(json.dumps(result,ensure_ascii=False,indent=2))
    if result["status"]=="BLOCKED":raise SystemExit(1)

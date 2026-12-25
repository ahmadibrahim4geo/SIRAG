"""Safe corrected-paragraph excerpts, not whole-document edits or Track Changes."""
import argparse
import difflib
import html
import json
import re
from pathlib import Path

TOKEN=re.compile(r"\s+|[\w\u064b-\u065f\u0670]+|[^\w\s]",re.UNICODE)
FACT=re.compile(r"https?://\S+|10\.\d{4,9}/\S+|\d+(?:[.,٫٬]\d+)*(?:[%٪])?")
LANGUAGE={"spelling","grammar","punctuation","style","paragraph","redundancy","padding","digression","diacritization"}
CATEGORY_STYLE={
    "spelling":("C00000","إملاء قطعي",False),
    "grammar":("1D4ED8","نحو وصرف",False),
    "punctuation":("4D7C0F","علامات الترقيم",False),
    "style":("0E7490","ركاكة وأسلوب",False),
    "paragraph":("0E7490","صياغة فقرة",False),
    "redundancy":("7C3AED","حشو وتكرار",True),
    "padding":("7C3AED","حشو يمكن حذفه",True),
    "digression":("7C3AED","استطراد غير وظيفي",True),
    "diacritization":("0B4D2C","تشكيل وضبط",False),
}

def spans(original,replacement):
    if not isinstance(original,str) or not isinstance(replacement,str):
        raise ValueError("Exact original and replacement strings required")
    a,b=TOKEN.findall(original),TOKEN.findall(replacement)
    out=[];deletions=[]
    for op,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if op in ("delete","replace"):deletions.append("".join(a[i:j]))
        if k!=l:out.append({"text":"".join(b[k:l]),"changed":op!="equal"})
    if "".join(x["text"] for x in out)!=replacement:raise RuntimeError("Lossy diff")
    return {"spans":out,"removed":deletions}

def prepare(rows):
    if not isinstance(rows,list) or not rows:raise ValueError("Selected paragraphs required")
    result=[];ids=set();orders=set()
    for row in rows:
        if row.get("category") not in LANGUAGE or not isinstance(row.get("id"),str) or not row["id"] or row["id"] in ids:raise ValueError("Unique reviewed language issues required")
        order=row.get("order")
        if type(order) is not int or order<0 or order in orders:raise ValueError("Unique source paragraph order required")
        ids.add(row["id"]);orders.add(order)
        a,b=row["original"],row["replacement"]
        if not isinstance(a,str) or not isinstance(b,str) or not b.strip():raise ValueError("Nonempty corrected paragraph required")
        if FACT.findall(a)!=FACT.findall(b):raise ValueError("Language-only edits cannot change factual tokens")
        if row.get("direction") not in ("rtl","ltr"):raise ValueError("Explicit paragraph direction required")
        if a==b:continue
        result.append({"id":row["id"],"category":row["category"],"order":order,"direction":row["direction"],**spans(a,b)})
    return sorted(result,key=lambda r:r["order"])

def as_html(rows,color_by_category=False):
    chunks=['<!doctype html><html><head><meta charset="utf-8"><title>Corrected paragraphs</title></head><body>']
    if color_by_category:
        seen_cats=[]
        for row in rows:
            c=row.get("category","style")
            if c not in seen_cats:seen_cats.append(c)
        legend=" | ".join(f'<span style="color:#{CATEGORY_STYLE[c][0]};font-weight:700">{CATEGORY_STYLE[c][1]}</span>' for c in seen_cats if c in CATEGORY_STYLE)
        if legend:chunks.append(f'<div dir="rtl" style="padding:8px 12px;margin-bottom:12px;border:1px solid #ccc;border-radius:6px">مفتاح الألوان: {legend}</div>')
    for row in rows:
        cat=row.get("category","style")
        hex_c,lbl,strike=CATEGORY_STYLE.get(cat,("C00000","",False)) if color_by_category else ("C00000","",False)
        chunks.append('<p dir="'+row["direction"]+'">')
        for part in row["spans"]:
            escaped=html.escape(part["text"])
            if not part["changed"]:
                chunks.append(escaped)
            elif color_by_category:
                style_css=f'color:#{hex_c}'+(";text-decoration:line-through" if strike else "")
                chunks.append(f'<span style="{style_css}" title="{html.escape(lbl)}">{escaped}</span>')
            else:
                chunks.append(f'<span style="color:#{hex_c}">{escaped}</span>')
        chunks.append('</p>')
    return "".join(chunks)+"</body></html>"

def as_docx(rows,target,color_by_category=False):
    from docx import Document
    from docx.shared import RGBColor
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    d=Document()
    if color_by_category:
        lp=d.add_paragraph()
        bidi=OxmlElement("w:bidi");bidi.set(qn("w:val"),"1");lp._p.get_or_add_pPr().append(bidi)
        lr=lp.add_run("[مفتاح الألوان — SIRAG] ")
        lr.bold=True
        lr._r.get_or_add_rPr().append(OxmlElement("w:noProof"))
        lr._r.get_or_add_rPr().append(OxmlElement("w:rtl"))
        active_items=[(cat,spec) for cat,spec in CATEGORY_STYLE.items() if any(r.get("category")==cat for r in rows)]
        for idx_i,(_cat,(hex_c,lbl,strike)) in enumerate(active_items):
            if idx_i>0:
                sep=lp.add_run("  |  ")
                sep.font.color.rgb=RGBColor.from_string("94A3B8")
                sep._r.get_or_add_rPr().append(OxmlElement("w:noProof"))
            sq=lp.add_run("■ ")
            sq.font.color.rgb=RGBColor.from_string(hex_c)
            sq._r.get_or_add_rPr().append(OxmlElement("w:noProof"))
            cr=lp.add_run(lbl)
            cr.font.color.rgb=RGBColor.from_string(hex_c)
            if strike:cr.font.strike=True
            cr._r.get_or_add_rPr().append(OxmlElement("w:noProof"))
            cr._r.get_or_add_rPr().append(OxmlElement("w:rtl"))
    for row in rows:
        cat=row.get("category","style")
        hex_c,_,strike=CATEGORY_STYLE.get(cat,("C00000","",False)) if color_by_category else ("C00000","",False)
        p=d.add_paragraph()
        bidi=OxmlElement("w:bidi");bidi.set(qn("w:val"),"1" if row["direction"]=="rtl" else "0");p._p.get_or_add_pPr().append(bidi)
        for part in row["spans"]:
            r=p.add_run(part["text"])
            if part["changed"]:
                r.font.color.rgb=RGBColor.from_string(hex_c)
                if strike:r.font.strike=True
    with Path(target).open("xb") as f:d.save(f)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("selected_json");p.add_argument("target");p.add_argument("--v10-contract");p.add_argument("--color-by-category",action="store_true");a=p.parse_args()
    if a.v10_contract:
        from v10_local_policy import require_v10_cli_contract
        require_v10_cli_contract(a.v10_contract,actions=("read","run","write"),read_paths=(a.selected_json,),write_paths=(a.target,))
    rows=prepare(json.loads(Path(a.selected_json).read_text(encoding="utf-8")))
    t=Path(a.target)
    if t.suffix.lower()==".docx":as_docx(rows,t,color_by_category=a.color_by_category)
    elif t.suffix.lower() in (".html",".json"):
        with t.open("x",encoding="utf-8") as f:
            f.write(as_html(rows,color_by_category=a.color_by_category) if t.suffix.lower()==".html" else json.dumps(rows,ensure_ascii=False,indent=2))
    else:raise ValueError("Use DOCX, HTML or JSON output")
if __name__=="__main__":main()

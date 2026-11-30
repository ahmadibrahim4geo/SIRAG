"""CI-only real renderer smoke test with synthetic public sample, no user documents.
LibreOffice is not Microsoft Word; visual human acceptance remains separate."""
import argparse,json,shutil,subprocess,tempfile,sys
from pathlib import Path
from create_academic_docx import create_document
from research_io import digest

ROOT=Path(__file__).resolve().parents[1]
def run(target):
    import pymupdf
    t=Path(target)
    if t.exists():raise ValueError("New output directory required")
    lo=shutil.which("libreoffice");fc=shutil.which("fc-match")
    if not lo or not fc:raise RuntimeError("LibreOffice and fontconfig required for this CI fixture")
    t.mkdir()
    c=json.loads((ROOT/"examples/academic-report-content.json").read_text(encoding="utf-8"))
    c["profile"]["arabic_font"]="Noto Naskh Arabic";c["profile"]["latin_font"]="Liberation Serif"
    fonts={}
    for name in (c["profile"]["arabic_font"],c["profile"]["latin_font"]):
        match=subprocess.run([fc,"-f","%{family}",name],check=True,capture_output=True,text=True,timeout=15).stdout.strip()
        if name.casefold() not in match.casefold():raise RuntimeError("Requested fixture font unavailable: "+name)
        fonts[name]=match
    docx=t/"arabic-academic-fixture.docx";report=create_document(docx,c)
    if not report.get("all_declared_sections_complete"):raise RuntimeError("Incomplete synthetic fixture")
    before=digest(docx)
    with tempfile.TemporaryDirectory() as d:
        profile=(Path(d)/"lo-profile").resolve().as_uri()
        subprocess.run([lo,"-env:UserInstallation="+profile,"--headless","--convert-to","pdf:writer_pdf_Export","--outdir",str(t.resolve()),str(docx.resolve())],check=True,capture_output=True,text=True,timeout=120)
    pdf=t/"arabic-academic-fixture.pdf"
    if not pdf.is_file() or not pdf.stat().st_size or digest(docx)!=before:raise RuntimeError("Missing PDF or changed source")
    pages=[];all_text=""
    with pymupdf.open(pdf) as doc:
        if not 2<=len(doc)<=12:raise RuntimeError("Unexpected fixture page count")
        for i,page in enumerate(doc):
            text=page.get_text();all_text+=text
            box=page.rect
            if abs(box.width-595.28)>3 or abs(box.height-841.89)>3:raise RuntimeError("Unexpected A4 dimensions")
            outside=0
            for block in page.get_text("blocks"):
                if block[6]==0 and (block[0]<-2 or block[1]<-2 or block[2]>box.width+2 or block[3]>box.height+2):outside+=1
            if outside:raise RuntimeError("Text outside page bounds")
            page.get_pixmap(matrix=pymupdf.Matrix(1.4,1.4),alpha=False).save(t/("page-%02d.png"%(i+1)))
            pages.append({"page":i+1,"width_pt":box.width,"height_pt":box.height,"text_chars":len(text),"out_of_page_text_blocks":outside})
    if not any("\u0600"<=x<="\u06ff" for x in all_text) or not all(x in all_text for x in ("10","20")):raise RuntimeError("Expected Arabic text or known table values absent in render")
    result={"status":"PASS_RENDER_SMOKE_ONLY","renderer":subprocess.run([lo,"--version"],check=True,capture_output=True,text=True,timeout=15).stdout.strip(),"font_matches":fonts,"docx_sha256":before,"pdf_sha256":digest(pdf),"pages":pages,"word_host_acceptance":"NOT_RUN","visual_human_review":"NOT_RUN","toc_field_results":"NOT_VERIFIED","limitations":"Actual LibreOffice PDF conversion, font availability, page dimensions, text bounds and selected extracted values checked. Not proof of correct shaping, reading order, TOC refresh, visual quality, or Microsoft Word fidelity."}
    (t/"render-evidence.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");print(json.dumps(result,ensure_ascii=False))
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("target");a=p.parse_args();run(a.target)
    from render_pagination_fixture import run as pagination_probe
    pagination=pagination_probe(Path(a.target)/"pagination")
    print(json.dumps(pagination,ensure_ascii=False))

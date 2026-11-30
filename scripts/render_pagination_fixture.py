"""Synthetic real LibreOffice pagination probes; report mismatches, never infer Word acceptance."""
import copy,json,shutil,subprocess,tempfile
from pathlib import Path
from create_academic_docx import create_document
from research_io import digest
from academic_index_validator import normalize
ROOT=Path(__file__).resolve().parents[1]

def run(target):
    import pymupdf
    out=Path(target);out.mkdir()
    lo=shutil.which("libreoffice")
    if not lo:raise RuntimeError("LibreOffice required")
    base=json.loads((ROOT/"examples/academic-report-content.json").read_text(encoding="utf-8"))
    base["profile"]["arabic_font"]="Noto Naskh Arabic";base["profile"]["latin_font"]="Liberation Serif"
    base["sections"][0]["blocks"].insert(0,{"kind":"paragraph","direction":"ltr","text":"SIRAGMAINANCHOR"})
    cases=[
      ("decimal-zero",{"continuous_pages":{"start":0,"cover":"visible"}}),
      ("decimal-one",{"continuous_pages":{"start":1,"cover":"visible"}}),
      ("hidden-counted",{"continuous_pages":{"start":1,"cover":"hidden_counted"}}),
      ("excluded-cover",{"continuous_pages":{"start":1,"cover":"excluded"}}),
      ("abjad",{"page_sections":{"preliminary_format":"arabicAbjad","main_start":1}}),
      ("arabic-alpha",{"page_sections":{"preliminary_format":"arabicAlpha","main_start":1}}),
      ("roman",{"page_sections":{"preliminary_format":"lowerRoman","main_start":1}}),
      ("latin-alpha",{"page_sections":{"preliminary_format":"lowerLetter","main_start":1}})
    ]
    results=[]
    for name,numbering in cases:
        c=copy.deepcopy(base);c["numbering"]=numbering
        docx=out/(name+".docx");pdf=out/(name+".pdf")
        create_document(docx,c);before=digest(docx)
        with tempfile.TemporaryDirectory() as d:
            profile=(Path(d)/"profile").resolve().as_uri()
            subprocess.run([lo,"-env:UserInstallation="+profile,"--headless","--convert-to","pdf:writer_pdf_Export","--outdir",str(out.resolve()),str(docx.resolve())],check=True,capture_output=True,text=True,timeout=90)
        if not pdf.is_file() or digest(docx)!=before:raise RuntimeError("Failed fixture conversion or source mutation")
        with pymupdf.open(pdf) as doc:
            markers=[i for i,p in enumerate(doc) if "SIRAGMAINANCHOR" in p.get_text()]
            if len(markers)!=1:raise RuntimeError("Expected unique main anchor")
            main=markers[0];pages=[];mismatches=[]
            for i,p in enumerate(doc):
                # Actual text from bottom center; no inference from PDF page labels.
                rect=pymupdf.Rect(p.rect.width*.2,p.rect.height-65,p.rect.width*.8,p.rect.height)
                observed=normalize(p.get_text(clip=rect))
                if "continuous_pages" in numbering:
                    spec=numbering["continuous_pages"];cover=spec["cover"]
                    expected="" if i==0 and cover!="visible" else str(spec["start"]+i-(1 if cover=="excluded" else 0))
                elif i==0:expected=""
                elif i>=main:expected=str(numbering["page_sections"]["main_start"]+i-main)
                else:
                    alphabet={"abjad":"أبجدﻫوزحطيكلمنسعفصقرشتثخذضظغ","arabic-alpha":"أبتثجحخدذرزسشصضطظعغفقكلمنهوي","roman":["i","ii","iii","iv","v","vi","vii","viii","ix","x"],"latin-alpha":"abcdefghijklmnopqrstuvwxyz"}[name]
                    expected=alphabet[i-1] if i<=len(alphabet) else None
                match=expected is not None and observed==expected
                pages.append({"physical_page":i+1,"expected":expected,"observed_footer_text":observed,"match":match})
                if not match:mismatches.append(i+1)
                p.get_pixmap(matrix=pymupdf.Matrix(1,1),alpha=False).save(out/(name+"-%02d.png"%(i+1)))
            results.append({"case":name,"policy":numbering,"main_physical_page":main+1,"pages":pages,"mismatches":mismatches,"status":"PASS_FOOTER_LABEL_PROBE_ONLY" if not mismatches else "PARTIAL_RENDER_MISMATCH","docx_sha256":before,"pdf_sha256":digest(pdf)})
    report={"renderer":subprocess.run([lo,"--version"],check=True,capture_output=True,text=True,timeout=15).stdout.strip(),"status":"PARTIAL" if any(x["mismatches"] for x in results) else "PASS_FOOTER_PROBES_ONLY","cases":results,"word_native":"NOT_RUN","toc_accuracy":"NOT_RUN","limitations":"Footer text extraction in synthetic LibreOffice PDFs only; visual review, Arabic letter variations and actual index links require independent evidence."}
    (out/"pagination-evidence.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return report

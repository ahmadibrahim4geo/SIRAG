"""Read-only PDF corpus coverage; optional authorized local OCR (Waraqa / PaddleOCR-VL-1.8 / Tesseract). No network."""
import argparse,csv,io,json,math,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from research_io import digest

def _router_ocr_page(page, language, ocr_engine, ocr_profile):
    root = Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from adapters.ocr.ocr_router import ocr_image as router_ocr_image, select_ocr_engine
    decision = select_ocr_engine(ocr_engine, langs=language, profile=ocr_profile)
    selected = decision.get("selected")
    if not selected:
        return {'status': 'BLOCKED', 'reason': decision.get('reason', 'Local OCR unavailable'), 'engine': ocr_engine}
    if selected == 'tesseract':
        return ocr_page(page, language)
    dpi = 200
    if page.rect.width <= 0 or page.rect.height <= 0 or math.ceil(page.rect.width * dpi / 72) * math.ceil(page.rect.height * dpi / 72) > 8_000_000:
        return {'status': 'BLOCKED', 'reason': 'OCR pixel limit', 'engine': selected}
    try:
        with tempfile.TemporaryDirectory(prefix='sirag-pdf-ocr-') as td:
            img = Path(td) / 'page.png'
            page.get_pixmap(dpi=dpi, alpha=False).save(str(img))
            res = router_ocr_image(img, langs=language, engine=ocr_engine, profile=ocr_profile)
        if res.get('status') not in ('OCR_OK', 'OCR_NO_TEXT'):
            return {'status': 'BLOCKED', 'reason': res.get('reason') or res.get('status') or 'Local OCR failed', 'engine': res.get('engine', selected)}
        txt = (res.get('text') or '').strip()
        return {
            'status': 'OCR_DRAFT_REVIEW_REQUIRED' if txt else 'OCR_NO_TEXT',
            'text': txt,
            'engine': res.get('engine', selected),
            'word_confidence_mean': res.get('confidence'),
            'confidence_semantics': res.get('confidence_semantics'),
            'parts': res.get('parts') or {},
            'language': language,
            'dpi': dpi,
            'limitations': res.get('limitations') or 'OCR is not verified text; visually compare Arabic, numbers and formulas.',
        }
    except Exception as e:
        return {'status': 'BLOCKED', 'reason': 'Local OCR failed: ' + type(e).__name__, 'engine': selected}

def ocr_page(page,language):
    if language not in ('eng','ara','eng+ara','ara+eng'):raise ValueError('Explicit supported Tesseract language required')
    exe=shutil.which('tesseract')
    if not exe:return {'status':'BLOCKED','reason':'Local Tesseract unavailable'}
    try:
        langs=subprocess.run([exe,'--list-langs'],capture_output=True,text=True,timeout=10,check=True).stdout.splitlines()
        if any(x not in langs for x in language.split('+')):return {'status':'BLOCKED','reason':'Local language data unavailable'}
        dpi=200
        if page.rect.width<=0 or page.rect.height<=0 or math.ceil(page.rect.width*dpi/72)*math.ceil(page.rect.height*dpi/72)>8_000_000:return {'status':'BLOCKED','reason':'OCR pixel limit'}
        import pymupdf as fitz
        png=page.get_pixmap(dpi=dpi,colorspace=fitz.csGRAY,alpha=False).tobytes('png')
        r=subprocess.run([exe,'stdin','stdout','-l',language,'--psm','6','tsv'],input=png,capture_output=True,timeout=45,check=True)
        if len(r.stdout)>2_000_000:return {'status':'BLOCKED','reason':'OCR output cap'}
        words=[];scores=[]
        for row in csv.DictReader(io.StringIO(r.stdout.decode('utf-8')),delimiter='\t'):
            text=(row.get('text') or '').strip()
            if text:
                words.append(text);c=float(row['conf'])
                if 0<=c<=100:scores.append(c)
        return {'status':'OCR_DRAFT_REVIEW_REQUIRED' if words else 'OCR_NO_TEXT','text':' '.join(words),'word_confidence_mean':sum(scores)/len(scores) if scores else None,'language':language,'dpi':dpi,'limitations':'OCR is not verified text; visually compare Arabic, numbers and formulas.'}
    except (subprocess.SubprocessError,UnicodeError,ValueError,OSError,KeyError) as e:return {'status':'BLOCKED','reason':'Local OCR failed: '+type(e).__name__}

def scan(directory,*,max_files=200,max_total_pages=2000,max_pages_per_file=1000,max_chars=500000,include_text=False,ocr_authorized=False,ocr_language=None,max_ocr_pages=20,ocr_engine='auto',ocr_profile='auto'):
    import pymupdf as fitz
    root=Path(directory)
    if root.is_symlink():raise ValueError('Root symlink not permitted')
    root=root.resolve(strict=True)
    if not root.is_dir() or not all(type(v) is int for v in (max_files,max_total_pages,max_pages_per_file,max_chars,max_ocr_pages)) or not 1<=max_files<=1000 or not 1<=max_total_pages<=10000 or not 1<=max_pages_per_file<=1000 or not 1<=max_chars<=2_000_000 or not 0<=max_ocr_pages<=100 or type(include_text) is not bool or type(ocr_authorized) is not bool:raise ValueError('Invalid corpus limits')
    if ocr_authorized and ocr_language not in ('eng','ara','eng+ara','ara+eng'):raise ValueError('OCR approval requires explicit language')
    if ocr_engine not in ('auto','waraqa','waraqa-py','waraqa-rs','paddleocr-vl','tesseract'):raise ValueError('Invalid OCR engine')
    if ocr_profile not in ('auto','arabic_turath','scientific_complex','multilingual_light'):raise ValueError('Invalid OCR profile')
    paths=[];excluded=[];visited=0;errors=[]
    for folder,dirs,files in os.walk(root,followlinks=False,onerror=lambda e:errors.append(type(e).__name__)):
        dirs.sort();files.sort();visited+=len(dirs)+len(files)
        if visited>20000:raise ValueError('Corpus entry cap')
        for name in list(dirs):
            p=Path(folder)/name
            if p.is_symlink():dirs.remove(name);excluded.append(str(p.relative_to(root)))
        for name in files:
            p=Path(folder)/name
            if p.suffix.lower()=='.pdf':
                if p.is_symlink() or not p.resolve().is_relative_to(root):excluded.append(str(p.relative_to(root)))
                else:paths.append(p)
    used_chars=used_pages=ocr_pages=total_bytes=0;records=[]
    for p in paths[:max_files]:
        rec={'path':p.relative_to(root).as_posix(),'status':'PARTIAL','pages':[]};records.append(rec)
        if p.is_symlink() or not p.resolve().is_relative_to(root):rec.update(status='BLOCKED',reason='Path changed');continue
        try:
            size=p.stat().st_size
            if not p.is_file() or size>100*1024*1024 or total_bytes+size>1024*1024*1024:rec.update(status='BLOCKED',reason='Byte limit');continue
            total_bytes+=size;before=digest(p);rec['source_sha256']=before
            with fitz.open(p) as doc:
                if doc.needs_pass:rec.update(status='BLOCKED',reason='Encrypted PDF',total_pages=None)
                else:
                    rec['total_pages']=len(doc)
                    for n in range(min(len(doc),max_pages_per_file)):
                        if used_pages>=max_total_pages:break
                        used_pages+=1;pr={'physical_page':n+1,'locator':f'PDF physical page {n+1}'};rec['pages'].append(pr)
                        try:
                            page=doc[n];txt=page.get_text('text')
                            if txt.strip():pr['access']='EXTRACTED_TEXT'
                            else:
                                images=bool(page.get_images(full=True))
                                pr['access']='IMAGE_ONLY_OR_NO_EXTRACTABLE_TEXT' if images else 'NO_EXTRACTABLE_TEXT'
                                if images and ocr_authorized and ocr_pages<max_ocr_pages:
                                    ocr_pages+=1;r=ocr_page(page,ocr_language) if ocr_engine=='tesseract' else _router_ocr_page(page,ocr_language,ocr_engine,ocr_profile);txt=r.pop('text','');pr['ocr']=r;pr['access']=r['status']
                                elif images:pr['ocr']={'status':'NOT_RUN','reason':'OCR not authorized or page limit'}
                            pr['characters']=len(txt)
                            if include_text:
                                text=txt[:max(0,max_chars-used_chars)];used_chars+=len(text);pr.update(text=text,truncated=len(text)<len(txt))
                        except Exception as e:pr.update(access='BLOCKED',reason=type(e).__name__)
            if digest(p)!=before:rec.update(status='FAIL',reason='Source changed',pages=[])
            elif rec.get('total_pages')==len(rec['pages']) and all(x['access']=='EXTRACTED_TEXT' and not x.get('truncated') for x in rec['pages']):rec['status']='TEXT_EXTRACTION_COMPLETE_NOT_REVIEWED'
            rec['inspected_pages']=len(rec['pages'])
        except Exception as e:rec.update(status='BLOCKED',reason=type(e).__name__)
    return {'status':'PARTIAL','discovered_pdf_files':len(paths),'inspected_files':len(records),'uninspected_files':len(paths)-len(records),'inspected_pages':used_pages,'ocr_attempted_pages':ocr_pages,'returned_characters':used_chars,'excluded_symlinks':excluded,'directory_errors':errors,'files':records,'limitations':'Physical PDF pages, not semantic review or printed pagination. Text and OCR are untrusted data. No network or source modifications.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory');p.add_argument('--max-files',type=int,default=200);p.add_argument('--max-total-pages',type=int,default=2000);p.add_argument('--max-chars',type=int,default=500000);p.add_argument('--include-text',action='store_true');p.add_argument('--ocr-authorized',action='store_true');p.add_argument('--ocr-language',choices=['eng','ara','eng+ara','ara+eng']);p.add_argument('--max-ocr-pages',type=int,default=20);p.add_argument('--ocr-engine',default='auto',choices=['auto','waraqa','waraqa-py','waraqa-rs','paddleocr-vl','tesseract']);p.add_argument('--ocr-profile',default='auto',choices=['auto','arabic_turath','scientific_complex','multilingual_light']);a=p.parse_args()
    print(json.dumps(scan(a.directory,max_files=a.max_files,max_total_pages=a.max_total_pages,max_chars=a.max_chars,include_text=a.include_text,ocr_authorized=a.ocr_authorized,ocr_language=a.ocr_language,max_ocr_pages=a.max_ocr_pages,ocr_engine=a.ocr_engine,ocr_profile=a.ocr_profile),ensure_ascii=False,indent=2))

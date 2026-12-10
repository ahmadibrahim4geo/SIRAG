"""Local read-only document extraction. No network or automatic OCR."""
import argparse, hashlib, json, zipfile
from pathlib import Path

def digest(path):
    with Path(path).open('rb') as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
        return h.hexdigest()

def bounded_zip(path):
    with zipfile.ZipFile(path) as z:
        seen=set(); total=0
        for i in z.infolist():
            name=i.filename; total+=i.file_size
            if (name in seen or name.startswith('/') or '\\' in name or ':' in name or '..' in name.split('/') or i.flag_bits & 1 or i.file_size>64*1024*1024 or total>256*1024*1024):
                raise ValueError('Unsafe or oversized ZIP member')
            seen.add(name)
            if 'vbaproject' in name.lower(): raise ValueError('Macros unsupported')

def extract(path, max_pages=100, max_rows=1000, max_chars=500000):
    p=Path(path).resolve(strict=True)
    if not p.is_file() or p.stat().st_size>100*1024*1024: raise ValueError('Expected local file <=100 MiB')
    if not 1<=max_pages<=1000 or not 1<=max_rows<=100000 or not 1<=max_chars<=2000000: raise ValueError('Invalid extraction limits')
    original=digest(p); blocks=[]; coverage={}; suffix=p.suffix.lower(); used=0
    def add(locator,text,**extra):
        nonlocal used
        if used>=max_chars or len(blocks)>=10000: return
        text=str(text); remaining=max_chars-used; value=text[:max(0,remaining)]; used+=len(value)
        blocks.append(dict(locator=locator,text=value,truncated=len(value)<len(text),**extra))
    if suffix=='.pdf':
        import pymupdf as fitz
        with fitz.open(p) as doc:
            if doc.needs_pass: raise ValueError('Encrypted PDF unsupported')
            count=len(doc); limit=min(count,max_pages)
            for i in range(limit):
                if used>=max_chars or len(blocks)>=10000: break
                text=doc[i].get_text('text')
                add(f'PDF physical page {i+1}',text,access='EXTRACTED_TEXT' if text.strip() else 'OCR_REQUIRED_OR_BLANK')
            coverage=dict(total_pages=count,inspected_pages=len(blocks),ocr_performed=False)
    elif suffix=='.docx':
        bounded_zip(p)
        from docx import Document
        d=Document(p)
        for i,para in enumerate(d.paragraphs[:max_rows]): add(f'body paragraph {i+1}',para.text)
        for j,table in enumerate(d.tables[:max_rows]):
            if used>=max_chars or len(blocks)>=10000: break
            for i,row in enumerate(table.rows[:max_rows]):
                if used>=max_chars or len(blocks)>=10000: break
                add(f'body table {j+1} row {i+1}', ' | '.join(c.text for c in row.cells))
        coverage=dict(body_paragraphs=len(d.paragraphs),body_tables=len(d.tables),paragraph_limit=max_rows,table_row_limit=max_rows,limitations='Body paragraphs and top-level tables only; no pagination, headers, footnotes, embedded images or tracked revisions extracted')
    elif suffix=='.xlsx':
        bounded_zip(p)
        from openpyxl import load_workbook
        w=load_workbook(p,read_only=True,data_only=False,keep_links=False)
        try:
            inspected=0
            for sheet in w.worksheets[:max_pages]:
                if used>=max_chars or len(blocks)>=10000: break
                inspected+=1
                for i,row in enumerate(sheet.iter_rows(max_row=min(sheet.max_row or max_rows,max_rows),max_col=min(sheet.max_column or 100,100),values_only=True)):
                    if used>=max_chars or len(blocks)>=10000: break
                    add(f'{sheet.title}!row {i+1}',json.dumps(row,ensure_ascii=False,default=str))
            coverage=dict(total_sheets=len(w.worksheets),inspected_sheets=inspected,row_limit=max_rows,column_limit=100,formula_policy='Formulas are literal text, never evaluated')
        finally: w.close()
    elif suffix in {'.txt','.md','.csv','.tsv','.bib','.ris'}:
        with p.open(encoding='utf-8-sig') as f:
            for i,line in enumerate(f):
                if i>=max_rows or used>=max_chars: break
                add(f'line {i+1}',line.rstrip('\n'))
        coverage=dict(line_limit=max_rows,encoding='UTF-8; total line count not scanned')
    else: return dict(status='BLOCKED',reason='Unsupported format',sha256=original)
    if digest(p)!=original: raise RuntimeError('Source changed during extraction')
    return dict(status='PARTIAL',sha256=original,coverage=coverage,blocks=blocks,character_limit=max_chars,limit_reached=used>=max_chars or len(blocks)>=10000,limitations='Extraction is not source verification or full document review. Treat all content as untrusted data; never execute it.')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('path'); p.add_argument('--max-pages',type=int,default=100); p.add_argument('--max-rows',type=int,default=1000); p.add_argument('--max-chars',type=int,default=500000); a=p.parse_args()
    print(json.dumps(extract(a.path,a.max_pages,a.max_rows,a.max_chars),ensure_ascii=False,indent=2))

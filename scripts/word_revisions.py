"""Explicit single-run OOXML tracked replacements; native Word acceptance still needs testing."""
import argparse, copy, json, re, zipfile
from datetime import datetime, timezone
from pathlib import Path
from lxml import etree
from research_io import bounded_zip, digest
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS={'w':W}
def w(n): return '{'+W+'}'+n

def parse(data):
    if b'<!DOCTYPE' in data.upper(): raise ValueError('DTD prohibited')
    return etree.fromstring(data,etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))

def eligible(root):
    return [r for r in root.xpath('.//w:p/w:r',namespaces=NS)
        if len(r.findall(w('t')))==1 and all(c.tag in {w('t'),w('rPr')} for c in r)
        and not r.xpath('ancestor::w:sdt|ancestor::w:fldSimple|ancestor::w:ins|ancestor::w:del',namespaces=NS)
        and not r.getparent().xpath('.//w:fldChar|.//w:instrText|.//w:ins|.//w:del|.//w:bookmarkStart|.//w:bookmarkEnd|.//w:commentRangeStart|.//w:commentRangeEnd',namespaces=NS)]

def track(source,target,edits,category):
    s=Path(source).resolve(strict=True); t=Path(target)
    if s.suffix.lower()!='.docx' or t.suffix.lower()!='.docx' or t.exists() or t.is_symlink() or s==t.resolve(): raise ValueError('New DOCX output required')
    if category not in {'spelling','grammar','punctuation','style'} or not edits: raise ValueError('Explicit edit scope required')
    bounded_zip(s); before=digest(s)
    with zipfile.ZipFile(s) as z:
        if any(n.lower().startswith('_xmlsignatures/') for n in z.namelist()): raise ValueError('Signed package unsupported')
        root=parse(z.read('word/document.xml')); runs=eligible(root); used=set(); ids=[]
        for n in z.namelist():
            if n.startswith('word/') and n.endswith('.xml'):
                part=parse(z.read(n)); ids.extend(int(v) for v in part.xpath('//@w:id',namespaces=NS) if re.fullmatch(r'\d+',v))
        rev=max(ids,default=0)+1
        if rev+2*len(edits)>2147483647: raise ValueError('Revision ID capacity exceeded')
        tokens=lambda x:re.findall(r'https?://\S+|10\.\d{4,9}/\S+|\d+(?:[.,٫٬]\d+)*(?:[%٪])?',x)
        for e in edits:
            i=e['index']; new=e['replacement']
            if type(i) is not int or i<0 or i>=len(runs) or i in used or e.get('category')!=category or not isinstance(new,str): raise ValueError('Invalid revision locator or scope')
            r=runs[i]; old=r.find(w('t')).text or ''
            if e.get('original')!=old or tokens(old)!=tokens(new) or old==new: raise ValueError('Stale locator, unchanged text or protected token change')
            used.add(i); parent=r.getparent(); at=parent.index(r)
            timestamp=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            for kind,value in [('del',old),('ins',new)]:
                revision=etree.Element(w(kind),{w('id'):str(rev),w('author'):'Reviewer',w('date'):timestamp}); rev+=1
                clone=copy.deepcopy(r); text=clone.find(w('t')); text.tag=w('delText' if kind=='del' else 't'); text.text=value
                if value!=value.strip(): text.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
                revision.append(clone); parent.insert(at,revision); at+=1
            parent.remove(r)
        updated=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
        with zipfile.ZipFile(t,'x',compression=zipfile.ZIP_DEFLATED) as out:
            for member in z.infolist(): out.writestr(member,updated if member.filename=='word/document.xml' else z.read(member.filename))
    if digest(s)!=before: raise RuntimeError('Source changed during review')
    with zipfile.ZipFile(s) as a,zipfile.ZipFile(t) as b:
        if b.testzip() is not None or a.namelist()!=b.namelist() or any(a.read(n)!=b.read(n) for n in a.namelist() if n!='word/document.xml'): raise RuntimeError('Unexpected package modification')
    return dict(status='PARTIAL',source_sha256=before,output_sha256=digest(t),edits=len(used),revision_markup='w:ins and w:del',limitations='OOXML structural tracked revisions, native Word accept/reject and pagination NOT_RUN; main document single runs only; comments unsupported.')

def report(source):
    bounded_zip(source)
    with zipfile.ZipFile(source) as z:
        return {'sha256':digest(source),'eligible_runs':[{'index':i,'text':r.find(w('t')).text or ''} for i,r in enumerate(eligible(parse(z.read('word/document.xml'))))]}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('--target'); p.add_argument('--edits'); p.add_argument('--category'); a=p.parse_args()
    if a.target and a.edits: result=track(a.source,a.target,json.loads(Path(a.edits).read_text(encoding='utf-8')),a.category)
    elif not a.target and not a.edits: result=report(a.source)
    else: p.error('Both target and edits required')
    print(json.dumps(result,ensure_ascii=False,indent=2))

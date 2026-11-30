"""Scoped review modes for ordinary DOCX single-run text. No overwrite or macros."""
import argparse, copy, hashlib, json, re, zipfile
from pathlib import Path
from lxml import etree as E
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R='http://schemas.openxmlformats.org/package/2006/relationships'
C='http://schemas.openxmlformats.org/package/2006/content-types'
NS={'w':W}
def w(n): return '{'+W+'}'+n
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def parse(data):
    if b'<!DOCTYPE' in data.upper(): raise ValueError('DTD forbidden')
    return E.fromstring(data,E.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
def encode(node): return E.tostring(node,encoding='UTF-8',xml_declaration=True,standalone=True)
def check(z):
    seen=set(); total=0
    for i in z.infolist():
        n=i.filename; total+=i.file_size
        if n in seen or n.startswith('/') or '\\' in n or ':' in n or '..' in n.split('/') or i.flag_bits&1 or i.file_size>64*1024*1024 or total>256*1024*1024 or 'vbaproject' in n.lower() or n.lower().startswith('_xmlsignatures/'):
            raise ValueError('Unsafe, signed, macro-enabled, encrypted or oversized package')
        seen.add(n)
    if not {'word/document.xml','[Content_Types].xml','word/_rels/document.xml.rels'}<=seen: raise ValueError('Unsupported DOCX structure')
def eligible(root):
    return [r for r in root.xpath('.//w:p/w:r',namespaces=NS) if len(r.findall(w('t')))==1 and all(c.tag in {w('rPr'),w('t')} for c in r) and not r.xpath('ancestor::w:sdt|ancestor::w:fldSimple|ancestor::w:ins|ancestor::w:del',namespaces=NS) and not r.getparent().xpath('.//w:fldChar|.//w:instrText|.//w:ins|.//w:del|.//w:commentRangeStart|.//w:commentRangeEnd|.//w:bookmarkStart|.//w:bookmarkEnd',namespaces=NS)]
def report(source):
    with zipfile.ZipFile(source) as z:
        check(z); runs=eligible(parse(z.read('word/document.xml')))
        return {'source_sha256':sha(source),'eligible_runs':[{'index':i,'text':r.find(w('t')).text or ''} for i,r in enumerate(runs)],'coverage':'Main document eligible single runs only'}
def set_property(run,name,value,successors=()):
    p=run.find(w('rPr'))
    if p is None: p=E.Element(w('rPr'));run.insert(0,p)
    node=p.find(w(name))
    if node is None:
        node=E.Element(w(name)); before=next((i for i,c in enumerate(p) if c.tag in {w(x) for x in successors}),len(p)); p.insert(before,node)
    node.attrib.clear(); node.set(w('val'),value)
def review(source,target,edits,category,mode):
    s=Path(source).resolve(strict=True); t=Path(target)
    if s.suffix.lower()!='.docx' or t.suffix.lower()!='.docx' or t.exists() or t.is_symlink() or t.resolve()==s: raise ValueError('New DOCX target required')
    if mode not in {'highlight','red','red-underline','comments','clean'} or category not in {'spelling','grammar','punctuation','style'} or not edits: raise ValueError('Explicit mode, scope and edits required')
    before=sha(s); changed={}; used=set()
    with zipfile.ZipFile(s) as z:
        check(z); root=parse(z.read('word/document.xml')); runs=eligible(root)
        tokens=lambda text:re.findall(r'https?://\S+|10\.\d{4,9}/\S+|\d+(?:[.,٫٬]\d+)*(?:[%٪])?',text)
        comments=None
        if mode=='comments':
            # Only classic comments are supported. Preserve existing comments and reject newer comment extensions.
            if any(re.search(r'word/comments(?:Extended|Extensible|Ids)|word/people',n,re.I) for n in z.namelist()): raise ValueError('Modern comment extensions unsupported')
            rels=parse(z.read('word/_rels/document.xml.rels')); types=parse(z.read('[Content_Types].xml'))
            rel_type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments'
            rel=[x for x in rels if x.get('Type')==rel_type]
            if rel:
                if len(rel)!=1 or rel[0].get('Target')!='comments.xml' or rel[0].get('TargetMode')=='External' or 'word/comments.xml' not in z.namelist(): raise ValueError('Unsupported comments relationship')
                comments=parse(z.read('word/comments.xml'))
            else:
                if 'word/comments.xml' in z.namelist() or any(x.get('PartName')=='/word/comments.xml' for x in types): raise ValueError('Orphan comment part')
                comments=E.Element(w('comments'),nsmap=NS)
                ids={x.get('Id') for x in rels}; n=1
                while 'rId'+str(n) in ids:n+=1
                E.SubElement(rels,'{'+R+'}Relationship',Id='rId'+str(n),Type=rel_type,Target='comments.xml')
                E.SubElement(types,'{'+C+'}Override',PartName='/word/comments.xml',ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml')
                changed['word/_rels/document.xml.rels']=encode(rels); changed['[Content_Types].xml']=encode(types)
            ids=[int(x) for x in comments.xpath('//@w:id',namespaces=NS) if x.isdigit()]; cid=max(ids,default=-1)+1
        for e in edits:
            i=e.get('index'); new=e.get('replacement'); explanation=e.get('explanation','')
            if type(i) is not int or i<0 or i>=len(runs) or i in used or e.get('category')!=category or not isinstance(new,str): raise ValueError('Invalid edit scope or locator')
            run=runs[i]; text=run.find(w('t')); old=text.text or ''
            if e.get('original')!=old or tokens(old)!=tokens(new): raise ValueError('Stale locator or protected token change')
            used.add(i)
            if mode in {'clean','red','red-underline'}:
                text.text=new
                if new!=new.strip():text.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
            if mode=='highlight':set_property(run,'highlight','yellow',('u','effect','bdr','shd','fitText','vertAlign','rtl','cs','lang','eastAsianLayout','specVanish','oMath','rPrChange'))
            if mode in {'red','red-underline'}:set_property(run,'color','C00000',('spacing','w','kern','position','sz','szCs','highlight','u','effect','bdr','shd','fitText','vertAlign','rtl','cs','lang','eastAsianLayout','specVanish','oMath','rPrChange'))
            if mode=='red-underline':set_property(run,'u','single',('effect','bdr','shd','fitText','vertAlign','rtl','cs','lang','eastAsianLayout','specVanish','oMath','rPrChange'))
            if mode=='comments':
                if cid>2147483647:raise ValueError('Comment ID overflow')
                k={w('id'):str(cid)}; parent=run.getparent(); at=parent.index(run)
                parent.insert(at,E.Element(w('commentRangeStart'),k));parent.insert(at+2,E.Element(w('commentRangeEnd'),k)); ref=E.Element(w('r')); E.SubElement(ref,w('commentReference'),k);parent.insert(at+3,ref)
                comment=E.SubElement(comments,w('comment'),{**k,w('author'):'SIRAG',w('initials'):'S'}); p=E.SubElement(comment,w('p')); r=E.SubElement(p,w('r')); v=E.SubElement(r,w('t'));v.text='Suggested: '+new+(' | '+explanation if explanation else '');cid+=1
        changed['word/document.xml']=encode(root)
        if comments is not None: changed['word/comments.xml']=encode(comments)
        with zipfile.ZipFile(t,'x',compression=zipfile.ZIP_DEFLATED) as out:
            for member in z.infolist():out.writestr(member,changed[member.filename] if member.filename in changed else z.read(member.filename))
            for n,data in changed.items():
                if n not in z.namelist():out.writestr(n,data)
    if sha(s)!=before:raise RuntimeError('Original changed during review')
    with zipfile.ZipFile(s) as a,zipfile.ZipFile(t) as b:
        if b.testzip() is not None or set(b.namelist())!=set(a.namelist())|set(changed) or any(a.read(n)!=b.read(n) for n in a.namelist() if n not in changed):raise RuntimeError('Unexpected package modification')
    return {'status':'PARTIAL','mode':mode,'edits':len(used),'source_sha256':before,'output_sha256':sha(t),'changed_parts':sorted(changed),'limitations':'Whole eligible single-run scope; original unchanged. Classic comments only; native Word layout and UI not tested.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('--target');p.add_argument('--edits');p.add_argument('--category');p.add_argument('--mode',default='report-only');a=p.parse_args()
    if a.mode=='report-only':result=report(a.source)
    elif a.target and a.edits:result=review(a.source,a.target,json.loads(Path(a.edits).read_text(encoding='utf-8')),a.category,a.mode)
    else:p.error('New target and explicit edit list required')
    print(json.dumps(result,ensure_ascii=False,indent=2))

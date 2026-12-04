"""Offline conservative Arabic candidate detection and explicitly approved exact-span DOCX review.
No model download, normalization of source, or automatic grammar correction."""
import argparse,copy,json,re,zipfile,unicodedata,hashlib
from pathlib import Path
from docx_review import NS,tag,safe_members,load_main,digest
from academic_docx import R_ORDER,setprop,props
from lxml import etree
ROOT=Path(__file__).resolve().parents[1]
RULES=ROOT/'knowledge'/'terminology'/'arabic-proofreading-rules.json'
CATS={'spelling','grammar','punctuation','style','terminology'}
WORD=re.compile(r'[\u0621-\u063a\u0641-\u064a\u0671-\u06d3\u064b-\u065f\u0670]+')
PROTECT=re.compile(r'https?://\S+|10\.\d{4,9}/\S+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|«[^»]*»|﴿[^﴾]*﴾|“[^”]*”|"[^"\n]*"|`[^`\n]*`|\$\$[\s\S]*?\$\$|\$[^\n$]+\$|EPSG:\d+|CRS:[A-Za-z0-9:_-]+|\([^()]*\)|\[[^\[\]]*\]',re.UNICODE)
def read_rules():
    return json.loads(RULES.read_text(encoding='utf-8'))
def protect_ranges(text,extra,terms):
    out=[(m.start(),m.end()) for m in PROTECT.finditer(text)]
    if not isinstance(extra,list) or not isinstance(terms,list):raise ValueError('Explicit protected ranges and terms required')
    for a,b in extra:
        if type(a) is not int or type(b) is not int or not 0<=a<b<=len(text):raise ValueError('Invalid protected range')
        out.append((a,b))
    for term in terms:
        if not isinstance(term,str) or not term or len(term)>500:raise ValueError('Invalid protected term')
        out.extend((m.start(),m.end()) for m in re.finditer(re.escape(term),text))
    return out
def detect(text,categories,protected_ranges=None,protected_terms=None):
    if not isinstance(text,str) or len(text)>1_000_000 or not isinstance(categories,list) or not categories or any(x not in CATS for x in categories):raise ValueError('Bounded Arabic text and explicit categories required')
    protected=protect_ranges(text,protected_ranges or [],protected_terms or [])
    results=[]
    def add(start,end,replacement,category,rule,why,confidence,sources):
        if category not in categories or any(start<b and end>a for a,b in protected):return
        results.append({'start':start,'end':end,'original':text[start:end],'suggestion':replacement,'category':category,'rule_id':rule,'explanation':why,'confidence':confidence,'source_ids':sources,'action':'REVIEW_REQUIRED'})
    for rule in read_rules():
        if rule['category'] not in categories:continue
        pattern=r'(?<![\w\u064b-\u065f\u0670])'+re.escape(rule['original'])+r'(?![\w\u064b-\u065f\u0670])'
        for m in re.finditer(pattern,text):add(m.start(),m.end(),rule['replacement'],rule['category'],rule['id'],rule['explanation'],rule['confidence'],rule['source_ids'])
    # Context-sensitive rules are deliberately suggestions only.
    for m in re.finditer(r'(?<!\w)(?:يتراوح|تتراوح)\s+بين\s+[^\n،؛.]{1,45}?\s+إلى\s+[^\n،؛.]{1,45}',text):
        add(m.start(),m.end(),None,'grammar','range-between','راجع ازدواج تركيب بين ... إلى؛ قد يلائم بين ... و... مع حفظ القيم والوحدات','CONTEXT_REVIEW',['SIRAG-PLAN-7'])
    for m in re.finditer(r'(?<=[\u0621-\u064a]) +(?=[،؛؟])',text):
        add(m.start(),m.end(),'','punctuation','space-before-ar-punctuation','راجع المسافة قبل علامة الترقيم العربية','HIGH_CANDIDATE',['SIRAG-PLAN-7'])
    for m in re.finditer(r'(?<!\w)([\u0621-\u064a]{3,})\s+\1(?!\w)',text):
        add(m.start(),m.end(),None,'style','adjacent-repeat','تكرار متجاور محتمل؛ قد يكون مقصودًا، راجع السياق','CONTEXT_REVIEW',['SIRAG-PLAN-6'])
    results.sort(key=lambda x:(x['start'],x['end'],x['rule_id']))
    for x in results:x['issue_id']='AR-'+hashlib.sha256(json.dumps([x['rule_id'],x['start'],x['end'],x['original']],ensure_ascii=False).encode()).hexdigest()[:16]
    return {'status':'PARTIAL','issues':results,'category_counts':{k:sum(x['category']==k for x in results) for k in categories},'protected_range_count':len(protected),'auto_apply':False,'limitations':'Bounded rule candidates, not a comprehensive spellchecker or grammar analyzer. No automatic edits. Proper names, references, quotations, formulas and domain meaning need reviewer screening; no page numbers inferred.'}
def scan_docx(source,categories,protected_terms=None,skip_paragraph_indices=None):
    s=Path(source).resolve(strict=True)
    if s.suffix.lower()!='.docx':raise ValueError('DOCX only')
    before=digest(s)
    with zipfile.ZipFile(s) as z:
        safe_members(z);root=load_main(z)
        paragraphs=root.xpath('.//w:body//w:p',namespaces=NS);skip=set(skip_paragraph_indices or []);issues=[];covered=0;excluded=[]
        if any(type(i) is not int or not 0<=i<len(paragraphs) for i in skip):raise ValueError('Invalid skipped paragraph')
        for i,p in enumerate(paragraphs):
            # Do not edit through live citations, drawings, existing review markup,
            # fields, links, footnotes, content controls, or equations.
            if i in skip or p.xpath('ancestor::w:sdt|ancestor::w:ins|ancestor::w:del|.//w:fldChar|.//w:instrText|.//w:fldSimple|.//w:sdt|.//w:ins|.//w:del|.//w:hyperlink|.//w:drawing|.//w:object|.//w:commentRangeStart|.//w:commentRangeEnd|.//w:commentReference|.//w:bookmarkStart|.//w:bookmarkEnd|.//w:footnoteReference|.//w:endnoteReference|.//*[local-name()="oMath" or local-name()="oMathPara"]',namespaces=NS):
                excluded.append(i);continue
            runs=p.findall(tag('r'));nodes=[]
            if any(len(r.findall(tag('t')))!=1 or any(ch.tag not in (tag('rPr'),tag('t')) for ch in r) for r in runs) or any(ch.tag not in (tag('pPr'),tag('r')) for ch in p):
                excluded.append(i);continue
            for j,r in enumerate(runs):nodes.append((j,r.find(tag('t')).text or ''))
            text=''.join(v for _,v in nodes);covered+=1
            report=detect(text,categories,protected_terms=protected_terms or [])
            for x in report['issues']:
                pos=0;loc=None
                for j,v in nodes:
                    if pos<=x['start'] and x['end']<=pos+len(v):loc={'run_index':j,'run_start':x['start']-pos,'run_end':x['end']-pos};break
                    pos+=len(v)
                issues.append({**x,'issue_id':'P%d-%s'%(i,x['issue_id']),'paragraph_index':i,'locator':loc,'editable_single_run':loc is not None})
        parts=[n for n in z.namelist() if re.fullmatch(r'word/(?:header\d+|footer\d+|footnotes|endnotes|comments)\.xml',n)]
    if digest(s)!=before:raise RuntimeError('Source changed')
    return {'status':'PARTIAL','source_sha256':before,'paragraphs_total':len(paragraphs),'paragraphs_covered':covered,'paragraphs_excluded':excluded,'unreviewed_parts':parts,'issues':issues,'native_rendering':'NOT_RUN','limitations':'Main document ordinary paragraphs including table cells; cross-run candidates reported but not automatically editable. Excludes protected parts and manually skipped bibliography/quotations. No exhaustive language coverage.'}
def apply_docx(source,target,config):
    s=Path(source).resolve(strict=True);t=Path(target)
    if s.suffix.lower()!='.docx' or t.suffix.lower()!='.docx' or t.exists() or t.is_symlink() or t.resolve()==s:raise ValueError('New DOCX copy required')
    category=config.get('category');mode=config.get('mode')
    if config.get('edits_approved') is not True or category not in CATS or mode not in ('clean','red','red-underline','highlight') or config.get('source_sha256')!=digest(s):raise ValueError('Exact source and approved bounded category/mode required')
    report=scan_docx(s,[category],config.get('protected_terms'),config.get('skip_paragraph_indices'))
    before=report['source_sha256'];issues={x['issue_id']:x for x in report['issues']};selected=config.get('approved_issue_ids',[]);custom=config.get('approved_custom_edits',[])
    if not isinstance(selected,list) or not isinstance(custom,list) or not (selected or custom) or len(set(selected))!=len(selected) or len(custom)>1000 or selected and category not in ('spelling','punctuation'):raise ValueError('Unique reviewed candidates or explicit contextual edits required')
    chosen=[]
    for id in selected:
        x=issues.get(id)
        if not x or not x['editable_single_run'] or x['suggestion'] is None or x['confidence']!='HIGH_CANDIDATE':raise ValueError('Unsupported, stale or context-only issue')
        chosen.append(x)
    with zipfile.ZipFile(s) as z:
        safe_members(z);root=load_main(z);paragraphs=root.xpath('.//w:body//w:p',namespaces=NS)
        # Contextual edits are explicitly supplied by a reviewer, never inferred
        # from a grammar heuristic or dictionary misspelling.
        excluded=set(report['paragraphs_excluded'])
        for n,x in enumerate(custom):
            if not isinstance(x,dict) or set(x)!={'paragraph_index','start','end','original','replacement','category','rationale','meaning_reviewed'} or x['category']!=category or x['meaning_reviewed'] is not True or not isinstance(x['rationale'],str) or not x['rationale'].strip() or not isinstance(x['replacement'],str) or len(x['replacement'])>2000:raise ValueError('Explicit contextual review declaration required')
            i=x['paragraph_index'];a=x['start'];b=x['end']
            if type(i) is not int or not 0<=i<len(paragraphs) or i in excluded:raise ValueError('Protected or unavailable paragraph')
            runs=paragraphs[i].findall(tag('r'));vals=[q.find(tag('t')).text or '' for q in runs];txt=''.join(vals)
            if type(a) is not int or type(b) is not int or not 0<=a<b<=len(txt) or txt[a:b]!=x['original'] or any(a<hi and b>lo for lo,hi in protect_ranges(txt,[],config.get('protected_terms',[]))):raise ValueError('Stale or protected contextual span')
            pos=0;loc=None
            for j,v in enumerate(vals):
                if pos<=a and b<=pos+len(v):loc={'run_index':j,'run_start':a-pos,'run_end':b-pos};break
                pos+=len(v)
            if loc is None:raise ValueError('Cross-run contextual edit requires native review')
            chosen.append({'issue_id':'CUSTOM-'+str(n+1),'paragraph_index':i,'locator':loc,'original':x['original'],'suggestion':x['replacement']})
        if mode in ('red','red-underline') and any(x['suggestion']=='' for x in chosen):raise ValueError('Deletion has no red replacement; use highlight or clean mode')
        groups={}
        for x in chosen:groups.setdefault((x['paragraph_index'],x['locator']['run_index']),[]).append(x)
        original_runs={(i,j):paragraphs[i].findall(tag('r'))[j] for i,j in groups}
        for key,edits in groups.items():
            run=original_runs[key];old=run.find(tag('t')).text or '';parent=run.getparent();pos=parent.index(run);pieces=[];end=0
            for x in sorted(edits,key=lambda a:a['locator']['run_start']):
                a,b=x['locator']['run_start'],x['locator']['run_end']
                if a<end or old[a:b]!=x['original']:raise ValueError('Overlapping or stale edit')
                pieces.append((old[end:a],False));pieces.append((old[a:b] if mode=='highlight' else x['suggestion'],True));end=b
            pieces.append((old[end:],False));parent.remove(run)
            for value,changed in pieces:
                if not value:continue
                q=copy.deepcopy(run);node=q.find(tag('t'));node.text=value
                if value!=value.strip():node.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
                if changed and mode!='clean':
                    rp=props(q,'rPr')
                    if mode=='highlight':setprop(rp,'highlight',{'val':'yellow'},R_ORDER)
                    else:
                        color=setprop(rp,'color',{'val':'C00000'},R_ORDER)
                        for k in list(color.attrib):
                            if k!=tag('val'):del color.attrib[k]
                        if mode=='red-underline':setprop(rp,'u',{'val':'single'},R_ORDER)
                parent.insert(pos,q);pos+=1
        def fulltext(rt):return ''.join(rt.xpath('.//w:t/text()',namespaces=NS))
        expected=fulltext(load_main(z));actual=fulltext(root)
        token=lambda a:re.findall(r'https?://\S+|10\.\d{4,9}/\S+|[+\-−]?\d+(?:[.,٫٬]\d+)*(?:[%٪])?',a)
        if token(expected)!=token(actual) or mode=='highlight' and expected!=actual:raise RuntimeError('Protected text changed')
        data=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
        with zipfile.ZipFile(t,'x',compression=zipfile.ZIP_DEFLATED) as out:
            for item in z.infolist():out.writestr(item,data if item.filename=='word/document.xml' else z.read(item.filename))
    with zipfile.ZipFile(s) as a,zipfile.ZipFile(t) as b:
        if b.testzip() is not None or a.namelist()!=b.namelist() or any(a.read(n)!=b.read(n) for n in a.namelist() if n!='word/document.xml'):raise RuntimeError('Package integrity failure')
    if digest(s)!=before:raise RuntimeError('Source changed')
    return {'status':'PARTIAL','source_sha256':before,'output_sha256':digest(t),'applied_issue_ids':selected,'approved_custom_edit_count':len(custom),'mode':mode,'category':category,'native_rendering':'NOT_RUN','limitations':'Exact approved spans only; visual highlights are not Word Track Changes. Existing protected parts unchanged.'}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source');a.add_argument('--config',required=True);a.add_argument('--target');x=a.parse_args()
    c=json.loads(Path(x.config).read_text(encoding='utf-8'))
    result=apply_docx(x.source,x.target,c) if x.target else scan_docx(x.source,c['categories'],c.get('protected_terms'),c.get('skip_paragraph_indices'))
    print(json.dumps(result,ensure_ascii=False,indent=2))

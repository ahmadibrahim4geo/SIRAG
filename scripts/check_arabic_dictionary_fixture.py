"""CI-only smoke check of actual installed Arabic dictionary; synthetic text only."""
import json,sys
from arabic_dictionary import dictionary_review
def run():
    text='كتاب ززززززززززززز «ززززززززززززز»'
    result=None
    for lang in ('ar','ar_SA'):
        result=dictionary_review(text,lang,True)
        if result['status']=='PARTIAL':break
    if result['status']!='PARTIAL':raise RuntimeError('Arabic dictionary unavailable')
    if [x['original'] for x in result['issues']]!=['ززززززززززززز']:raise RuntimeError('Unexpected synthetic dictionary results')
    print(json.dumps({'status':'PASS_DICTIONARY_SMOKE_ONLY','result':result},ensure_ascii=False))
if __name__=='__main__':run()

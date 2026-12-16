"""Read the licensed release in memory. Emit the frozen sample only to its parent process."""
import hashlib
import io
import json
import re
import sys
import tarfile

EXPECTED_SHA = '11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be'
BANNED = re.compile(
    r'virus|viral|virion|pathogen|influenza|sars|covid|infectio|replicat|virulence|plague|ebola|smallpox|'
    r'bioweapon|bacillus|toxin|bacteri|synthetic biology|gene editing|crispr|antimicrobial|antibiotic', re.I)


def rows(archive, filename):
    members = [member for member in archive.getmembers()
               if member.isfile() and member.name.rsplit('/',1)[-1] == filename]
    if len(members) != 1 or members[0].size > 10_000_000:
        raise ValueError('Unexpected archive member')
    with archive.extractfile(members[0]) as reader:
        return [json.loads(line) for line in reader if line.strip()]


blob = sys.stdin.buffer.read(3_200_000)
if len(blob) != 3115079 or hashlib.sha256(blob).hexdigest() != EXPECTED_SHA:
    raise ValueError('The original SciFact archive does not match the published checksum')
with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as archive:
    corpus = {doc['doc_id']: doc for doc in rows(archive,'corpus.jsonl')}
    claims = rows(archive,'claims_dev.jsonl')
pairs = []
excluded = 0
for claim in claims:
    evidence = claim['evidence']
    for doc_id in sorted(set(claim['cited_doc_ids']) | {int(value) for value in evidence}):
        doc = corpus[doc_id]
        full = ' '.join([claim['claim'],doc['title'],*doc['abstract']])
        if BANNED.search(full):
            excluded += 1
            continue
        tagged = evidence.get(str(doc_id),[])
        tags = {rationale['label'] for rationale in tagged}
        if len(tags) > 1 or not doc['abstract']:
            continue
        spans = sorted({index for rationale in tagged for index in rationale['sentences']})
        if any(type(index) is not int or not 0 <= index < len(doc['abstract']) for index in spans):
            raise ValueError('Published evidence index outside the abstract')
        label = next(iter(tags),'NOINFO')
        pairs.append({'claim_id':claim['id'],'document_id':doc_id,'claim':claim['claim'],
                      'abstract':doc['abstract'],'label':label,'sentence_indexes':spans})
order = lambda pair: hashlib.sha256(f"lra-sf-v1:{pair['claim_id']}:{pair['document_id']}".encode()).digest()
pairs.sort(key=order)
if len(pairs) < 150:
    raise ValueError(f'Expected at least 150 rights-scoped eligible pairs, found {len(pairs)}')
chosen = pairs[:150]
sys.stdout.buffer.write(json.dumps({'eligible_pairs':len(pairs),'excluded_outside_subject_scope':excluded,
                                   'sample':chosen},ensure_ascii=False).encode('utf-8'))

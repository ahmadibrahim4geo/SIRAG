import {lookup} from 'node:dns/promises';
import {request} from 'node:https';
import {BlockList} from 'node:net';
import {authorize, digest, fingerprint, isHash, present, validateRemoteUrl} from './contracts.mjs';
import {normalizeDoi} from './records.mjs';

const MAX_PDF = 25_000_000;
const MAX_BATCH = 100_000_000;
const reserved = new BlockList();
for (const [address,prefix] of [['0.0.0.0',8],['10.0.0.0',8],['100.64.0.0',10],['127.0.0.0',8],['169.254.0.0',16],
  ['172.16.0.0',12],['192.0.0.0',24],['192.0.2.0',24],['192.168.0.0',16],['198.18.0.0',15],['198.51.100.0',24],
  ['203.0.113.0',24],['224.0.0.0',3]]) reserved.addSubnet(address,prefix);

function rightsUrl(value) {
  const checked = validateRemoteUrl(value);
  return checked.valid && !new URL(checked.url).hash;
}

export function sourceCopyPlan(jobs, sources, contract) {
  if (jobs == null) return [];
  if (!Array.isArray(jobs) || jobs.length > 20) throw Error('At most 20 explicit source-copy requests per package');
  const approved = Array.isArray(contract?.approved_downloads) ? new Set(contract.approved_downloads) : new Set();
  const byId = new Map(sources.map(source => [source.id,source]));
  const seen = new Set();
  return jobs.map(job => {
    const source = byId.get(job?.source_id);
    if (!source || seen.has(job.source_id)) throw Error('Each download must name a different cited source');
    seen.add(job.source_id);
    const url = validateRemoteUrl(job.url);
    const rights = job.rights && Object.fromEntries(['evidence_url','license','version','locator','rights_checked_by','public_access','save_allowed']
      .map(key=>[key,job.rights[key] ?? null]));
    const binding = {source_id:job.source_id,doi:normalizeDoi(source.doi),url:job.url,rights,expected_sha256:job.expected_sha256 ?? null};
    if (!url.valid || new URL(url.url).hash || !rightsUrl(rights?.evidence_url) || !present(rights?.license) ||
        !present(rights?.version) || !present(rights?.locator) || !present(rights?.rights_checked_by) ||
        rights?.public_access !== true || rights?.save_allowed !== true ||
        (job.expected_sha256 != null && !isHash(job.expected_sha256))) {
      return {source_id:job.source_id,status:'RIGHTS_OR_URL_UNVERIFIED'};
    }
    const approval_sha256 = fingerprint(binding);
    try { authorize(contract,'download','save_retrieved'); }
    catch { return {...binding,status:'AWAITING_DOWNLOAD_PERMISSION',approval_sha256}; }
    if (contract.query_contains_private_data !== false || !approved.has(approval_sha256)) {
      return {...binding,status:'AWAITING_EXACT_DOWNLOAD_APPROVAL',approval_sha256};
    }
    return {...binding,status:'AUTHORIZED_DOWNLOAD'};
  });
}

async function downloadPublicPdf(value, limit) {
  const url = new URL(value);
  const deadline = AbortSignal.timeout(20000);
  const candidates = await lookup(url.hostname,{all:true,family:4});
  if (deadline.aborted || !candidates.length || candidates.some(row => reserved.check(row.address))) throw Error('NON_PUBLIC_ADDRESS');
  // Pin the actual connection to the checked address. TLS still verifies the original hostname.
  return new Promise((resolve,reject) => {
    const req = request(url,{method:'GET',agent:false,family:4,signal:deadline,headers:{Accept:'application/pdf'},
      lookup:(_host, options, cb) => options.all ? cb(null,[candidates[0]]) : cb(null,candidates[0].address,4)}, res => {
      const contentType = res.headers['content-type']?.split(';')[0]?.trim().toLowerCase();
      if (res.statusCode !== 200 || contentType !== 'application/pdf' || Number(res.headers['content-length']) > limit) {
        res.destroy();
        return reject(new Error('DIRECT_PDF_REQUIRED'));
      }
      const chunks = [];
      let count = 0;
      res.on('data',chunk => {
        count += chunk.length;
        if (count > limit) res.destroy(new Error('PDF_SIZE_LIMIT'));
        else chunks.push(chunk);
      });
      res.on('error',reject);
      res.on('aborted',() => reject(new Error('DOWNLOAD_INTERRUPTED')));
      res.on('end',() => resolve(Buffer.concat(chunks)));
    });
    req.on('error',reject);
    req.end();
  });
}

export async function saveSourceCopies(plan, save, fetchPdf = downloadPublicPdf) {
  let remaining = MAX_BATCH;
  const receipts = [];
  for (const row of plan) {
    if (row.status !== 'AUTHORIZED_DOWNLOAD') { receipts.push(row); continue; }
    const {source_id,url,rights,expected_sha256} = row;
    const limit = Math.min(MAX_PDF,remaining);
    if (!limit) { receipts.push({source_id,status:'BATCH_SIZE_LIMIT'}); continue; }
    let bytes;
    try { bytes = await fetchPdf(url,limit); }
    catch { receipts.push({source_id,status:'DOWNLOAD_UNAVAILABLE'}); continue; }
    if (Buffer.isBuffer(bytes)) remaining = Math.max(0,remaining - bytes.length);
    if (!Buffer.isBuffer(bytes) || bytes.length > limit ||
        bytes.subarray(0,5).toString('ascii') !== '%PDF-' || !bytes.subarray(-2048).includes('%%EOF')) {
      receipts.push({source_id,status:'INVALID_OR_OVERSIZE_PDF'});
      continue;
    }
    const sha256 = digest(bytes);
    if (expected_sha256 && sha256 !== expected_sha256) { receipts.push({source_id,status:'PDF_HASH_MISMATCH'}); continue; }
    const file = `sources/${sha256}.pdf`;
    await save(file,bytes);
    receipts.push({source_id,status:'SAVED',file,sha256,bytes:bytes.length,url,rights});
  }
  return receipts;
}

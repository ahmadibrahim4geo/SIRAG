"""Local custody and derived search index. Source contents are always treated as data."""
import argparse
from contextlib import redirect_stdout
import datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path, PureWindowsPath
import re
import sqlite3
import stat
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
SIRAG = HERE.parents[2]
RUNTIME = SIRAG if (SIRAG / 'scripts/sirag_mcp.mjs').is_file() else HERE.parent / 'runtime'
sys.path.insert(0, str(RUNTIME / 'scripts'))
from research_io import bounded_zip, extract
from source_index_and_ocr import extract_source_pages, find_tesseract_binary, normalize_for_fts

MIME = {'.pdf': 'application/pdf', '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.txt': 'text/plain', '.md': 'text/markdown', '.ris': 'application/x-research-info-systems',
        '.bib': 'application/x-bibtex', '.csv': 'text/csv', '.json': 'application/json'}
WORD_NS = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
INDEX_APPLICATION_ID = 0x4C524131


def suspicious(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0) & 0x400)


def inspected_path(value, *, final_missing=False):
    raw = Path(value)
    if not raw.is_absolute() or '..' in raw.parts or PureWindowsPath(str(raw)).anchor.startswith('\\\\'):
        raise ValueError('Use an authorized absolute local path without traversal or a UNC prefix')
    for part in [*reversed(raw.parents), raw]:
        if part == Path(part.anchor):
            continue
        try:
            if suspicious(part.lstat()):
                raise ValueError('Path includes a link or reparse point')
        except FileNotFoundError:
            if part != raw or not final_missing:
                raise
    return raw


def version(info):
    # On Windows stat reports creation time where handle stat may report NTFS change time.
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def stable_read(path, limit):
    before = path.lstat()
    if suspicious(before) or not stat.S_ISREG(before.st_mode) or before.st_size > limit:
        raise ValueError('LINK_NONREGULAR_OR_OVERSIZE')
    with open(path, 'rb', opener=lambda name, flags: os.open(name, flags | getattr(os, 'O_NOFOLLOW', 0))) as source:
        opened = os.fstat(source.fileno())
        if version(opened) != version(before):
            raise ValueError('SOURCE_CHANGED_DURING_READ')
        data = source.read(limit + 1)
        final = os.fstat(source.fileno())
        if version(final) != version(opened) or final.st_ctime_ns != opened.st_ctime_ns:
            raise ValueError('SOURCE_CHANGED_DURING_READ')
    if len(data) != before.st_size or version(inspected_path(path).lstat()) != version(before):
        raise ValueError('SOURCE_CHANGED_DURING_READ')
    return data


def sha(data):
    return hashlib.sha256(data).hexdigest()


def copy_content(root, suffix, data, sha256):
    target = inspected_path(root / (sha256 + suffix), final_missing=True)
    descriptor, temporary = tempfile.mkstemp(prefix='.lra-', dir=root)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if sha(stable_read(Path(temporary), len(data))) != sha256:
            raise ValueError('COPY_HASH_MISMATCH')
        try:
            # Publish a completed copy without replacing an existing asset, including concurrent writers.
            os.link(temporary, target)
        except FileExistsError:
            if sha(stable_read(target, len(data))) != sha256:
                raise ValueError('COPY_CONFLICT')
        return target.name
    finally:
        Path(temporary).unlink()


def minimal_ooxml(path, max_chars, max_rows):
    bounded_zip(path)
    with zipfile.ZipFile(path) as archive:
        data = archive.read('word/document.xml')
        if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper() or b'\x00' in data:
            raise ValueError('Unsupported XML encoding or declaration')
        body = ET.fromstring(data).find(WORD_NS + 'body')
        metadata = {}
        if 'docProps/core.xml' in archive.namelist():
            props = archive.read('docProps/core.xml')
            if b'<!DOCTYPE' in props.upper() or b'<!ENTITY' in props.upper() or b'\x00' in props:
                raise ValueError('Unsupported XML encoding or declaration')
            for entry in ET.fromstring(props):
                if entry.text and entry.tag.split('}')[-1] in ('title', 'creator', 'language', 'subject'):
                    metadata[entry.tag.split('}')[-1]] = entry.text
    if body is None:
        raise ValueError('DOCX body missing')
    candidates, total, table, paragraph = [], 0, 0, 0
    for node in body:
        if node.tag == WORD_NS + 'p':
            paragraph += 1
            total += 1
            if total <= max_rows:
                candidates.append((f'body paragraph {paragraph}', node))
        elif node.tag == WORD_NS + 'tbl':
            table += 1
            for ri, row in enumerate(node.findall(WORD_NS + 'tr'), 1):
                for ci, cell in enumerate(row.findall(WORD_NS + 'tc'), 1):
                    total += 1
                    if total <= max_rows:
                        candidates.append((f'body table {table} row {ri} cell {ci}', cell))
    blocks, remaining = [], max_chars
    for locator, node in candidates:
        if remaining <= 0:
            break
        value = ''.join(element.text or '' for element in node.iter(WORD_NS + 't'))
        blocks.append({'text': value[:remaining], 'locator': locator, 'truncated': len(value) > remaining})
        remaining -= len(value)
    return dict(blocks=blocks, coverage={'body_paragraphs': paragraph, 'body_tables': table,
                                       'total_body_locations': total, 'inspected_body_locations': len(blocks)},
                metadata=metadata, limit_reached=len(blocks) < total or remaining < 0)


def read_snapshot(data, suffix, *, enable_ocr=False, ocr_engine='auto', pdf_tables=False, max_chars=50_000, max_pages=100):
    if suffix in {'.bib', '.ris', '.csv', '.json'}:
        return dict(inspected_scope='metadata', blocks=[], coverage={}, limitations=['Reference export; no article text'])
    with tempfile.TemporaryDirectory(prefix='lra-read-') as folder:
        local = Path(folder) / ('source' + suffix)
        local.write_bytes(data)
        if suffix == '.docx':
            result = minimal_ooxml(local, max_chars, 1000)
            limitations = ['Body and top-level tables only; no verified page labels or rendered figures']
            reader = 'python-stdlib-ooxml'
        else:
            result = extract(local, max_pages=max_pages, max_chars=max_chars)
            limitations = []
            reader = 'SIRAG research_io'
        blocks = result['blocks']
        if suffix == '.pdf':
            import pymupdf
            reader += '/' + importlib.metadata.version('PyMuPDF')
            tables = []
            with pymupdf.open(local) as pdf:
                result['metadata'] = {key: val for key, val in pdf.metadata.items() if key in ('title', 'author', 'subject') and val}
                has_labels = bool(pdf.get_page_labels())
                remaining_chars = max(0, max_chars - sum(len(item['text']) for item in blocks))
                for index, block in enumerate(blocks):
                    block['physical_page'] = index + 1
                    if has_labels:
                        block['declared_pdf_label'] = pdf[index].get_label()
                    if not pdf_tables or index >= 25 or not remaining_chars or len(tables) >= 300:
                        continue
                    with redirect_stdout(sys.stderr):
                        detected_tables = pdf[index].find_tables().tables
                    for number, table in enumerate(detected_tables, 1):
                        for row_number, values in enumerate(table.extract(), 1):
                            if len(tables) >= 300 or not remaining_chars:
                                break
                            value = ' | '.join(part or '' for part in values)
                            locator = f'PDF physical page {index + 1}, table {number}, row {row_number}'
                            tables.append({'locator': locator, 'text': value[:remaining_chars], 'physical_page': index + 1,
                                           'bbox_pt': list(table.bbox), 'table_index': number, 'row': row_number,
                                           'candidate_table': True, 'truncated': len(value) > remaining_chars})
                            remaining_chars = max(0, remaining_chars-len(value))
            result['coverage'].update(readable_pages=sum(bool(block['text'].strip()) for block in blocks),
                                      unreadable_pages=[i for i, block in enumerate(blocks, 1) if not block['text'].strip()])
            if result['coverage']['unreadable_pages']:
                ocr_ready = False
                if enable_ocr and result['coverage']['total_pages'] <= max_pages:
                    if find_tesseract_binary():
                        ocr_ready = True
                    else:
                        try:
                            from adapters.ocr.ocr_router import list_available_ocr_engines
                            ocr_ready = any(list_available_ocr_engines().values())
                        except Exception:
                            ocr_ready = False
                if ocr_ready:
                    try:
                        ocr = extract_source_pages(local, enable_ocr=True, ocr_engine=ocr_engine)
                    except TypeError:
                        ocr = extract_source_pages(local, enable_ocr=True)
                    tiers_used = []
                    for i in result['coverage']['unreadable_pages']:
                        page = ocr['pages'][i - 1]
                        length = min(4_000, max_chars - sum(len(block['text']) for block in blocks))
                        tier = page.get('ocr_engine') or page.get('engine') or 'tesseract'
                        if tier not in tiers_used:
                            tiers_used.append(tier)
                        blocks[i - 1].update(text=page['text'][:length], confidence=page['confidence'],
                                             ocr_tier=tier, unreviewed_ocr=True, truncated=len(page['text']) > length)
                    result['coverage']['ocr_performed'] = any(block.get('unreviewed_ocr') for block in blocks)
                    result['coverage']['ocr_tiers_used'] = tiers_used
                else:
                    limitations.append('OCR unavailable, outside the page budget, or not authorized')
            limitations.append('PDF label metadata is unverified. Figures and table cells require visual review.')
            result['coverage']['pdf_table_rows'] = len(tables)
            result['coverage']['pdf_table_page_budget'] = min(25, len(blocks)) if pdf_tables else 0
            blocks.extend(tables)
        return dict(inspected_scope='partial' if any(block['text'].strip() for block in blocks) else 'unavailable',
                    blocks=blocks, coverage=result['coverage'], metadata=result.get('metadata', {}),
                    reader=reader, limit_reached=result['limit_reached'], limitations=limitations)


def inventory(spec):
    root = inspected_path(spec['root'])
    if not root.is_dir() or root == Path(root.anchor) or root == Path.home():
        raise ValueError('A bounded source directory is required')
    maximum, depth, file_bytes = spec.get('max_files', 100), spec.get('max_depth', 8), spec.get('max_file_bytes', 50_000_000)
    if not (type(maximum) is int and 1 <= maximum <= 500 and type(depth) is int and 0 <= depth <= 20
            and type(file_bytes) is int and 1 <= file_bytes <= 50_000_000):
        raise ValueError('Invalid inventory limits')
    custody_id = spec.get('custody_id')
    if not isinstance(custody_id, str) or not re.fullmatch(r'[\w.-]{1,100}', custody_id):
        raise ValueError('An explicit stable custody ID is required')
    rights = spec.get('rights', {})
    target = inspected_path(spec['copies']) if spec.get('copies') else None
    if target is not None and (not target.is_dir() or target.is_relative_to(root) or rights.get('save') is not True):
        raise ValueError('Copy target must be an authorized directory outside the originals with save rights')
    result, errors, incomplete, total_bytes, entries_seen = [], [], False, 0, 0
    for folder, children, files in os.walk(root, followlinks=False, onerror=lambda err: errors.append({'reason': type(err).__name__})):
        base = inspected_path(folder)
        entries_seen += len(children) + len(files)
        if entries_seen > 10_000:
            errors.append({'reason': 'ENTRY_BUDGET'}); incomplete = True; break
        for child in sorted(children):
            if len(base.relative_to(root).parts) >= depth or suspicious((base / child).lstat()):
                children.remove(child)
                errors.append({'path': (base / child).relative_to(root).as_posix(), 'reason': 'DEPTH_OR_LINK'})
        children.sort()
        for name in sorted(files):
            path = base / name
            suffix = path.suffix.lower()
            if suffix not in MIME:
                continue
            if len(result) >= maximum:
                incomplete = True; break
            relative = path.relative_to(root).as_posix()
            acquisition = 'custody:' + sha((custody_id + '\x00' + relative).encode('utf-8'))
            entry = {'acquisition_id': acquisition, 'relative_path': relative, 'mime': MIME[suffix],
                     'retrieval_status': 'local_original', 'inspected_scope': 'uninspected', 'rights': rights}
            result.append(entry)
            try:
                data = stable_read(inspected_path(path), min(file_bytes, 200_000_000 - total_bytes))
                total_bytes += len(data)
                key = sha(data)
                entry.update(file_id='sha256:' + key, sha256=key, size=len(data))
                if target is not None:
                    if sha(stable_read(path, file_bytes)) != key:
                        raise ValueError('SOURCE_CHANGED_BEFORE_COPY')
                    entry['copy_name'] = copy_content(target, suffix, data, key)
                    entry['retrieval_status'] = 'saved_copy'
                if spec.get('include_text') is True:
                    entry.update(read_snapshot(data, suffix, enable_ocr=spec.get('ocr') is True,
                                               ocr_engine=spec.get('ocr_engine', 'auto'),
                                               pdf_tables=spec.get('pdf_tables') is True))
                    if sha(stable_read(path, file_bytes)) != key:
                        entry.pop('blocks', None)
                        entry['inspected_scope'] = 'unavailable'
                        raise ValueError('SOURCE_CHANGED_DURING_EXTRACTION')
            except ModuleNotFoundError as error:
                entry.update(inspected_scope='unavailable', error='MISSING_READER: ' + str(error.name))
            except (ValueError, RuntimeError, OSError, zipfile.BadZipFile, ET.ParseError, KeyError) as error:
                entry['error'] = str(error) if isinstance(error, ValueError) else type(error).__name__
        if incomplete:
            break
    complete = not (incomplete or errors or any('error' in entry or entry.get('limit_reached') for entry in result))
    old = spec.get('previous', {})
    if old:
        if old.get('custody_id') != custody_id:
            raise ValueError('Prior snapshot belongs to a different source collection')
    previous = {entry['acquisition_id']: entry for entry in old.get('files', [])}
    current = {entry['acquisition_id'] for entry in result}
    for entry in result:
        prior = previous.get(entry['acquisition_id'], {})
        if prior.get('file_id') and entry.get('file_id') and prior['file_id'] != entry['file_id']:
            entry['supersedes'] = prior['file_id']
    missing = sorted(set(previous) - current) if complete else None
    return {'status': 'PASS' if complete else 'PARTIAL', 'custody_id': custody_id, 'files': result, 'excluded': errors,
            'scanned_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'missing_acquisitions': missing, 'inventory_complete': complete,
            'reader_completeness': 'PARTIAL' if spec.get('include_text') else 'NOT_RUN'}


MEMORY_RIGHTS = {'CLEARED', 'REFERENCE_ONLY', 'UNKNOWN', 'RESTRICTED'}
MEMORY_ACCESS = {'FULL_TEXT', 'ABSTRACT_AVAILABLE', 'METADATA_ONLY', 'LINK_ONLY', 'UNAVAILABLE'}
MEMORY_PUB = {'CURRENT', 'CORRECTED', 'RETRACTED', 'WITHDRAWN', 'EXPRESSION_OF_CONCERN', 'UNVERIFIED'}
BAD_PUB_STATUSES = {'RETRACTED', 'WITHDRAWN', 'EXPRESSION_OF_CONCERN'}


def _open_lra_db(db_path, *, migrate=True):
    db = inspected_path(db_path, final_missing=True)
    backup_path = None
    prior_version = 0
    if db.exists():
        with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as old:
            if old.execute('PRAGMA application_id').fetchone()[0] != INDEX_APPLICATION_ID:
                raise ValueError('Refusing to use an existing non-LRA database')
            prior_version = old.execute('PRAGMA user_version').fetchone()[0]
        if migrate and 0 < prior_version < 3:
            candidate_backup = db.with_suffix(db.suffix + f'.v{prior_version}.bak')
            if not candidate_backup.exists():
                candidate_backup.write_bytes(stable_read(db, 200_000_000))
                backup_path = str(candidate_backup)
    conn = sqlite3.connect(db)
    conn.execute(f'PRAGMA application_id={INDEX_APPLICATION_ID}')
    if migrate:
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS documents (
                file_id TEXT PRIMARY KEY, title TEXT, author TEXT, language TEXT, publication_year INTEGER
            );
            CREATE TABLE IF NOT EXISTS locations (
                file_id TEXT, locator TEXT, original TEXT, PRIMARY KEY(file_id, locator)
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS words USING fts5(
                file_id UNINDEXED, locator UNINDEXED, text, tokenize='unicode61'
            );
            CREATE TABLE IF NOT EXISTS evidence_memory (
                project_id TEXT NOT NULL, source_id TEXT NOT NULL, version TEXT NOT NULL,
                sha256 TEXT NOT NULL, rights_status TEXT NOT NULL, access_status TEXT NOT NULL,
                publication_status TEXT NOT NULL, checked_at TEXT NOT NULL, freshness_ttl_days INTEGER NOT NULL,
                locator TEXT NOT NULL, title TEXT, doi TEXT,
                invalidated INTEGER NOT NULL DEFAULT 0, invalidation_reason TEXT,
                PRIMARY KEY(project_id, source_id)
            );
            CREATE TABLE IF NOT EXISTS run_checkpoints (
                run_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, scope_sha256 TEXT NOT NULL,
                depth_profile TEXT, status TEXT NOT NULL, payload_json TEXT NOT NULL, updated_at TEXT NOT NULL
            );
        ''')
        conn.execute('PRAGMA user_version=3')
    return conn, prior_version, backup_path


def index(spec):
    conn, prior_version, backup_path = _open_lra_db(spec['database'], migrate=True)
    with conn:
        inserted = 0
        for entry in spec['manifest']['files']:
            if entry.get('error') or not re.fullmatch(r'sha256:[a-f0-9]{64}', entry.get('file_id', '')):
                continue
            metadata = {**entry.get('metadata', {}), **entry.get('reviewed_bibliography', {})}
            title, author, language = (metadata.get(key, '') for key in ('title','author','language'))
            if not author:
                author = metadata.get('creator', '')
            year = metadata.get('year')
            if any(not isinstance(value, str) or len(value) > 1000 for value in (title,author,language)) or (
                    year is not None and (type(year) is not int or not 1 <= year <= 9999)):
                raise ValueError('Invalid bibliography metadata fields')
            conn.execute('''INSERT INTO documents VALUES (?,?,?,?,?) ON CONFLICT(file_id) DO UPDATE SET
                title=excluded.title,author=excluded.author,language=excluded.language,publication_year=excluded.publication_year''',
                (entry['file_id'],title,author,language.casefold(),year))
            sections = list(entry.get('blocks', []))
            sections += [{'locator':'metadata '+field,'text':text} for field,text in [('title',title),('author',author)] if text]
            if conn.execute('SELECT 1 FROM locations WHERE file_id=? AND locator LIKE ?', (entry['file_id'], 'metadata %')).fetchone():
                conn.execute('DELETE FROM words WHERE file_id=? AND locator LIKE ?', (entry['file_id'], 'metadata %'))
                conn.execute('DELETE FROM locations WHERE file_id=? AND locator LIKE ?', (entry['file_id'], 'metadata %'))
            for block in sections:
                if block.get('unreviewed_ocr') or block.get('candidate_table') or not block.get('text', '').strip():
                    continue
                row = (entry['file_id'], block['locator'], block['text'])
                changed = conn.execute('INSERT OR IGNORE INTO locations VALUES (?,?,?)', row).rowcount
                if changed:
                    conn.execute('INSERT INTO words VALUES (?,?,?)', (*row[:2], normalize_for_fts(row[2])))
                    if not row[1].startswith('metadata '):
                        inserted += 1
        result = {'status': 'PASS', 'inserted': inserted, 'sqlite': sqlite3.sqlite_version, 'index_format': 3}
        if backup_path:
            result['migrated_from'] = prior_version
            result['migration_backup'] = backup_path
        return result


def rebuild_index(spec):
    conn, _, _ = _open_lra_db(spec['database'], migrate=True)
    with conn:
        conn.execute('DELETE FROM words')
        rows = conn.execute('SELECT file_id, locator, original FROM locations').fetchall()
        for file_id, locator, original in rows:
            conn.execute('INSERT INTO words VALUES (?,?,?)', (file_id, locator, normalize_for_fts(original)))
    return {'status': 'PASS', 'rebuilt_rows': len(rows), 'index_format': 3}


def _parse_iso(ts):
    if not isinstance(ts, str) or not ts.strip():
        raise ValueError('Valid ISO timestamp required')
    return datetime.datetime.fromisoformat(ts.replace('Z', '+00:00'))


def memory_upsert(spec):
    project_id = spec.get('project_id')
    if not isinstance(project_id, str) or not project_id.strip() or spec.get('consent') is not True:
        raise ValueError('Explicit project_id and consent=true required')
    rec = spec.get('record')
    if not isinstance(rec, dict):
        raise ValueError('Evidence record object required')
    # V10-R14: Never store unlicensed full-text bodies in evidence memory
    if ('full_text_body' in rec or 'raw_text' in rec) and rec.get('rights_status') != 'CLEARED':
        raise ValueError('Unlicensed full-text body cannot be stored in evidence memory (V10-R14)')
    for field in ('source_id', 'version', 'locator'):
        if not isinstance(rec.get(field), str) or not rec[field].strip():
            raise ValueError(f'{field} required')
    if not isinstance(rec.get('sha256'), str) or not re.fullmatch(r'[a-f0-9]{64}', rec['sha256']):
        raise ValueError('Valid sha256 required')
    if rec.get('rights_status') not in MEMORY_RIGHTS or rec.get('access_status') not in MEMORY_ACCESS or rec.get('publication_status') not in MEMORY_PUB:
        raise ValueError('Invalid rights_status, access_status, or publication_status')
    _parse_iso(rec.get('checked_at'))
    ttl = rec.get('freshness_ttl_days')
    if type(ttl) is not int or not 1 <= ttl <= 3650:
        raise ValueError('freshness_ttl_days integer 1..3650 required')
    bad_pub = rec['publication_status'] in BAD_PUB_STATUSES
    invalidated = 1 if bad_pub else 0
    reason = f'PUBLICATION_STATUS:{rec["publication_status"]}' if bad_pub else None
    conn, _, _ = _open_lra_db(spec['database'], migrate=True)
    with conn:
        conn.execute('''INSERT INTO evidence_memory VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(project_id, source_id) DO UPDATE SET
            version=excluded.version, sha256=excluded.sha256, rights_status=excluded.rights_status,
            access_status=excluded.access_status, publication_status=excluded.publication_status,
            checked_at=excluded.checked_at, freshness_ttl_days=excluded.freshness_ttl_days,
            locator=excluded.locator, title=excluded.title, doi=excluded.doi,
            invalidated=excluded.invalidated, invalidation_reason=excluded.invalidation_reason''',
            (project_id.strip(), rec['source_id'].strip(), rec['version'].strip(), rec['sha256'],
             rec['rights_status'], rec['access_status'], rec['publication_status'], rec['checked_at'],
             ttl, rec['locator'].strip(), rec.get('title'), rec.get('doi'), invalidated, reason))
    return {'status': 'PASS', 'project_id': project_id.strip(), 'source_id': rec['source_id'].strip(),
            'invalidated': bool(invalidated), 'invalidation_reason': reason}


def memory_query(spec):
    project_id = spec.get('project_id')
    if not isinstance(project_id, str) or not project_id.strip() or spec.get('consent') is not True:
        raise ValueError('Explicit project_id and consent=true required')
    now_dt = _parse_iso(spec.get('now'))
    source_id = spec.get('source_id')
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError('source_id required')
    conn, _, _ = _open_lra_db(spec['database'], migrate=True)
    with conn:
        row = conn.execute('''SELECT source_id,version,sha256,rights_status,access_status,publication_status,
            checked_at,freshness_ttl_days,locator,title,doi,invalidated,invalidation_reason
            FROM evidence_memory WHERE project_id=? AND source_id=?''',
            (project_id.strip(), source_id.strip())).fetchone()
    if not row:
        return {'status': 'NOT_FOUND', 'usable': False, 'record': None, 'reasons': ['SOURCE_NOT_IN_MEMORY']}
    keys = ('source_id','version','sha256','rights_status','access_status','publication_status',
            'checked_at','freshness_ttl_days','locator','title','doi','invalidated','invalidation_reason')
    record = dict(zip(keys, row))
    record['invalidated'] = bool(record['invalidated'])
    reasons = []
    if record['invalidated']:
        reasons.append(record['invalidation_reason'] or 'INVALIDATED')
    obs_sha = spec.get('observed_sha256')
    if obs_sha is not None and obs_sha != record['sha256']:
        reasons.append('SOURCE_HASH_CHANGED')
    eff_pub = spec.get('observed_publication_status') or record['publication_status']
    if eff_pub in BAD_PUB_STATUSES:
        reasons.append(f'PUBLICATION_STATUS:{eff_pub}')
    age_days = (now_dt - _parse_iso(record['checked_at'])).total_seconds() / 86400.0
    if age_days < 0 or age_days > record['freshness_ttl_days']:
        reasons.append('FRESHNESS_EXPIRED')
    if reasons:
        return {'status': 'WITHHOLD_REVALIDATE', 'usable': False, 'record': record, 'reasons': reasons}
    return {'status': 'VALID_CACHED_IDENTITY_AND_LOCATOR', 'usable': True, 'record': record, 'reasons': []}


def memory_invalidate(spec):
    project_id = spec.get('project_id')
    source_id = spec.get('source_id')
    reason = spec.get('reason')
    if not all(isinstance(v, str) and v.strip() for v in (project_id, source_id, reason)):
        raise ValueError('project_id, source_id, and reason required')
    conn, _, _ = _open_lra_db(spec['database'], migrate=True)
    with conn:
        changed = conn.execute('UPDATE evidence_memory SET invalidated=1, invalidation_reason=? WHERE project_id=? AND source_id=?',
                               (reason.strip(), project_id.strip(), source_id.strip())).rowcount
    if not changed:
        raise ValueError('Unknown source_id for this project')
    return {'status': 'PASS', 'project_id': project_id.strip(), 'source_id': source_id.strip(), 'invalidated': True}


def checkpoint_save(spec):
    for field in ('run_id', 'project_id', 'scope_sha256', 'status'):
        if not isinstance(spec.get(field), str) or not spec[field].strip():
            raise ValueError(f'{field} required')
    if not re.fullmatch(r'[a-f0-9]{64}', spec['scope_sha256']):
        raise ValueError('Valid 64-hex scope_sha256 required')
    payload = json.dumps(spec.get('payload', {}), ensure_ascii=False)
    updated_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    conn, _, _ = _open_lra_db(spec['database'], migrate=True)
    with conn:
        conn.execute('''INSERT INTO run_checkpoints VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(run_id) DO UPDATE SET
            project_id=excluded.project_id, scope_sha256=excluded.scope_sha256,
            depth_profile=excluded.depth_profile, status=excluded.status,
            payload_json=excluded.payload_json, updated_at=excluded.updated_at''',
            (spec['run_id'].strip(), spec['project_id'].strip(), spec['scope_sha256'],
             spec.get('depth_profile'), spec['status'].strip(), payload, updated_at))
    return {'status': 'PASS', 'run_id': spec['run_id'].strip(), 'scope_sha256': spec['scope_sha256'], 'updated_at': updated_at}


def checkpoint_load(spec):
    run_id = spec.get('run_id')
    project_id = spec.get('project_id')
    if not isinstance(run_id, str) or not run_id.strip() or not isinstance(project_id, str) or not project_id.strip():
        raise ValueError('run_id and project_id required')
    conn, _, _ = _open_lra_db(spec['database'], migrate=True)
    with conn:
        row = conn.execute('SELECT run_id,project_id,scope_sha256,depth_profile,status,payload_json,updated_at FROM run_checkpoints WHERE run_id=? AND project_id=?',
                           (run_id.strip(), project_id.strip())).fetchone()
    if not row:
        return {'status': 'NOT_FOUND', 'resumable': False, 'checkpoint': None}
    ckpt = {'run_id': row[0], 'project_id': row[1], 'scope_sha256': row[2],
            'depth_profile': row[3], 'status': row[4], 'payload': json.loads(row[5]), 'updated_at': row[6]}
    expected_scope = spec.get('expected_scope_sha256')
    if expected_scope and expected_scope != ckpt['scope_sha256']:
        return {'status': 'INVALIDATED_SCOPE_CHANGED', 'resumable': False, 'checkpoint': ckpt,
                'reason': 'APPROVED_SCOPE_OR_PROTOCOL_CHANGED'}
    return {'status': 'PASS', 'resumable': True, 'checkpoint': ckpt}


def query(spec):
    db = inspected_path(spec['database'])
    alternatives = spec.get('alternatives', [])
    if not isinstance(alternatives, list) or len(alternatives) > 10:
        raise ValueError('Expected up to ten explicit equivalent search expressions')
    predicates = []
    for expression in [spec['query'],*alternatives]:
        if not isinstance(expression,str) or len(expression)>1000:
            raise ValueError('Invalid search expression')
        terms = re.findall(r'[^\W_]+', normalize_for_fts(expression), re.UNICODE)
        if not 1 <= len(terms) <= 30:
            raise ValueError('Query must contain 1 to 30 searchable terms')
        predicates.append('('+' AND '.join('"'+term+'"' for term in terms)+')')
    limit = spec.get('limit', 10)
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('Invalid query limit')
    predicate = ' OR '.join(dict.fromkeys(predicates))
    field = spec.get('field','body')
    patterns = {'body': " AND l.locator NOT LIKE 'metadata %'", 'title':" AND l.locator='metadata title'",
                'author':" AND l.locator='metadata author'", 'any':''}
    if field not in patterns:
        raise ValueError('Unknown index field')
    language = spec.get('language')
    start_year, end_year = spec.get('from_year'), spec.get('through_year')
    if (language is not None and (not isinstance(language,str) or not re.fullmatch(r'[A-Za-z0-9-]{1,35}',language))
        or any(year is not None and (type(year) is not int or not 1 <= year <= 9999) for year in (start_year,end_year))
        or (start_year or 1) > (end_year or 9999)):
        raise ValueError('Invalid language or publication year filter')
    with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as conn:
        version = conn.execute('PRAGMA user_version').fetchone()[0]
        if version < 2 and (field not in ('body','any') or any(value is not None for value in (language,start_year,end_year))):
            raise ValueError('Add an authorized inventory to upgrade the SQLite index before using field filters')
        filters = patterns[field]
        params = [predicate]
        join = ''
        if version >= 2:
            join = ' LEFT JOIN documents d ON d.file_id=l.file_id '
            for value, condition in [(language.lower() if language else None,'d.language=?'),
                                     (start_year,'d.publication_year>=?'),(end_year,'d.publication_year<=?')]:
                if value is not None:
                    filters += ' AND ' + condition
                    params.append(value)
        rows = conn.execute('''SELECT l.file_id,l.locator,l.original,bm25(words) FROM words
            JOIN locations l ON l.file_id=words.file_id AND l.locator=words.locator
            ''' + join + ' WHERE words MATCH ?' + filters + ' ORDER BY bm25(words),l.file_id,l.locator LIMIT ?', (*params,limit))
        return {'status': 'PASS', 'exact_query':spec['query'],'alternatives':alternatives,
                'results': [dict(zip(('file_id', 'locator', 'text', 'score'), row)) for row in rows]}


def validate(spec):
    names = {'review': 'review-v1.schema.json', 'permissions': 'permissions-v1.schema.json'}
    if spec.get('schema') not in names:
        raise ValueError('Unknown local schema name')
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError:
        return {'status': 'BLOCKED_EXTERNAL', 'reason': 'The optional local jsonschema package is absent'}
    schema = json.loads((HERE.parent / 'schemas' / names[spec['schema']]).read_text(encoding='utf-8'))
    Draft202012Validator.check_schema(schema)
    checks = Draft202012Validator(schema, format_checker=FormatChecker())
    issues = [{'path': list(issue.absolute_path), 'keyword': issue.validator}
              for issue in checks.iter_errors(spec['document'])]
    return {'status': 'PARTIAL' if issues else 'PASS', 'issues': issues,
            'schema': schema['$id'], 'validator': importlib.metadata.version('jsonschema')}


def source_package(spec):
    target = inspected_path(spec['destination'], final_missing=True)
    if target.suffix.lower() != '.zip' or target.exists():
        raise ValueError('Use a new ZIP destination')
    package_kind = spec['kind']
    if package_kind not in ('private', 'share'):
        raise ValueError('Choose private or share package')
    manifest = {'format': 'lra-source-package-v1', 'kind': package_kind,
                'references': spec.get('references', []), 'files': [], 'withheld': spec.get('withheld', [])}
    directory = inspected_path(spec['copies_root']) if package_kind == 'private' else None
    if directory is not None and (not directory.is_dir() or target.is_relative_to(directory)):
        raise ValueError('Private archives require an existing copy directory and a separate destination')
    files = spec.get('files', [])
    if not isinstance(files,list) or len(files) > 500 or package_kind == 'share' and files:
        raise ValueError('Unexpected or oversized asset list')
    descriptor, temp = tempfile.mkstemp(prefix='.lra-package-', dir=target.parent)
    total = 0
    observed = set()
    try:
        with os.fdopen(descriptor,'wb') as output, zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for file in files:
                expected, copy_name = file.get('sha256'), file.get('copy_name')
                if file.get('rights', {}).get('save') is not True or file.get('rights', {}).get('private_package') is not True:
                    manifest['withheld'].append({'reason':'PRIVATE_PACKAGING_RIGHTS_REQUIRED'})
                    continue
                basename = isinstance(copy_name,str) and re.fullmatch(r'([a-f0-9]{64})\.[a-z0-9]+',copy_name)
                if not basename or basename[1] != expected or file.get('retrieval_status') != 'saved_copy':
                    raise ValueError('Private package requires a verified content-addressed copy')
                if copy_name in observed:
                    continue
                observed.add(copy_name)
                copied = stable_read(inspected_path(directory / copy_name), min(50_000_000,200_000_000-total))
                if sha(copied) != expected:
                    raise ValueError('File fingerprint changed after custody approval')
                total += len(copied)
                member = 'files/' + copy_name
                archive.writestr(member,copied)
                manifest['files'].append({'member':member,'sha256':expected,'size':len(copied),
                                          'access':file.get('inspected_scope','uninspected')})
            archive.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
        with zipfile.ZipFile(temp) as archive:
            if archive.testzip() is not None:
                raise ValueError('Written ZIP did not pass CRC validation')
            for entry in manifest['files']:
                if sha(archive.read(entry['member'])) != entry['sha256']:
                    raise ValueError('Archived member failed SHA-256 validation')
        archive_hash = sha(stable_read(Path(temp),210_000_000))
        os.link(temp,target)
        return {'status':'PARTIAL' if manifest['withheld'] else 'PASS','archive_sha256':archive_hash,
                'contents':len(manifest['files']),'withheld':len(manifest['withheld']),'path':str(target)}
    finally:
        Path(temp).unlink()


if __name__ == '__main__':
    sys.stdin.reconfigure(encoding='utf-8-sig')
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=[
        'inventory', 'index', 'query', 'validate', 'package',
        'rebuild-index', 'memory-upsert', 'memory-query', 'memory-invalidate',
        'checkpoint-save', 'checkpoint-load',
    ])
    args = parser.parse_args()
    spec = json.load(sys.stdin)
    try:
        dispatch = {
            'inventory': inventory, 'index': index, 'query': query, 'validate': validate,
            'package': source_package, 'rebuild-index': rebuild_index,
            'memory-upsert': memory_upsert, 'memory-query': memory_query, 'memory-invalidate': memory_invalidate,
            'checkpoint-save': checkpoint_save, 'checkpoint-load': checkpoint_load,
        }
        print(json.dumps(dispatch[args.command](spec), ensure_ascii=False))
    except (ValueError, KeyError, OSError, sqlite3.Error) as error:
        print(json.dumps({'status': 'FAIL', 'error': str(error)}, ensure_ascii=False))
        sys.exit(1)

"""Verify generated framework and standalone in isolated directories (not host install)."""
import argparse,hashlib,json,math,os,re,subprocess,sys,tempfile,zipfile
from pathlib import Path
from build_skill_bundle import canonical_bytes, safe
from native_plugin_profiles import ANTIGRAVITY_SKILL_PATH, PROFILES, SERVER_PATH, bundled_reference_paths, native_files, skill_sources

_MD_LINK_RE = re.compile(r'\[[^\]]+\]\(([^)#\s]+)\)')
_REPO_REF_RE = re.compile(r'`((?:references|docs|skills|knowledge|scripts)/[A-Za-z0-9_./-]+)`')


def _standalone_ref_cache(checkout: Path) -> dict[str, bytes]:
    manifest = json.loads(safe(checkout, 'plugins/full-bundle-files.json').read_text(encoding='utf-8'))
    needed = ['standalone/SKILL.md', 'NOTICE.md']
    if ANTIGRAVITY_SKILL_PATH in manifest:
        needed.append(ANTIGRAVITY_SKILL_PATH)
    for item in manifest:
        if item.startswith('references/') and item.endswith('.md') and item != 'references/README.md':
            needed.append(item)
    return {name: canonical_bytes(safe(checkout, name), name) for name in needed}


def verify_no_broken_standalone_links(archive_name: str, prefix: str, members: dict[str, bytes]) -> None:
    member_set = set(members)
    for entry_rel in ('SKILL.md', 'WORKFLOW.md'):
        full_key = f'{prefix}/{entry_rel}'
        if full_key not in members:
            continue
        text = members[full_key].decode('utf-8')
        for rel in _MD_LINK_RE.findall(text):
            if rel.startswith(('http://', 'https://', 'mailto:')):
                continue
            target = f'{prefix}/{rel.lstrip("./")}'
            if target not in member_set:
                raise ValueError(f'Broken relative link in {archive_name}:{full_key} -> {rel}')
        for rel in _REPO_REF_RE.findall(text):
            if rel.startswith('references/'):
                target = f'{prefix}/{rel}'
                if target not in member_set:
                    raise ValueError(f'Missing bundled reference in {archive_name}:{full_key} -> {rel}')
            elif entry_rel == 'SKILL.md' and not archive_name.startswith('sirag-antigravity'):
                raise ValueError(f'Standalone {archive_name}:{full_key} references unbundled repo path: {rel}')


def verify(directory, repo):
    root = Path(directory).resolve(strict=True)
    checkout = Path(repo).resolve(strict=True)
    manifest_path = safe(checkout, 'plugins/full-bundle-files.json')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    ref_files = {r: r for r in manifest if r.startswith('references/') and r.endswith('.md') and r != 'references/README.md'}
    packages = {
        'sirag-standalone-dev.zip': {'SKILL.md': 'standalone/SKILL.md', 'NOTICE.md': 'NOTICE.md', **ref_files},
        'sirag-framework-dev.zip': {path: path for path in manifest},
    }
    results = []
    for name, sources in packages.items():
        expected = {f'sirag/{dest}': canonical_bytes(safe(checkout, src), src) for dest, src in sources.items()}
        with zipfile.ZipFile(root / name) as archive:
            names = archive.namelist()
            if len(names) != len(expected) or set(names) != set(expected):
                raise ValueError(f'Unexpected archive contents: {name}')
            for path, data in expected.items():
                if archive.getinfo(path).file_size != len(data) or archive.read(path) != data:
                    raise ValueError(f'Archive bytes differ from the verified source: {name}: {path}')
            if b'Scientific Intelligence for Research and Analysis in Geography' not in expected['sirag/SKILL.md']:
                raise ValueError(f'SIRAG identity missing: {name}')
            if name == 'sirag-standalone-dev.zip':
                verify_no_broken_standalone_links(name, 'sirag', expected)
            if name == 'sirag-framework-dev.zip':
                with tempfile.TemporaryDirectory() as temp:
                    archive.extractall(temp)
                    check_framework_fixture(Path(temp) / 'sirag')
        results.append({
            'archive': name, 'entries': len(names), 'status': 'PASS_ISOLATED_STRUCTURE_AND_CORE_FIXTURE',
            'host_install': 'NOT_RUN',
        })
    print(json.dumps(results, indent=2))
    return results


def check_framework_fixture(package):
    node_tests = subprocess.run(
        ['node', 'scripts/run_node_tests.mjs'], cwd=package, capture_output=True, encoding='utf-8',
        env={**os.environ, 'SIRAG_PYTHON': sys.executable}, timeout=120,
    )
    if node_tests.returncode:
        raise ValueError('Packaged Node suite failed:\n' + '\n'.join(node_tests.stdout.splitlines()[-40:]) + node_tests.stderr)
    subprocess.run(
        [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_build_skill_bundle.py'],
        cwd=package, check=True, capture_output=True, encoding='utf-8', timeout=120,
    )

def verify_platform_built(directory, repo):
    """Verify all freshly built platform skill archives in the output directory."""
    root = Path(directory).resolve(strict=True)
    checkout = Path(repo).resolve(strict=True)
    cache = _standalone_ref_cache(checkout)
    profiles = json.loads((checkout / 'plugins/platforms.json').read_text(encoding='utf-8'))
    results = []
    for profile in profiles:
        host = profile['id']
        name = 'sirag-' + host + '-dev.zip'
        prefix = profile['staging_path']
        archive_path = root / name
        if not archive_path.is_file():
            raise ValueError(f'Missing built platform archive: {name}')
        expected = {prefix + '/' + dest: cache[src] for dest, src in skill_sources(host, cache).items()}
        with zipfile.ZipFile(archive_path) as z:
            names = z.namelist()
            if len(names) != len(expected) or set(names) != set(expected) or z.testzip() is not None:
                raise ValueError(f'Built platform ZIP integrity failure: {name}')
            for entry, data in expected.items():
                if z.getinfo(entry).file_size != len(data) or z.read(entry) != data:
                    raise ValueError(f'Built platform archive bytes differ from verified source: {name}: {entry}')
        verify_no_broken_standalone_links(name, prefix, expected)
        results.append({
            'archive': name,
            'entries': len(expected),
            'status': 'PASS_BUILT_PLATFORM_CANONICAL_BYTES',
            'host_install': 'NOT_RUN',
        })
    return results


def inspect_tracked(repo):
    """Inspect ALL tracked platform archives in plugins/packages without stopping on the first mismatch."""
    root = Path(repo).resolve(strict=True)
    packages = root / 'plugins/packages'
    cache = _standalone_ref_cache(root)
    frontmatter = cache['standalone/SKILL.md'].decode('utf-8').split('---', 2)[1].splitlines()
    descriptions = [line.removeprefix('description: ').strip('"') for line in frontmatter if line.startswith('description: ')]
    if 'name: sirag' not in frontmatter or len(descriptions) != 1 or not 1 <= len(descriptions[0]) <= 200:
        raise ValueError('Portable skill metadata must fit the Claude custom skill upload limit')

    profiles = json.loads((root / 'plugins/platforms.json').read_text(encoding='utf-8'))
    expected_names = {'sirag-' + p['id'] + '-dev.zip' for p in profiles}
    actual_names = {p.name for p in packages.glob('*.zip')}
    inventory_missing = sorted(expected_names - actual_names)
    inventory_extra = sorted(actual_names - expected_names)

    published_checksums = (packages / 'SHA256SUMS').read_text(encoding='ascii').splitlines() if (packages / 'SHA256SUMS').is_file() else []
    actual_checksums = [
        f"{hashlib.sha256((packages / name).read_bytes()).hexdigest()}  {name}"
        for name in sorted(expected_names)
        if (packages / name).is_file()
    ]
    checksums_match = (published_checksums == actual_checksums)

    results = []
    diffs = []
    for profile in profiles:
        host = profile['id']
        name = 'sirag-' + host + '-dev.zip'
        prefix = profile['staging_path']
        archive_path = packages / name
        if not archive_path.is_file():
            diffs.append({'archive': name, 'entry': None, 'issue': 'MISSING_TRACKED_ARCHIVE'})
            results.append({'archive': name, 'status': 'MISSING_TRACKED_ARCHIVE', 'host_install': 'NOT_RUN'})
            continue
        source_map = skill_sources(host, cache)
        expected = {prefix + '/' + dest: (src, cache[src]) for dest, src in source_map.items()}
        archive_diffs = []
        with zipfile.ZipFile(archive_path) as z:
            names = z.namelist()
            bad_member = z.testzip()
            if bad_member is not None:
                archive_diffs.append({'archive': name, 'entry': bad_member, 'issue': 'CORRUPT_ZIP_MEMBER'})
            missing_entries = sorted(set(expected) - set(names))
            extra_entries = sorted(set(names) - set(expected))
            for entry in missing_entries:
                src, data = expected[entry]
                archive_diffs.append({
                    'archive': name, 'entry': entry, 'canonical_source': src, 'issue': 'MISSING_ENTRY',
                    'canonical_sha256': hashlib.sha256(data).hexdigest(), 'archive_sha256': None,
                    'canonical_bytes': len(data), 'archive_bytes': None, 'crlf_only_diff': False,
                })
            for entry in extra_entries:
                archive_diffs.append({'archive': name, 'entry': entry, 'issue': 'EXTRA_ENTRY'})
            order_mismatch = (set(names) == set(expected) and names != list(expected.keys()))
            for entry, (src, exp_data) in expected.items():
                if entry not in names:
                    continue
                act_data = z.read(entry)
                if act_data != exp_data:
                    crlf_only = (act_data.replace(b'\r\n', b'\n') == exp_data)
                    archive_diffs.append({
                        'archive': name,
                        'entry': entry,
                        'canonical_source': src,
                        'issue': 'CRLF_ONLY_DIFF' if crlf_only else 'STALE_CANONICAL_BYTES',
                        'canonical_sha256': hashlib.sha256(exp_data).hexdigest(),
                        'archive_sha256': hashlib.sha256(act_data).hexdigest(),
                        'canonical_bytes': len(exp_data),
                        'archive_bytes': len(act_data),
                        'crlf_only_diff': crlf_only,
                        'zip_order_mismatch': order_mismatch,
                    })
        diffs.extend(archive_diffs)
        results.append({
            'archive': name,
            'archive_sha256': hashlib.sha256(archive_path.read_bytes()).hexdigest(),
            'status': 'PASS_TRACKED_CANONICAL_BYTES' if not archive_diffs else 'BLOCKED_TRACKED_SYNC',
            'stale_entries': len(archive_diffs),
            'host_install': 'NOT_RUN',
        })

    synced = (not inventory_missing and not inventory_extra and checksums_match and not diffs)
    return {
        'status': 'PASS_TRACKED_CANONICAL_BYTES' if synced else 'BLOCKED_TRACKED_SYNC',
        'tracked_archives_checked': len(profiles),
        'stale_archives_count': sum(1 for r in results if r['status'] != 'PASS_TRACKED_CANONICAL_BYTES'),
        'stale_entries_count': len(diffs),
        'inventory_missing': inventory_missing,
        'inventory_extra': inventory_extra,
        'checksums_match_tracked_zips': checksums_match,
        'policy_ref': 'P13 §0.2 (B-24): replacing tracked plugins/packages/*.zip requires explicit owner publish authorization.',
        'archives': results,
        'diffs': diffs,
    }


def verify_tracked(repo):
    report = inspect_tracked(repo)
    if report['inventory_missing'] or report['inventory_extra']:
        raise ValueError(f"Tracked package inventory mismatch: missing={report['inventory_missing']} extra={report['inventory_extra']}")
    if not report['checksums_match_tracked_zips']:
        raise ValueError('Tracked package SHA-256 list differs from the archive files')
    if report['diffs']:
        first = report['diffs'][0]
        stale_names = sorted({d['archive'] for d in report['diffs']})
        raise ValueError(
            f"Stale canonical skill bytes across {len(stale_names)}/{report['tracked_archives_checked']} tracked archives "
            f"(first: {first['archive']}:{first.get('entry')}): {', '.join(stale_names)}"
        )
    return report['archives']


def verify_native(directory, repo):
    """Start each exact packaged server from an unrelated workspace."""
    root = Path(repo).resolve(strict=True)
    names = json.loads((root/'plugins/full-bundle-files.json').read_text(encoding='utf-8'))
    cache = {name: canonical_bytes(safe(root, name), name) for name in names}
    results = []
    for host, (config_file, root_variable) in PROFILES.items():
        prefix = f'sirag-{host}-plugin'
        filename = prefix + '-dev.zip'
        expected = native_files(host, cache)
        with tempfile.TemporaryDirectory(prefix='sirag plugin check ') as d, zipfile.ZipFile(Path(directory)/filename) as archive:
            paths = {f'{prefix}/{name}' for name in expected}
            if set(archive.namelist()) != paths or len(archive.namelist()) != len(paths) or archive.testzip() is not None:
                raise ValueError(f'Native plugin inventory failed for {host}')
            if any(archive.read(f'{prefix}/{name}') != data for name, data in expected.items()):
                raise ValueError(f'Native plugin bytes differ from verified sources for {host}')
            if host == 'claude-code':
                commands = {name for name in paths if name.startswith(f'{prefix}/commands/')}
                if commands != {f'{prefix}/commands/sirag.md', f'{prefix}/commands/sirag-review.md'}:
                    raise ValueError('Claude plugin needs both sirag.md and sirag-review.md commands beside the canonical skill')
            archive.extractall(d)
            package = Path(d)/prefix
            config = json.loads((package/config_file).read_text(encoding='utf-8'))
            server = config['mcpServers']['sirag']
            if server['command'] != 'node' or server['args'] != [f'{root_variable}/{SERVER_PATH}']:
                raise ValueError(f'Unexpected native server command for {host}')
            script = server['args'][0].replace(root_variable, str(package), 1)
            project = Path(d)/'Authorized Project'
            folder = project/'references'
            folder.mkdir(parents=True)
            (folder/'fixture.txt').write_text('Synthetic local reference.\n', encoding='utf-8')
            outside = Path(d)/'outside'
            outside.mkdir()

            calls = [
                ('initialize', {'protocolVersion':'2024-11-05'}),
                ('tools/list', {}),
                ('tools/call', {'name':'sirag_discover_data_sources', 'arguments':{'spec':{'topics':['elevation']}}}),
                ('tools/call', {'name':'sirag_read_source_folder', 'arguments':{'folder':'references','read_authorized':True}}),
                ('tools/call', {'name':'sirag_read_source_folder', 'arguments':{'folder':'../outside','read_authorized':True}}),
                ('tools/call', {'name':'sirag_lookup_knowledge', 'arguments':{'query':{
                    'language':'ar-EG', 'rhetorical_function':'disambiguate-pronunciation', 'permitted_source_ids':['B07'],
                }}}),
                ('tools/call', {'name':'sirag_diacritize_arabic', 'arguments':{'text':'يعد البعد المكاني مؤشرا.', 'operation':'ADD', 'mode':'D1'}}),
                ('tools/call', {'name':'sirag_translate_audit', 'arguments':{'source_text':'Cairo 31.2 °C and Luxor 21.3 °C.', 'target_text':'سجلت القاهرة 21.3 °C والأقصر 31.2 °C.', 'direction':'en-ar'}}),
                ('tools/call', {'name':'sirag_benchmark_status', 'arguments':{'check_gate':'gold_release', 'task':'both'}}),
                ('tools/call', {'name': 'sirag_geolex_lookup', 'arguments': {'query': 'Miocene', 'geology_track': 'G-04'}}),
                ('tools/call', {'name': 'sirag_resolve_entity', 'arguments': {'query': 'القاهرة', 'context_type': 'place', 'hint_country': 'FR'}}),
                ('tools/call', {'name': 'sirag_compute_equation', 'arguments': {
                    'equation_id': 'smr-standardized-mortality', 'variables': {'observed_cases': 25, 'expected_cases': 15},
                }}),
                ('tools/call', {'name': 'sirag_domain_qa', 'arguments': {
                    'mode': 'claims', 'text': 'GBIF presence-only points prove true abundance.',
                }}),
            ]
            requests = [{'jsonrpc':'2.0','method':method,'params':params,'id':index} for index,(method,params) in enumerate(calls)]
            result = subprocess.run(
                ['node',script], cwd=d, input=''.join(json.dumps(row)+'\n' for row in requests),
                capture_output=True, encoding='utf-8', timeout=30, check=True,
                env={**os.environ,'SIRAG_WORKSPACE_ROOT':str(project),'SIRAG_PYTHON':sys.executable,
                     'SIRAG_GEOLEX_CACHE_DIR': str(Path(d) / 'cache')},
            )
            replies = {row['id']: row['result'] for row in map(json.loads,result.stdout.splitlines())}
            tools = {tool['name'] for tool in replies[1]['tools']}
            required_tools = {
                'sirag_advisory_session',
                'sirag_apply_advisory_edits',
                'sirag_audit_academic_evidence',
                'sirag_audit_academic_text',
                'sirag_audit_long_pdf',
                'sirag_audit_source_report',
                'sirag_benchmark_status',
                'sirag_build_formatted_docx',
                'sirag_compute_equation',
                'sirag_data_source_product',
                'sirag_diacritize_arabic',
                'sirag_discover_data_sources',
                'sirag_discover_geodata',
                'sirag_discover_literature',
                'sirag_domain_qa',
                'sirag_examiner_review',
                'sirag_export_provenance',
                'sirag_export_references',
                'sirag_extract_task_contract',
                'sirag_geo_capabilities',
                'sirag_geo_execute',
                'sirag_geo_plan',
                'sirag_geo_post_run_validate',
                'sirag_geolex_lookup',
                'sirag_lookup_knowledge',
                'sirag_multi_layer_review',
                'sirag_numeric_consistency',
                'sirag_plan_page_budget',
                'sirag_read_source_folder',
                'sirag_reduce_content',
                'sirag_repair_academic_numbering',
                'sirag_resolve_entity',
                'sirag_review_flow',
                'sirag_review_manuscript',
                'sirag_review_reporting',
                'sirag_search_methods',
                'sirag_session_charter',
                'sirag_similarity_audit',
                'sirag_source_learning_plan',
                'sirag_supervision',
                'sirag_term_consistency',
                'sirag_translate_audit',
                'sirag_translation_memory',
                'sirag_verify_claim_support',
                'sirag_verify_reference',
            }
            if (replies[0]['protocolVersion'] != '2024-11-05' or required_tools != tools
                    or len(tools) != len(replies[1]['tools'])):
                raise ValueError(f'Native plugin handshake failed for {host}')
            discovery = json.loads(replies[2]['content'][0]['text'])
            inventory = json.loads(replies[3]['content'][0]['text'])
            denied = json.loads(replies[4]['content'][0]['text'])
            if (replies[2]['isError'] or discovery.get('local',[{}])[0].get('topic') != 'elevation' or
                    replies[3]['isError'] or [file['path'] for file in inventory['files']] != ['fixture.txt'] or
                    not replies[4]['isError'] or 'escapes authorized workspace' not in denied.get('error','')):
                raise ValueError(f'Native plugin workspace or lookup failed for {host}')
            knowledge = json.loads(replies[5]['content'][0]['text'])
            expected_reference_ids = {'REF-AR-SELECTIVE-DIACRITICS', 'REF-AR-PLACE-NAME-DIACRITICS'}
            if (replies[5]['isError'] or knowledge.get('auto_apply') is not False or
                    {row['rule_id'] for row in knowledge.get('reference_guidance', [])} != expected_reference_ids):
                raise ValueError(f'Native plugin reference guidance failed for {host}')
            dia_out = json.loads(replies[6]['content'][0]['text'])
            tr_out = json.loads(replies[7]['content'][0]['text'])
            bench_out = json.loads(replies[8]['content'][0]['text'])
            if (replies[6]['isError'] or 'يُعَدّ' not in dia_out.get('output_text', '') or
                    replies[7]['isError'] or tr_out.get('s7_status') != 'FAIL' or
                    replies[8]['isError'] or bench_out.get('gate_check', {}).get('status') != 'BLOCKED'):
                raise ValueError(f'Native plugin TR/DIA/Benchmark check failed for {host}')
            if any(replies[index]['isError'] for index in range(9, 13)):
                raise ValueError(f'Native plugin geography tool failed for {host}')
            lookup, place, equation, qa = (json.loads(replies[index]['content'][0]['text']) for index in range(9, 13))
            if (not lookup.get('count') or place.get('status') != 'UNVERIFIED_ABSTAIN'
                    or not math.isclose(equation.get('value', 0), 25 / 15)
                    or not any(finding.get('gate_id') == 'H-A14' for finding in qa.get('findings', []))):
                raise ValueError(f'Native plugin geography result mismatch for {host}')
            results.append({'archive':filename,'status':'PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME',
                            'tools_listed': len(tools), 'tool_calls': len(calls) - 2, 'host_install':'NOT_RUN'})
    return results

if __name__=='__main__':
    p=argparse.ArgumentParser(description='Verify fresh built archives and/or tracked plugins/packages sync.')
    p.add_argument('directory', nargs='?', default=None, help='Output directory containing freshly built archives')
    p.add_argument('--native', action='store_true', help='Also verify native MCP plugin archives')
    p.add_argument('--built-only', action='store_true', help='Verify fresh build integrity only (all built archives)')
    p.add_argument('--tracked-only', action='store_true', help='Inspect tracked plugins/packages/*.zip sync only (full diff report)')
    p.add_argument('--report-json', type=Path, default=None, help='Optional path to write structured gate report JSON')
    a=p.parse_args()
    checkout=Path(__file__).resolve().parents[1]

    report = {
        'fresh_build_integrity': 'NOT_RUN',
        'tracked_artifact_sync': 'NOT_RUN',
        'release_publish_authorization': 'BLOCKED_POLICY_P13_0_2',
        'fresh_archives': [],
        'tracked_report': None,
    }
    exit_code = 0

    if not a.tracked_only:
        if not a.directory:
            p.error('directory is required unless --tracked-only is set')
        core_res = verify(a.directory, checkout)
        plat_res = verify_platform_built(a.directory, checkout)
        print(json.dumps(plat_res, indent=2))
        native_res = verify_native(a.directory, checkout) if a.native else []
        if native_res:
            print(json.dumps(native_res, indent=2))
        report['fresh_archives'] = core_res + plat_res + native_res
        report['fresh_build_integrity'] = 'PASS'

    if not a.built_only and (checkout / '.git').exists():
        tracked = inspect_tracked(checkout)
        report['tracked_report'] = tracked
        report['tracked_artifact_sync'] = tracked['status']
        print(json.dumps(tracked, indent=2))
        if tracked['status'] != 'PASS_TRACKED_CANONICAL_BYTES':
            exit_code = 1

    if a.report_json:
        a.report_json.parent.mkdir(parents=True, exist_ok=True)
        a.report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    if exit_code != 0:
        tracked = report['tracked_report'] or {}
        first = (tracked.get('diffs') or [{}])[0]
        sys.stderr.write(
            f"BLOCKED_TRACKED_SYNC: {tracked.get('stale_archives_count', 0)}/{tracked.get('tracked_archives_checked', 0)} "
            f"tracked archives differ from canonical bytes (first: {first.get('archive')}:{first.get('entry')}). "
            f"Policy: {tracked.get('policy_ref')}\n"
        )
        raise SystemExit(exit_code)

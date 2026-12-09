"""Verify generated framework and standalone in isolated directories (not host install)."""
import argparse,hashlib,json,math,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
from build_skill_bundle import canonical_bytes, safe
from native_plugin_profiles import ANTIGRAVITY_SKILL_PATH, PROFILES, SERVER_PATH, native_files, skill_sources

def verify(directory, repo):
    root = Path(directory).resolve(strict=True)
    checkout = Path(repo).resolve(strict=True)
    manifest_path = safe(checkout, 'plugins/full-bundle-files.json')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    packages = {
        'sirag-standalone-dev.zip': {'SKILL.md': 'standalone/SKILL.md', 'NOTICE.md': 'NOTICE.md'},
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

def verify_tracked(repo):
    root=Path(repo).resolve(strict=True); packages=root/'plugins/packages'
    cache = {name: canonical_bytes(safe(root, name), name) for name in ('standalone/SKILL.md', 'NOTICE.md', ANTIGRAVITY_SKILL_PATH)}
    frontmatter = cache['standalone/SKILL.md'].decode('utf-8').split('---', 2)[1].splitlines()
    descriptions = [line.removeprefix('description: ').strip('"') for line in frontmatter if line.startswith('description: ')]
    if 'name: sirag' not in frontmatter or len(descriptions) != 1 or not 1 <= len(descriptions[0]) <= 200:
        raise ValueError('Portable skill metadata must fit the Claude custom skill upload limit')
    profiles=json.loads((root/'plugins/platforms.json').read_text(encoding='utf-8'))
    expected_names={'sirag-'+p['id']+'-dev.zip' for p in profiles}
    if {p.name for p in packages.glob('*.zip')}!=expected_names:raise ValueError('Tracked package inventory mismatch')
    published_checksums = (packages / 'SHA256SUMS').read_text(encoding='ascii').splitlines()
    actual_checksums = [f"{hashlib.sha256((packages / name).read_bytes()).hexdigest()}  {name}" for name in sorted(expected_names)]
    if published_checksums != actual_checksums:
        raise ValueError('Tracked package SHA-256 list differs from the archive files')
    results=[]
    for profile in profiles:
        host=profile['id'];name='sirag-'+host+'-dev.zip';prefix=profile['staging_path']
        with zipfile.ZipFile(packages/name) as z:
            expected={prefix+'/'+dest:cache[src] for dest,src in skill_sources(host,cache).items()}
            if len(z.namelist())!=len(expected) or set(z.namelist())!=set(expected) or z.testzip() is not None:raise ValueError('Tracked ZIP integrity failure: '+name)
            if any(z.read(n)!=data for n,data in expected.items()):raise ValueError('Stale canonical skill bytes: '+name)
        results.append({'archive':name,'status':'PASS_TRACKED_CANONICAL_BYTES','host_install':'NOT_RUN'})
    return results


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
                'sirag_geolex_lookup',
                'sirag_lookup_knowledge',
                'sirag_multi_layer_review',
                'sirag_numeric_consistency',
                'sirag_plan_page_budget',
                'sirag_read_source_folder',
                'sirag_repair_academic_numbering',
                'sirag_resolve_entity',
                'sirag_review_flow',
                'sirag_review_manuscript',
                'sirag_review_reporting',
                'sirag_search_methods',
                'sirag_session_charter',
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
    p=argparse.ArgumentParser();p.add_argument('directory');p.add_argument('--native',action='store_true')
    p.add_argument('--built-only', action='store_true', help='Check the fresh artifacts before the platform archives are refreshed')
    a=p.parse_args()
    checkout=Path(__file__).resolve().parents[1]
    verify(a.directory, checkout)
    if not a.built_only and (checkout/'.git').exists():print(json.dumps(verify_tracked(checkout),indent=2))
    if a.native:print(json.dumps(verify_native(a.directory,checkout),indent=2))

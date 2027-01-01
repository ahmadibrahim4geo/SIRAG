"""Verify staged archives and smoke-test their extracted local runtimes."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from build_lra_bundles import sha, verified_zip


def smoke(launcher, command, spec=None):
    node = shutil.which('node')
    if not node:
        raise RuntimeError('Node runtime unavailable')
    args = [node, str(launcher), command]
    if spec is not None:
        args.append('-')
    result = subprocess.run(args, input=json.dumps(spec, ensure_ascii=False) if spec is not None else '',
                            encoding='utf-8', capture_output=True, check=True, timeout=55,
                            env={**os.environ, 'LRA_PYTHON': sys.executable})
    return json.loads(result.stdout)


def check(output):
    manifest = json.loads((output / 'MANIFEST.json').read_text(encoding='utf-8'))
    packages = {}
    with tempfile.TemporaryDirectory(prefix='lra-clean-install-') as temp:
        workspace = Path(temp)
        sources = workspace / 'sources'
        sources.mkdir()
        (sources / 'fixture.md').write_text('أدلة تعليمية أصلية لاختبار الحزمة.\n', encoding='utf-8')
        for name, expected in manifest['packages'].items():
            if Path(name).name != name or '\\' in name or not name.endswith('.zip'):
                raise ValueError('Unsafe archive name: ' + name)
            archive = output / name
            if sha(archive.read_bytes()) != expected['sha256']:
                raise ValueError('Archive SHA mismatch')
            verified_zip(archive, expected['members'])
            stage = workspace / archive.stem
            with zipfile.ZipFile(archive) as package:
                package.extractall(stage)
            integrated = name.startswith('sirag-framework-with-lra-')
            root = stage / ('sirag/integrations/literature-review-assistant' if integrated else 'literature-review-assistant')
            cli = root / 'scripts/lra.mjs'
            project = json.loads((root / 'assets/protocol.json').read_text(encoding='utf-8'))
            if smoke(cli, 'init', project)['status'] != 'PASS':
                raise ValueError('Protocol CLI smoke test failed')
            db = str(workspace / (archive.stem + '.sqlite'))
            contract = {'source_policy': 'PROVIDED_ONLY', 'network_policy': 'DENY', 'mode': 'EXECUTE_LOCAL',
                        'source_root': str(sources), 'index_path': db,
                        'permissions': {'read': True, 'extract': True, 'index': True, 'write': True}}
            inventory = smoke(cli,'inventory',{'contract':contract,
                              'spec':{'root':str(sources),'custody_id':'package-smoke','include_text':True}})
            indexed = smoke(cli,'index',{'contract':contract,'spec':{'database': db,'manifest':inventory}})
            found = smoke(cli,'query',{'contract':contract,'spec':{'database': db,'query':'ادلة تعليمية'}})
            if indexed['inserted'] != 1 or len(found['results']) != 1 or found['results'][0]['locator'] != 'line 1':
                raise ValueError('Runtime FTS smoke test failed')
            evidence = {'sha256': expected['sha256'], 'members': len(expected['members']),
                        'protocol': 'PASS', 'local_custody_and_arabic_fts':'PASS'}
            fixture = subprocess.run(
                ['node', '--input-type=module', '-e',
                 'const {literatureThemeFixture} = await import(process.argv[1]); '
                 'console.log(JSON.stringify(literatureThemeFixture()));',
                 (root / 'tests/fixtures.mjs').as_uri()],
                check=True, capture_output=True, encoding='utf-8', timeout=15,
            )
            theme = json.loads(fixture.stdout)
            reviewed = smoke(cli, 'theme', {'spec': theme})
            if reviewed['status'] != 'PASS' or reviewed['decision']['kind'] != 'validate-locally':
                raise ValueError('Packaged literature theme failed')
            theme['draft_text'] = reviewed['paragraph']['text'] + ' The method transfers to every region.'
            blocked = smoke(cli, 'theme', {'spec': theme})
            if blocked['status'] != 'PARTIAL' or blocked['markdown'] is not None:
                raise ValueError('Packaged theme accepted an unregistered finding')
            evidence['literature_theme_and_draft_gate'] = 'PASS'
            del theme['draft_text']
            project_folder = stage / 'researcher-project'
            project_folder.mkdir()
            project_root = str(project_folder.resolve())
            packaged = smoke(cli, 'theme', {'spec': theme, 'package': {'project_root': project_root,
                'contract': {'project_root': project_root, 'mode': 'EXECUTE_LOCAL', 'network_policy': 'DENY',
                             'source_policy': 'PROVIDED_ONLY', 'permissions': {'write': True}}}})
            delivery = project_folder / packaged['package']['folder']
            receipt = json.loads((delivery / 'manifest.json').read_text(encoding='utf-8'))
            record = json.loads((delivery / 'review-record.json').read_text(encoding='utf-8'))
            basemap = record['geography']['basemap']
            if 'index.html' not in receipt['files'] or any(sha((delivery / name).read_bytes()) != digest
                                                             for name, digest in receipt['files'].items()):
                raise ValueError('Packaged literature deliverable failed manifest verification')
            if (basemap['initial_view'] != 'world' or not basemap['source'].startswith('Natural Earth')
                    or len(basemap['features']) != 177 or not basemap['rivers'] or not basemap['lakes']
                    or record['geography']['issues']):
                raise ValueError('Packaged offline world basemap failed')
            evidence['researcher_package'] = 'PASS'
            evidence['offline_world_basemap'] = 'PASS'
            if integrated:
                result = smoke(cli,'sirag-inspect')
                expected_hashes = json.loads((root/'schemas/sirag-mcp-lock.json').read_text(encoding='utf-8'))
                if result['hashes'] != expected_hashes:
                    raise ValueError('Integrated package MCP schema lock differs')
                evidence.update(mcp='PASS', server=result['server'], tools=result['overall_tools'])
            packages[name] = evidence
    return packages


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    print(json.dumps(check(parser.parse_args().directory), indent=2, ensure_ascii=False))

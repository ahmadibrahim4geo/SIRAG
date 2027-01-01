"""Build and verify standalone LRA and the canonical integrated SIRAG framework locally."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

from build_skill_bundle import ROOT, SECRET, ZIP_TIMESTAMP, build, canonical_bytes, safe

EXTENSION = 'integrations/literature-review-assistant'
RELEASE = json.loads(safe(ROOT, EXTENSION + '/assets/version.json').read_text(encoding='utf8'))
VERSION = RELEASE['version']
DEPENDENCIES = (
    'core/scope-contracts/policy-v10.json',
    'core/scope-contracts/policy-v10.mjs',
    'scripts/academic_docx.py',
    'scripts/academic_docx_styles.py',
    'scripts/core.mjs',
    'scripts/create_academic_docx.py',
    'scripts/crossref.mjs',
    'scripts/csl_processor.mjs',
    'scripts/docx_review.py',
    'scripts/extract_style_profile.py',
    'scripts/references.mjs',
    'scripts/research.mjs',
    'scripts/research_io.py',
    'scripts/rigor_to_docx.py',
    'scripts/source_index_and_ocr.py',
    'scripts/systematic_review_flow.mjs',
    'templates/academic-documents/profiles.json',
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verified_zip(file, expected=None):
    result = {}
    with zipfile.ZipFile(file) as archive:
        for item in archive.infolist():
            spelling = item.filename
            if (spelling in result or '\\' in spelling or ':' in spelling or
                    any(part.lower() in ('', '.', '..', '__pycache__', '.env', 'credentials', '.git') for part in spelling.split('/')) or
                    spelling.endswith(('.pyc', '.pyd', '.dll', '.exe')) or (item.external_attr >> 16) & 0o170000 == 0o120000):
                raise ValueError('Unexpected archive member: ' + spelling)
            data = archive.read(item)
            if SECRET.search(data):
                raise ValueError('Potential secret in ' + spelling)
            result[spelling] = sha(data)
    if expected is not None and result != expected:
        raise ValueError('Archive manifest mismatch')
    return result


def build_lra(output):
    allowlist = json.loads(safe(ROOT, 'plugins/full-bundle-files.json').read_text(encoding='utf8'))
    sources = sorted(path for path in allowlist if path.startswith(EXTENSION + '/'))
    if not sources or EXTENSION + '/SKILL.md' not in sources:
        raise ValueError('The canonical framework allowlist must include LRA')
    if output.exists() or not output.parent.is_dir():
        raise ValueError('Use a new output directory with an existing parent')
    entries = {name.removeprefix(EXTENSION + '/'): name for name in sources}
    entries.update({'runtime/' + name: name for name in DEPENDENCIES})
    entries['LICENSE'] = 'LICENSE'
    output.mkdir()
    standalone = output / ('literature-review-assistant-' + VERSION + '.zip')
    contents = {}
    with zipfile.ZipFile(standalone, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, source in sorted(entries.items()):
            data = canonical_bytes(safe(ROOT, source), name)
            if SECRET.search(data):
                raise ValueError('Potential secret in ' + source)
            target = 'literature-review-assistant/' + name
            info = zipfile.ZipInfo(target, ZIP_TIMESTAMP)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            contents[target] = sha(data)
    verified_zip(standalone, contents)
    with tempfile.TemporaryDirectory(dir=output) as temporary:
        build(temporary)
        canonical = Path(temporary) / 'sirag-framework-dev.zip'
        framework = output / ('sirag-framework-with-lra-' + VERSION + '.zip')
        canonical.replace(framework)
    integrated_members = verified_zip(framework)
    for source in sources:
        if integrated_members.get('sirag/' + source) != sha(canonical_bytes(safe(ROOT, source), source)):
            raise ValueError('Integrated archive differs from LRA source: ' + source)
    packages = {path.name: {'sha256': sha(path.read_bytes()), 'bytes': path.stat().st_size, 'members': members} for path, members in [
        (standalone, contents), (framework, integrated_members),
    ]}
    manifest = {'lra_version': VERSION, 'verification_scope': RELEASE.get('verification_scope'), 'packages': packages}
    (output / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    (output / 'SHA256SUMS').write_text(''.join(f'{entry["sha256"]}  {name}\n' for name, entry in packages.items()), encoding='ascii')
    return {name: {'sha256': row['sha256'], 'members': len(row['members']), 'bytes': row['bytes']} for name, row in packages.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='New destination directory')
    print(json.dumps(build_lra(parser.parse_args().out), indent=2))

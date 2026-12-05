import json,sys,tempfile,unittest,zipfile,hashlib
import os
import subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_skill_bundle import build,root_skill
from check_skill_archives import verify
class BundleTests(unittest.TestCase):
    def setup_repo(self,root):
        def write(n,s):
            p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
        skills=[f'skill-{i}' for i in range(61)]
        source='# Scientific Intelligence for Research and Analysis in Geography\n'+'\n'.join(f'- **{n}** — fixture' for n in skills)+'\n## Capability limits\nThis standalone skill supplies test guidance.\n'
        write('standalone/SKILL.md',source);write('SKILL.md',root_skill(source));write('NOTICE.md','fixture')
        names=['SKILL.md','standalone/SKILL.md','NOTICE.md','plugins/platforms.json','plugins/full-bundle-files.json','knowledge/sample.jsonl']
        write('knowledge/sample.jsonl','{"id":"1"}\n')
        write('plugins/platforms.json',json.dumps([{'id':'portable','staging_path':'sirag'},{'id':'codex','staging_path':'.agents/skills/sirag'}]))
        for n in skills:
            p=f'skills/{n}/SKILL.md';write(p,'fixture');names.append(p)
        write('plugins/full-bundle-files.json',json.dumps(names));return names
    def test_build_integrity_and_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);root=p/'repo';root.mkdir();names=self.setup_repo(root);out=p/'dist';r=build(out,root)
            self.assertEqual(len(r),4)
            for x in r:self.assertEqual(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest(),x['sha256'])
            with zipfile.ZipFile(out/'sirag-framework-dev.zip') as z:self.assertEqual(len(z.namelist()),len(names));self.assertIsNone(z.testzip())
            rebuilt = build(p / 'dist-rebuilt', root)
            self.assertEqual([entry['sha256'] for entry in r], [entry['sha256'] for entry in rebuilt])
            with self.assertRaises(FileExistsError):build(out,root)

    def test_archive_verifier_checks_source_bytes_before_running_fixtures(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'repo'
            root.mkdir()
            self.setup_repo(root)
            out = Path(directory) / 'dist'
            build(out, root)
            with patch('check_skill_archives.check_framework_fixture') as run_fixture, patch('builtins.print'):
                self.assertEqual(len(verify(out, root)), 2)
                run_fixture.assert_called_once()
                run_fixture.reset_mock()

                filename = out / 'sirag-framework-dev.zip'
                with zipfile.ZipFile(filename) as archive:
                    members = {name: archive.read(name) for name in archive.namelist()}
                members['sirag/knowledge/sample.jsonl'] = b'{"id":"2"}\n'
                with zipfile.ZipFile(filename, 'w') as archive:
                    for name, data in members.items():
                        archive.writestr(name, data)
                with self.assertRaisesRegex(ValueError, r'Archive bytes differ.*sirag/knowledge/sample.jsonl'):
                    verify(out, root)
                run_fixture.assert_not_called()
    def test_secret_and_missing_manifest_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);root=p/'repo';root.mkdir();names=self.setup_repo(root)
            (root/'NOTICE.md').write_text('ghp_'+'x'*40)
            with self.assertRaises(ValueError):build(p/'dist',root)
            self.assertFalse((p/'dist').exists());(root/'NOTICE.md').write_text('fixture')
            (root/'plugins/full-bundle-files.json').write_text(json.dumps(names[:-1]))
            with self.assertRaises(ValueError):build(p/'dist',root)
            self.assertFalse((p/'dist').exists())
    def test_antigravity_stages_the_short_entry_and_exact_full_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'repo';root.mkdir();names=self.setup_repo(root)
            platforms=root/'plugins/platforms.json'
            platform_specs=json.loads(platforms.read_text(encoding='utf-8'))
            prefix='.agents/skills/sirag'
            platform_specs.append({'id':'antigravity','staging_path':prefix})
            platforms.write_text(json.dumps(platform_specs),encoding='utf-8')
            entry_rel='plugins/antigravity/SKILL.md';entry=root/entry_rel
            entry.parent.mkdir(parents=True)
            entry_text='# SIRAG\n[Canonical workflow](WORKFLOW.md)\n'
            entry.write_text(entry_text,encoding='utf-8',newline='\n')
            (root/'plugins/full-bundle-files.json').write_text(json.dumps(names+[entry_rel]),encoding='utf-8')
            out=Path(d)/'dist';build(out,root)
            with zipfile.ZipFile(out/'sirag-antigravity-dev.zip') as archive:
                self.assertEqual(set(archive.namelist()),{f'{prefix}/{name}' for name in ('SKILL.md','WORKFLOW.md','NOTICE.md')})
                self.assertEqual(archive.read(f'{prefix}/SKILL.md'),entry_text.encode())
                canonical=(root/'standalone/SKILL.md').read_bytes().replace(b'\r\n',b'\n')
                self.assertEqual(archive.read(f'{prefix}/WORKFLOW.md'),canonical)
            with zipfile.ZipFile(out/'sirag-codex-dev.zip') as archive:
                self.assertEqual(archive.read(f'{prefix}/SKILL.md'),canonical)
            entry.write_text(entry_text+'ع'*12_000,encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'load limit'):
                build(Path(d)/'oversize',root)
    def test_linked_ancestor_cannot_escape_repository(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            root = p / "repo"
            root.mkdir()
            self.setup_repo(root)
            link = root / "skills" / "skill-0"
            other = p / "outside"
            link.rename(other)
            try:
                link.symlink_to(other,target_is_directory=True)
            except OSError:
                if os.name != "nt":
                    self.skipTest("Directory symlink unavailable")
                # Unprivileged Windows can exercise the directory escape with a junction.
                junction = subprocess.run(
                    ["powershell.exe","-NoProfile","-NonInteractive","-Command",
                     "$ErrorActionPreference = 'Stop'; "
                     "New-Item -ItemType Junction -Path $env:SIRAG_FIXTURE_LINK "
                     "-Target $env:SIRAG_FIXTURE_TARGET | Out-Null"],
                    env={**os.environ,"SIRAG_FIXTURE_LINK":str(link),"SIRAG_FIXTURE_TARGET":str(other)},
                    capture_output=True,timeout=15,check=False,
                )
                if junction.returncode != 0:
                    self.skipTest("Directory symlink and NTFS junction unavailable")
            self.assertEqual(link.resolve(),other.resolve())
            with self.assertRaisesRegex(ValueError,"(?:Symlink excluded|Unsafe).*skill-0"):
                build(p/'dist',root)
            self.assertFalse((p/'dist').exists())
if __name__=='__main__':unittest.main()

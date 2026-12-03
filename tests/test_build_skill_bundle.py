import json,sys,tempfile,unittest,zipfile,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_skill_bundle import build,root_skill
class BundleTests(unittest.TestCase):
    def setup_repo(self,root):
        def write(n,s):
            p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf-8')
        skills=[f'skill-{i}' for i in range(60)]
        source='# Synthetic skill\n'+'\n'.join(f'- **{n}** — fixture' for n in skills)+'\n## Capability limits\nThis standalone skill supplies test guidance.\n'
        write('standalone/SKILL.md',source);write('SKILL.md',root_skill(source));write('NOTICE.md','fixture')
        names=['SKILL.md','standalone/SKILL.md','NOTICE.md','plugins/platforms.json','plugins/full-bundle-files.json']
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
            with self.assertRaises(FileExistsError):build(out,root)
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
    def test_symlink_ancestor_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);root=p/'repo';root.mkdir();self.setup_repo(root);old=root/'skills'/'skill-0';other=p/'outside';old.rename(other)
            try:old.symlink_to(other,target_is_directory=True)
            except OSError:self.skipTest('symlink unavailable')
            with self.assertRaises(ValueError):build(p/'dist',root)
            self.assertFalse((p/'dist').exists())
if __name__=='__main__':unittest.main()

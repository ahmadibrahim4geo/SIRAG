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
    def test_symlink_ancestor_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);root=p/'repo';root.mkdir();self.setup_repo(root);old=root/'skills'/'skill-0';other=p/'outside';old.rename(other)
            try:old.symlink_to(other,target_is_directory=True)
            except OSError:self.skipTest('symlink unavailable')
            with self.assertRaises(ValueError):build(p/'dist',root)
            self.assertFalse((p/'dist').exists())
if __name__=='__main__':unittest.main()

import json
import tempfile
import unittest
from pathlib import Path
from scripts.translation.translation_memory import TranslationMemoryStore

class V10PersistentTMTests(unittest.TestCase):
    def test_new_snapshot_reload_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            first,second=root/"first.json",root/"second.json"
            c={"allowed_actions":["read","run","write"],"forbidden_actions":[],
               "action_approvals":["run","write"],"permissions_v10":{"read_authorized_local":True,"run":True,"write_local":True},
               "project_id_v10":"P","translation_memory_consent_v10":True,
               "input_paths":[str(first)],"output_paths_v10":[str(first),str(second)]}
            tm=TranslationMemoryStore(contract=c)
            tm.add_unit("P","en-ar","Basin","حوض")
            self.assertEqual(tm.save(first)["record_count"],1)
            original=first.read_bytes()
            with self.assertRaises(ValueError):tm.save(first)
            read=TranslationMemoryStore(first,contract=c)
            self.assertEqual(len(read.lookup("Basin","P","en-ar")),1)
            with self.assertRaises(ValueError):read.lookup("Basin","Q","en-ar")
            with self.assertRaises(ValueError):read.export_csv("P")
            with self.assertRaises(ValueError):read.add_unit("Q","en-ar","Other","آخر")
            with self.assertRaises(ValueError):read.save(root/"not-approved.json")
            read.add_unit("P","en-ar","River","نهر")
            self.assertEqual(read.save(second)["record_count"],2)
            self.assertEqual(first.read_bytes(),original)
            self.assertEqual(len(json.loads(second.read_text(encoding="utf-8"))),2)
            c["translation_memory_consent_v10"]=False
            with self.assertRaises(ValueError):read.lookup("Basin","P","en-ar")

    def test_foreign_file_and_git_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            p=root/"foreign.json"
            p.write_text(json.dumps([{"project_id":"Q","direction":"en-ar","source":"X","target":"Y","domain":"general","confidential":False}]))
            c={"allowed_actions":["read","run"],"forbidden_actions":[],"action_approvals":["run"],
               "permissions_v10":{"read_authorized_local":True,"run":True},"project_id_v10":"P",
               "translation_memory_consent_v10":True,"input_paths":[str(p)]}
            with self.assertRaisesRegex(ValueError,"foreign"):TranslationMemoryStore(p,contract=c)
            (root/".git").mkdir()
            with self.assertRaisesRegex(ValueError,"outside Git"):TranslationMemoryStore(p,contract=c)

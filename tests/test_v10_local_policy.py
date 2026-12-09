import unittest
import tempfile
from pathlib import Path
from scripts.v10_local_policy import require_local_actions, require_output_directory, require_translation_memory

class V10LocalPolicyTests(unittest.TestCase):
    def setUp(self):
        self.c = {"allowed_actions":["read","run","write"],"forbidden_actions":[],
                  "action_approvals":["run","write"],"permissions_v10":{"read_authorized_local":True,"run":True,"write_local":True},
                  "project_id_v10":"P","translation_memory_consent_v10":True}

    def test_local_permissions_and_output_scope(self):
        require_local_actions(self.c, ("read","run","write"))
        for change in ({"action_approvals":[]},{"forbidden_actions":["write"]},{"permissions_v10":{"run":"true"}},
                       {"scope_v10":{"scope":"SCOPE-L0","depth":"structural","extent":"document","operation":"ADVISE_ONLY"}}):
            with self.assertRaises(ValueError):
                require_local_actions({**self.c,**change}, ("read","run","write"))
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"out"
            require_output_directory({**self.c,"output_paths_v10":[str(target)]},target)
            with self.assertRaises(ValueError):
                require_output_directory({**self.c,"output_paths_v10":[str(target)]},Path(d)/"other")
            self.assertFalse(target.exists())

    def test_tm_project_and_export(self):
        args={"project_id":"P","units":[{"project_id":"P"}]}
        require_translation_memory(self.c,args)
        for change in ({"project_id":"Q"},{"allow_cross_project":True},{"units":[{"project_id":"Q"}]},{"sub_action":"export_tmx"}):
            with self.assertRaises(ValueError):
                require_translation_memory(self.c,{**args,**change})
        require_translation_memory({**self.c,"translation_memory_export_v10":True},{**args,"sub_action":"export_csv"})

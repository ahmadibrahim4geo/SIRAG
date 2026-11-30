import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))

@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ("docx","lxml")),"Optional Word libraries unavailable")
class AdvisoryApplyTests(unittest.TestCase):
    def test_only_selected_edit(self):
        from docx import Document
        from advisory_apply import apply
        from review_modes import sha
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);s=root/"original.docx";t=root/"fixed.docx"
            doc=Document();doc.add_paragraph("بإرتفاع");doc.add_paragraph("بإرتفاع 20");doc.save(s)
            before=sha(s)
            row={"id":"L1","category":"spelling","locator":"run:0","original":"بإرتفاع","replacement":"بارتفاع","proposal_revision":1,"source_sha256":before}
            with self.assertRaises(ValueError):apply(s,t,[row],"clean")
            with self.assertRaises(ValueError):apply(s,t,[{**row,"source_sha256":"bad"}],"clean",True)
            result=apply(s,t,[row],"clean",True)
            self.assertEqual(result["applied_ids"],["L1"])
            self.assertEqual([p.text for p in Document(t).paragraphs],["بارتفاع","بإرتفاع 20"])
            self.assertEqual(sha(s),before)
            result=apply(s,root/"comments.docx",[row],"comments",True)
            self.assertEqual(result["applied_ids"],[])
            self.assertEqual(result["proposed_or_marked_ids"],["L1"])
if __name__=="__main__":unittest.main()

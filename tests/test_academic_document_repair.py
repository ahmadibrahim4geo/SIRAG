import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import nullcontext
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
WORD_EXE = Path(r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE")

@unittest.skipUnless(all(importlib.util.find_spec(x) for x in ("docx","lxml","PIL")),"Optional document libraries unavailable")
class ExistingRepairTests(unittest.TestCase):
    def fixture(self,path):
        from docx import Document
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from PIL import Image
        d=Document()
        for value in ("فهرس المحتويات","المقدمة .... 99","النتائج .... 88","2. المقدمة","4. النتائج","جدول (9): النتائج","كما يوضح جدول (9).","المصدر: بيانات أصلية 2024"):
            d.add_paragraph(value)
        tab=d.add_table(rows=2,cols=2)
        tab.cell(0,0).text="بيان";tab.cell(1,1).text="12500"
        image=path.parent/"map.png";Image.new("RGB",(20,20),"red").save(image)
        d.add_picture(str(image))
        q=d.add_paragraph("مرجع محمي")
        r=q.add_run()._r
        fld=OxmlElement("w:fldSimple");fld.set(qn("w:instr"),"ADDIN ZOTERO_ITEM fixture");r.addnext(fld)
        d.save(path)

    def plan(self,source):
        from academic_document_repair import inventory
        return {"scope":"numbering-repair","approved":True,"source_sha256":inventory(source)["source_sha256"],
                "headings":[{"index":3,"original":"2. المقدمة","prefix":"2. ","level":1,"id":"intro"},{"index":4,"original":"4. النتائج","prefix":"4. ","level":1,"id":"results"}],
                "captions":[{"index":5,"original":"جدول (9): النتائج","label":"جدول (","prefix":"9","kind":"table","id":"table-a"}],
                "indexes":[{"kind":"contents","rows":[{"index":1,"original":"المقدمة .... 99"},{"index":2,"original":"النتائج .... 88"}]}],
                "references":[{"index":6,"original":"كما يوضح جدول (9).","old":"9","target":"table-a","mode":"number"}]}

    def test_repair_and_preservation(self):
        from academic_document_repair import inventory,repair
        from docx_review import NS,load_main,digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);s=root/"bad.docx";t=root/"fixed.docx";self.fixture(s)
            before=digest(s);report=inventory(s)
            self.assertTrue(any("manual_index_row_candidate" in c["hints"] for c in report["candidates"]))
            self.assertTrue(any("manual_caption_candidate" in c["hints"] for c in report["candidates"]))
            plan=self.plan(s);result=repair(s,t,plan)
            self.assertEqual(result["status"],"PARTIAL")
            self.assertEqual(digest(s),before)
            with zipfile.ZipFile(s) as a,zipfile.ZipFile(t) as b:
                self.assertTrue(all(a.read(n)==b.read(n) for n in a.namelist() if n not in result["changed_parts"]))
                rootxml=load_main(b);fields=rootxml.xpath(".//w:instrText/text()",namespaces=NS)
                for token in ("TOC","SEQ Table","REF SIRAG_"):
                    self.assertTrue(any(token in f for f in fields),token)
                self.assertEqual(len(rootxml.xpath(".//w:pPr/w:numPr",namespaces=NS)),2)
                self.assertEqual(len(rootxml.xpath(".//w:bookmarkStart",namespaces=NS)),3)
                self.assertIn("12500",rootxml.xpath(".//w:tbl//w:t/text()",namespaces=NS))
                self.assertIn("ADDIN ZOTERO_ITEM fixture",rootxml.xpath(".//w:fldSimple/@w:instr",namespaces=NS))
                self.assertIn("المصدر: بيانات أصلية 2024",rootxml.xpath(".//w:t/text()",namespaces=NS))
                self.assertNotIn("المقدمة .... 99",rootxml.xpath(".//w:t/text()",namespaces=NS))
            with self.assertRaises(ValueError):repair(t,Path(d)/"again.docx",plan)

    def test_rejects_stale_and_ambiguous_edits(self):
        from academic_document_repair import repair
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);s=root/"bad.docx";self.fixture(s)
            plan=self.plan(s);plan["headings"][0]["prefix"]="2. المقد"
            with self.assertRaises(ValueError):repair(s,root/"wrong.docx",plan)
            plan=self.plan(s);plan["references"][0]["target"]="missing"
            with self.assertRaises(ValueError):repair(s,root/"wrong2.docx",plan)
            plan=self.plan(s);plan["indexes"][0]["rows"][1]["index"]=3
            with self.assertRaises(ValueError):repair(s,root/"wrong3.docx",plan)
            self.assertFalse(any(root.glob("wrong*.docx")))

    def test_existing_section_and_live_index_collision(self):
        from docx import Document
        from docx.enum.section import WD_SECTION_START
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from academic_document_repair import inventory,repair
        from docx_review import load_main,NS
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);s=root/"sections.docx";t=root/"fixed.docx"
            doc=Document();doc.add_paragraph("المقدمة .... 99")
            p=doc.sections[0].footer.paragraphs[0]
            fld=OxmlElement("w:fldSimple");fld.set(qn("w:instr"),"PAGE");p._p.append(fld)
            doc.add_section(WD_SECTION_START.NEW_PAGE);doc.add_paragraph("Main text")
            doc.save(s)
            report=inventory(s)
            plan={"scope":"numbering-repair","approved":True,"source_sha256":report["source_sha256"],
                  "sections":[{"index":1,"original_format":None,"original_start":None,"format":"decimal","start":1}]}
            repair(s,t,plan)
            with zipfile.ZipFile(t) as z:
                self.assertEqual(load_main(z).xpath(".//w:pgNumType/@w:start",namespaces=NS),["1"])
            p=doc.add_paragraph()
            fld=OxmlElement("w:fldSimple");fld.set(qn("w:instr"),'TOC \\o "1-3"');p._p.append(fld)
            other=root/"existing.docx";doc.save(other)
            plan={"scope":"numbering-repair","approved":True,"source_sha256":inventory(other)["source_sha256"],
                  "indexes":[{"kind":"contents","rows":[{"index":0,"original":"المقدمة .... 99"}]}]}
            with self.assertRaisesRegex(ValueError,"Existing native index"):repair(other,root/"duplicate.docx",plan)

    @unittest.skipIf(os.getenv("SIRAG_VALIDATION_DEFER_WORD_COM") == "1", "Desktop Word COM host test deferred for this run")
    @unittest.skipUnless(WORD_EXE.is_file() and importlib.util.find_spec("pymupdf"), "Word 16 or PDF readback unavailable")
    def test_word_refreshes_repaired_index_after_pagination_changes(self):
        from academic_document_repair import inventory, repair
        from docx import Document
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        import pymupdf

        output = os.environ.get("SIRAG_VALIDATION_OUTPUT")
        if output:
            native_dir = Path(output) / "word-index"
            native_dir.mkdir()
            fixture_dir = nullcontext(native_dir)
        else:
            fixture_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        with fixture_dir as directory:
            root = Path(directory)
            source, repaired, grown = (root / name for name in ("source.docx", "repaired.docx", "grown.docx"))
            document = Document()
            document.add_paragraph("فهرس المحتويات")
            document.add_paragraph("المقدمة INTRODUCTION .... 99")
            document.add_paragraph("النتائج FINDINGS .... 88")
            document.add_paragraph("1. المقدمة INTRODUCTION").paragraph_format.page_break_before = True
            document.add_paragraph("هذا نص تجريبي في صفحة المقدمة.")
            document.add_paragraph("3. النتائج FINDINGS").paragraph_format.page_break_before = True
            document.add_paragraph("هذا نص تجريبي في صفحة النتائج.")
            footer = document.sections[0].footer.paragraphs[0]
            field = OxmlElement("w:fldSimple")
            field.set(qn("w:instr"), "PAGE")
            footer._p.append(field)
            document.save(source)
            source_bytes = source.read_bytes()
            repair(source, repaired, {
                "scope": "numbering-repair", "approved": True, "source_sha256": inventory(source)["source_sha256"],
                "headings": [
                    {"index": 3, "original": "1. المقدمة INTRODUCTION", "prefix": "1. ", "level": 1, "id": "intro"},
                    {"index": 5, "original": "3. النتائج FINDINGS", "prefix": "3. ", "level": 1, "id": "results"},
                ],
                "indexes": [{"kind": "contents", "rows": [
                    {"index": 1, "original": "المقدمة INTRODUCTION .... 99"},
                    {"index": 2, "original": "النتائج FINDINGS .... 88"},
                ]}],
            })
            document = Document(repaired)
            heading = next(p for p in document.paragraphs if "FINDINGS" in p.text)
            heading.insert_paragraph_before("Inserted body page").paragraph_format.page_break_before = True
            document.save(grown)
            command = r"""
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$previousLinks = $word.Options.UpdateLinksAtOpen
try {
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    $word.Options.UpdateLinksAtOpen = $false
    foreach ($name in @('repaired', 'grown')) {
        $path = Join-Path $env:SIRAG_WORD_TEST_DIR ($name + '.docx')
        Write-Output "Opening $name"
        $document = $word.Documents.Open($path, $false, $false)
        try {
            Write-Output "Refreshing $name"
            for ($i = 0; $i -lt 3; $i++) {
                [void]$document.Fields.Update()
                $document.Repaginate()
            }
            Write-Output "Saving $name"
            $document.Save()
            Write-Output "Exporting $name"
            [string]$pdfPath = Join-Path $env:SIRAG_WORD_TEST_DIR ($name + '.pdf')
            $document.ExportAsFixedFormat($pdfPath, 17)
            Write-Output "Exported $name"
        } catch {
            Write-Output $_.Exception.Message
            throw
        } finally { $document.Close(0) }
    }
} finally {
    $word.Options.UpdateLinksAtOpen = $previousLinks
    $word.Quit()
}
"""
            try:
                process = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                                         capture_output=True, env={**os.environ, "SIRAG_WORD_TEST_DIR": str(root)}, timeout=35)
            except subprocess.TimeoutExpired as exc:
                self.fail(f"Native Word timed out in {root}: {(exc.stdout or b'').decode(errors='replace')}")
            self.assertEqual(process.returncode, 0, (process.stdout + process.stderr).decode(errors="replace"))
            self.assertEqual(source.read_bytes(), source_bytes)
            pages = []
            for name in ("repaired", "grown"):
                with pymupdf.open(root / f"{name}.pdf") as pdf:
                    toc_words = pdf[0].get_text("words")
                    targets = []
                    for marker in ("INTRODUCTION", "FINDINGS"):
                        matching = [page for page in pdf if page.number and marker in page.get_text()]
                        self.assertEqual(len(matching), 1, marker)
                        page = matching[0]
                        label = str(page.number + 1)
                        self.assertIn(label, [word[4] for word in page.get_text("words") if word[1] > page.rect.height * .9])
                        locator = next(word for word in toc_words if word[4] == marker)
                        number_words = [word for word in toc_words if word[4].isdigit() and abs(word[1] - locator[1]) < 6]
                        self.assertEqual(max(number_words, key=lambda word: word[0])[4], label)
                        targets.append(page.number + 1)
                    pages.append(targets)
            self.assertEqual(pages, [[2, 3], [2, 4]])

if __name__=="__main__":unittest.main()

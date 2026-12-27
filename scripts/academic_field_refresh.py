"""Opt-in Word field refresh on a copy or native LibreOffice PDF validation."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from academic_index_validator import digest

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SUPPORTED = {"TOC", "SEQ", "REF", "PAGEREF", "STYLEREF", "PAGE", "NUMPAGES", "SECTIONPAGES"}


def internal_link(code):
    return re.fullmatch(r'HYPERLINK\s+\\l\s+(?:"[\w]+"|[\w]+)', code.strip(), re.IGNORECASE) is not None


def zotero_field(code):
    parts = code.strip().split(maxsplit=3)
    return parts[:3] == ["ADDIN", "ZOTERO_ITEM", "CSL_CITATION"] or parts[:2] == ["ADDIN", "ZOTERO_BIBL"]


def preflight(source, preserve_zotero=False, *, index_codes=None):
    protected = []
    with zipfile.ZipFile(source) as z:
        names = z.namelist()
        if any("vbaproject" in n.lower() or n.startswith("word/embeddings/") for n in names):
            raise ValueError("Embedded active content unsupported")
        for n in names:
            if n.endswith(".rels"):
                root = ET.fromstring(z.read(n))
                if any(e.get("TargetMode") == "External" for e in root):
                    raise ValueError("External relationships unsupported in this adapter")
            if not n.startswith("word/") or not n.endswith(".xml"):
                continue
            root = ET.fromstring(z.read(n))
            if any(e.tag in {W+"ins", W+"del", W+"moveFrom", W+"moveTo", W+"documentProtection"} for e in root.iter()):
                raise ValueError("Tracked revisions or protection unsupported")
            stack, fields = [], []
            for e in root.iter():
                if e.tag == W+"fldSimple":
                    fields.append((e.get(W+"instr", ""), None))
                elif e.tag == W+"fldChar":
                    kind = e.get(W+"fldCharType")
                    if kind == "begin":
                        stack.append({"code": [], "result": [], "separated": False})
                    elif kind == "separate":
                        if not stack or stack[-1]["separated"]:
                            raise ValueError("Unbalanced field separator")
                        stack[-1]["separated"] = True
                    elif kind == "end":
                        if not stack:
                            raise ValueError("Unbalanced field")
                        field = stack.pop()
                        fields.append(("".join(field["code"]), "".join(field["result"])))
                elif e.tag == W+"instrText":
                    if not stack:
                        raise ValueError("Unbalanced instruction")
                    stack[-1]["code"].append(e.text or "")
                elif e.tag == W+"t":
                    for field in stack:
                        if field["separated"]:
                            field["result"].append(e.text or "")
            if stack:
                raise ValueError("Unbalanced field")
            for code, result in fields:
                token = code.strip().split()
                if index_codes is not None and token and token[0].upper() == "TOC":
                    index_codes.append(code.strip())
                if token and token[0].upper() in SUPPORTED or internal_link(code):
                    continue
                if preserve_zotero and result is not None and zotero_field(code):
                    protected.append((n, code.strip(), result))
                    continue
                raise ValueError("Unsupported or protected field; refresh refused")
    return protected


def format_rtl_rows(field):
    for paragraph in field.Result.Paragraphs:
        tabs = str(paragraph.Range.Text).count("\t")
        if not tabs:
            continue
        setup = paragraph.Range.Sections(1).PageSetup
        width = float(setup.PageWidth - setup.LeftMargin - setup.RightMargin - setup.Gutter)
        fmt = paragraph.Format
        fmt.ReadingOrder = 0  # wdReadingOrderRtl
        fmt.Alignment = 2  # wdAlignParagraphRight
        fmt.TabStops.ClearAll()
        if tabs > 1:
            # Word inserts a separate tab between the automatic heading number and title.
            fmt.TabStops.Add(max(36, float(fmt.RightIndent) + 36), 0, 0)
        fmt.TabStops.Add(max(1, width - 1), 2, 1)  # right-aligned tab, dot leader


LO_RENDER = """\
import json
import sys
import time
import uno
from com.sun.star.beans import PropertyValue
from com.sun.star.connection import NoConnectException

pipe, source, pdf = sys.argv[1:]
context = uno.getComponentContext()
resolver = context.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', context)
deadline = time.monotonic() + 20
while True:
    try:
        context = resolver.resolve(f'uno:pipe,name={pipe};urp;StarOffice.ComponentContext')
        break
    except NoConnectException:
        if time.monotonic() >= deadline:
            raise
        time.sleep(0.2)

def prop(name, value):
    result = PropertyValue()
    result.Name = name
    result.Value = value
    return result

desktop = context.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', context)
doc = None
try:
    doc = desktop.loadComponentFromURL(source, '_blank', 0, (
        prop('Hidden', True), prop('ReadOnly', True),
        prop('MacroExecutionMode', uno.getConstantByName('com.sun.star.document.MacroExecMode.NEVER_EXECUTE')),
        prop('UpdateDocMode', uno.getConstantByName('com.sun.star.document.UpdateDocMode.NO_UPDATE')),
    ))
    if not doc or not doc.supportsService('com.sun.star.text.TextDocument'):
        raise RuntimeError('Writer could not open the DOCX')
    indexes = doc.getDocumentIndexes()
    for _ in range(2):
        doc.getTextFields().refresh()
        for index in range(indexes.getCount()):
            indexes.getByIndex(index).update()
    doc.storeToURL(pdf, (prop('FilterName', 'writer_pdf_Export'),))
    print(json.dumps({'indexes_updated': indexes.getCount()}))
finally:
    try:
        if doc:
            doc.close(True)
    finally:
        desktop.terminate()
"""


def render_libreoffice(source, target_dir, approved=False, soffice=None, lo_python=None):
    if approved is not True:
        raise RuntimeError("Explicit approval required for native rendering")
    s, t = Path(source), Path(target_dir)
    if s.suffix.lower() != ".docx" or s.is_symlink() or not s.is_file() or t.exists() or t.is_symlink():
        raise ValueError("Existing DOCX and new output directory required")
    if soffice is None:
        soffice = shutil.which("soffice") or shutil.which("libreoffice")
        if not soffice and os.name == "nt":
            installed = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "LibreOffice/program/soffice.com"
            if installed.is_file():
                soffice = installed
    if soffice is None:
        raise RuntimeError("LibreOffice Writer required; supply --soffice for a local installation")
    bundled_python = Path(soffice).with_name("python.exe")
    runner = lo_python or (bundled_python if os.name == "nt" and bundled_python.is_file() else sys.executable)
    uno_probe = subprocess.run([runner, "-c", "import uno"], capture_output=True, timeout=15)
    if uno_probe.returncode:
        raise RuntimeError("LibreOffice UNO bindings required; supply --lo-python with an interpreter that can import uno")
    version = subprocess.run([soffice, "--version"], capture_output=True, text=True, check=True, timeout=15).stdout.strip()
    original = digest(s)
    index_codes = []
    preflight(s, index_codes=index_codes)
    t.mkdir()
    pdf = (t / "rendered.pdf").resolve()
    with tempfile.TemporaryDirectory(dir=t, ignore_cleanup_errors=True) as scratch:
        pipe = "sirag_" + uuid.uuid4().hex
        profile = (Path(scratch) / "profile").resolve().as_uri()
        server = subprocess.Popen([
            soffice, "-env:UserInstallation=" + profile, "--headless", "--norestore",
            "--accept=pipe,name=" + pipe + ";urp;StarOffice.ServiceManager",
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            run = subprocess.run([runner, "-c", LO_RENDER, pipe, s.resolve().as_uri(), pdf.as_uri()],
                                 capture_output=True, text=True, timeout=90)
            if run.returncode:
                raise RuntimeError("LibreOffice rendering failed: " + run.stderr.strip().split("\n")[-1])
        finally:
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)
    if not pdf.is_file() or pdf.stat().st_size == 0 or digest(s) != original:
        raise RuntimeError("Missing PDF or changed original")
    result = {"status": "PARTIAL", "renderer": version, **json.loads(run.stdout),
              "classic_indexes_in_source": len(index_codes),
              "source_sha256": original, "pdf_sha256": digest(pdf),
              "index_accuracy": "NOT_VERIFIED", "visual_acceptance": "NOT_RUN"}
    if result["indexes_updated"] < len(index_codes):
        result["index_accuracy"] = "BLOCKED_UNIMPORTED_INDEXES"
        result["index_notice"] = "Writer did not import every classic TOC field. For new documents, use target_editor libreoffice or cross-editor with table indexes."
    (t / "render-evidence.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def refresh(source, target_dir, approved=False, max_iterations=6, rtl_indexes=False, preserve_zotero=False, pdfa=True):
    if approved is not True or os.name != "nt":
        raise RuntimeError("Explicit approval and Windows Word host required")
    if type(max_iterations) is not int or not 2 <= max_iterations <= 12:
        raise ValueError("Iteration limit must be 2–12")
    s, t = Path(source), Path(target_dir)
    if s.suffix.lower() != ".docx" or s.is_symlink() or t.exists() or not s.is_file():
        raise ValueError("Existing DOCX and new output directory required")
    protected = preflight(s, preserve_zotero)
    from win32com.client import DispatchEx
    original = digest(s)
    t.mkdir()
    out, pdf = (t/"refreshed.docx").resolve(), (t/"refreshed.pdf").resolve()
    shutil.copyfile(s, out)
    word = DispatchEx("Word.Application")
    doc = None
    history = []
    original_update_links = None
    try:
        word.Visible = False
        word.DisplayAlerts = 0
        word.AutomationSecurity = 3
        original_update_links = word.Options.UpdateLinksAtOpen
        word.Options.UpdateLinksAtOpen = False
        doc = word.Documents.Open(str(out), ConfirmConversions=False, ReadOnly=False, AddToRecentFiles=False)
        if doc.ProtectionType != -1 or doc.ReadOnly:
            raise RuntimeError("Protected or read-only document")
        def fields():
            for story in doc.StoryRanges:
                r = story
                while r is not None:
                    for f in r.Fields:
                        yield f
                    r = r.NextStoryRange
        def token(f):
            parts = str(f.Code.Text).strip().split()
            return parts[0].upper() if parts else ""
        def snapshot():
            doc.Repaginate()
            records = []
            for f in fields():
                kind = token(f)
                if kind in SUPPORTED:
                    records.append([kind, str(f.Code.Text), str(f.Result.Text),
                                    int(f.Result.Information(3)), int(f.Result.Information(1))])
            # Include actual semantic heading and stable authored bookmark positions.
            targets=[]
            for para in doc.Paragraphs:
                if 1 <= int(para.OutlineLevel) <= 9:
                    r=para.Range.Duplicate;r.Collapse(1)
                    targets.append(["heading",str(para.Range.Text),int(r.Information(3)),int(r.Information(1))])
            for b in doc.Bookmarks:
                if str(b.Name).startswith("SIRAG_"):
                    r=b.Range.Duplicate;r.Collapse(1)
                    targets.append([str(b.Name),int(r.Information(3)),int(r.Information(1))])
            payload = json.dumps([int(doc.ComputeStatistics(2)), records, targets], ensure_ascii=False)
            return hashlib.sha256(payload.encode("utf-8")).hexdigest()
        previous, stable = None, False
        for i in range(max_iterations):
            for f in list(fields()):
                kind = token(f)
                code = str(f.Code.Text)
                if internal_link(code) or preserve_zotero and zotero_field(code):
                    continue
                if kind not in SUPPORTED or f.Locked:
                    raise RuntimeError("Unsupported or locked field encountered")
                if kind != "TOC" and not f.Update():
                    raise RuntimeError("Field update failed")
            doc.Repaginate()
            for f in list(fields()):
                if token(f) == "TOC":
                    if not f.Update():
                        raise RuntimeError("Index update failed")
            # A generic field update can retain stale SEQ results in caption lists.
            for index in doc.TablesOfFigures:
                index.Update()
            if rtl_indexes:
                for f in list(fields()):
                    if token(f) == "TOC":
                        format_rtl_rows(f)
            current = snapshot()
            history.append({"iteration": i+1, "signature": current, "pages": int(doc.ComputeStatistics(2))})
            if current == previous:
                stable = True
                break
            previous = current
        if not stable:
            raise RuntimeError("Field/layout snapshots did not converge")
        doc.Save()
        use_pdfa = bool(pdfa)
        if use_pdfa:
            # ExportFormat=17 (wdExportFormatPDF), UseISO19005_1=True (PDF/A-1a with embedded fonts)
            doc.ExportAsFixedFormat(str(pdf), 17, False, 0, 0, 1, 1, 0, True, True, 0, True, True, True)
        else:
            doc.ExportAsFixedFormat(str(pdf), 17)
        doc.Close(False)
        doc = None
        if preflight(out, preserve_zotero) != protected:
            raise RuntimeError("Protected citation field content changed")
        if not pdf.is_file() or not pdf.stat().st_size or digest(s) != original:
            raise RuntimeError("Missing output or changed original")
        font_audit = None
        try:
            from academic_docx_styles import check_pdf_embedded_fonts
            font_audit = check_pdf_embedded_fonts(pdf)
        except Exception:
            font_audit = None
        result = {"status":"PARTIAL","refresh":"STABLE_SNAPSHOT","word_version":str(word.Version),
                  "iterations":history,"source_sha256":original,"docx_sha256":digest(out),
                  "pdf_sha256":digest(pdf),"pdfa_requested":use_pdfa,"font_embedding_audit":font_audit,
                  "index_accuracy":"NOT_VERIFIED","visual_acceptance":"NOT_RUN",
                  "rtl_indexes":rtl_indexes,"preserved_zotero_fields":len(protected)}
        (t/"refresh-evidence.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result
    except Exception as exc:
        failure={"status":"BLOCKED","index_accuracy":"NOT_VERIFIED","iterations":history,
                 "source_sha256":original,"error_type":type(exc).__name__}
        (t/"refresh-evidence.json").write_text(json.dumps(failure,indent=2),encoding="utf-8")
        raise
    finally:
        try:
            if doc is not None:
                doc.Close(False)
        finally:
            try:
                if original_update_links is not None:
                    word.Options.UpdateLinksAtOpen=original_update_links
            finally:
                word.Quit()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source"); p.add_argument("target_dir")
    p.add_argument("--approved", action="store_true")
    p.add_argument("--backend", choices=("word", "libreoffice"), default="word")
    p.add_argument("--soffice", help="Local LibreOffice executable")
    p.add_argument("--lo-python", help="Local Python interpreter with LibreOffice UNO bindings")
    p.add_argument("--rtl-indexes", action="store_true")
    p.add_argument("--preserve-zotero", action="store_true")
    p.add_argument("--no-pdfa", action="store_true", help="Disable ISO 19005-1 PDF/A export")
    a = p.parse_args()
    if a.backend == "libreoffice":
        if a.rtl_indexes or a.preserve_zotero or a.no_pdfa:
            p.error("--rtl-indexes, --preserve-zotero and --no-pdfa apply to the Word backend")
        result = render_libreoffice(a.source, a.target_dir, a.approved, a.soffice, a.lo_python)
    else:
        if a.soffice or a.lo_python:
            p.error("--soffice and --lo-python apply to the LibreOffice backend")
        result = refresh(a.source, a.target_dir, a.approved, rtl_indexes=a.rtl_indexes,
                         preserve_zotero=a.preserve_zotero, pdfa=not a.no_pdfa)
    print(json.dumps(result, indent=2))

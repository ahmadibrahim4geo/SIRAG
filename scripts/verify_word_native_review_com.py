#!/usr/bin/env python3
"""Live Microsoft Word COM verification for SIRAG Native Word Hybrid Review (Accept, Reject, Resolve, Accept All, PDF Render).

Reports NOT_RUN honestly when Microsoft Word COM is unavailable; NEVER fakes Word acceptance.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import unified_docx_review as udr  # noqa: E402
from docx import Document  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_ps_word_script(ps_script: str) -> dict:
    if platform.system() != "Windows":
        return {"word_available": False, "status": "NOT_RUN", "reason": "Non-Windows OS"}
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if proc.returncode != 0:
        return {
            "word_available": False,
            "status": "FAIL",
            "returncode": proc.returncode,
            "stdout": proc.stdout[-1200:],
            "stderr": proc.stderr[-1200:],
        }
    lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    for ln in reversed(lines):
        if ln.startswith("{") and ln.endswith("}"):
            return json.loads(ln)
    return {"word_available": False, "status": "FAIL", "stdout": proc.stdout[-1200:], "stderr": proc.stderr[-1200:]}


def verify_word_native_review_com(receipt_path: Path | None = None) -> dict:
    with tempfile.TemporaryDirectory(prefix="sirag-word-native-com-") as td:
        work = Path(td)
        src = work / "chapter_original.docx"
        hybrid = work / "chapter_hybrid_review.docx"
        manifest = work / "review_manifest.json"

        doc = Document()
        doc.sections[0].header.paragraphs[0].text = "فصل اختبار سِراج — رأس محفوظ"
        # P0: 2 spelling edits + protected numbers
        doc.add_paragraph("يهدف البحث إلى إستخدام النماذج وتحديد مسؤلية الجهات في عام 2025 بمعدل 2.4 °C.")
        # P1: Redundancy edit
        doc.add_paragraph("تم التحليل بواسطة استخدام بيانات الحقل المعتمدة.")
        # P2: Scientific / methodological claim -> MUST stay comment-only!
        p2_claim = "تثبت هذه النتائج أن الدراسات السابقة نادرة في هذا الموضوع."
        doc.add_paragraph(p2_claim)
        # Table cell: spelling edit + protected number
        tbl = doc.add_table(rows=1, cols=1)
        tbl.cell(0, 0).text = "تم رصد إرتفاع في 45 بئرًا."
        doc.save(src)
        orig_sha = sha256(src)

        extra = [
            {
                "finding_id": "METH-CLAIM-01",
                "location": {"paragraph_index": 2, "start": 0, "end": len(p2_claim)},
                "original": p2_claim,
                "suggestion": "تشير هذه النتائج الأولية إلى محدودية الدراسات المنشورة ضمن نطاق البحث المفحوص.",
                "category": "scientific_hedging",
                "classification": "SCIENTIFIC_REVIEW",
                "confidence": "context_required",
                "rationale": "الدليل لا يكفي لإثبات ندرة الدراسات مطلقًا؛ يُقترح تخفيف قوة الادعاء وتقييده بنطاق البحث.",
                "detector": "ai-contextual",
            }
        ]

        gen = udr.run_unified_review(
            src,
            mode="track-and-comments",
            target=hybrid,
            categories=["spelling", "redundancy", "scientific_hedging"],
            extra_findings=extra,
            author_by_category=True,
            review_manifest=manifest,
            format_academically=True,
        )

        # Copy hybrid for each isolated Word COM test case
        case_accept = work / "case_accept_one.docx"
        case_reject = work / "case_reject_one.docx"
        case_resolve = work / "case_resolve_comment.docx"
        case_accept_all = work / "case_accept_all.docx"
        out_pdf = work / "hybrid_rendered.pdf"
        for target_cp in (case_accept, case_reject, case_resolve, case_accept_all):
            shutil.copy2(hybrid, target_cp)

        ps = f"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Stop'
$word = $null
try {{
  $word = New-Object -ComObject Word.Application
  $word.Visible = $false
  $word.DisplayAlerts = 0
  $word.AutomationSecurity = 3
  $ver = [string]$word.Version
  $build = [string]$word.Build

  # Initial inspection + PDF export
  $d0 = $word.Documents.Open('{str(hybrid).replace("'", "''")}', $false, $true)
  $initRevCount = [int]$d0.Revisions.Count
  $initComCount = [int]$d0.Comments.Count
  $d0.ExportAsFixedFormat('{str(out_pdf).replace("'", "''")}', 17)
  $d0.Close($false)

  # Case A: Accept ONLY the first tracked replacement (del + ins for إستخدام -> استخدام)
  $dA = $word.Documents.Open('{str(case_accept).replace("'", "''")}')
  $beforeRevA = [int]$dA.Revisions.Count
  $beforeComA = [int]$dA.Comments.Count
  # The attached comment's scope spans both Word revisions in this replacement.
  $acceptScope = $dA.Comments.Item(1).Scope
  $scopeCountA = [int]$acceptScope.Revisions.Count
  $acceptScope.Revisions.AcceptAll()
  $afterRevA = [int]$dA.Revisions.Count
  $afterComA = [int]$dA.Comments.Count
  $p0A = $dA.Paragraphs.Item(1).Range.Text
  $dA.Save()
  $dA.Close($false)

  # Case B: Reject ONLY the first tracked replacement (restore إستخدام verbatim)
  $dB = $word.Documents.Open('{str(case_reject).replace("'", "''")}')
  $beforeRevB = [int]$dB.Revisions.Count
  $beforeComB = [int]$dB.Comments.Count
  $rejectScope = $dB.Comments.Item(1).Scope
  $scopeCountB = [int]$rejectScope.Revisions.Count
  $rejectScope.Revisions.RejectAll()
  $afterRevB = [int]$dB.Revisions.Count
  $afterComB = [int]$dB.Comments.Count
  $p0B = $dB.Paragraphs.Item(1).Range.Text
  $dB.Save()
  $dB.Close($false)

  # Case C: Resolve the methodological comment ONLY (must NOT alter body text)
  $dC = $word.Documents.Open('{str(case_resolve).replace("'", "''")}')
  $beforeRevC = [int]$dC.Revisions.Count
  $beforeComC = [int]$dC.Comments.Count
  $p2BeforeC = $dC.Paragraphs.Item(3).Range.Text
  $resolvedIdx = 0
  for ($i = 1; $i -le $dC.Comments.Count; $i++) {{
    $cm = $dC.Comments.Item($i)
    if ($cm.Author -like '*منهج*' -or $cm.Range.Text -like '*ندرة*') {{
      $cm.Done = $true
      $resolvedIdx = $i
      break
    }}
  }}
  $afterRevC = [int]$dC.Revisions.Count
  $afterComC = [int]$dC.Comments.Count
  $p2AfterC = $dC.Paragraphs.Item(3).Range.Text
  $doneFlagC = if ($resolvedIdx -gt 0) {{ [bool]$dC.Comments.Item($resolvedIdx).Done }} else {{ $false }}
  $dC.Save()
  $dC.Close($false)

  # Case D: Accept All Revisions (direct corrections applied; methodological sentence MUST stay untouched!)
  $dD = $word.Documents.Open('{str(case_accept_all).replace("'", "''")}')
  $dD.AcceptAllRevisions()
  $afterRevD = [int]$dD.Revisions.Count
  $afterComD = [int]$dD.Comments.Count
  $p0D = $dD.Paragraphs.Item(1).Range.Text
  $p1D = $dD.Paragraphs.Item(2).Range.Text
  $p2D = $dD.Paragraphs.Item(3).Range.Text
  $tblD = $dD.Tables.Item(1).Cell(1, 1).Range.Text
  $dD.Save()
  $dD.Close($false)

  $obj = @{{
    word_available = $true
    word_version = $ver
    word_build = $build
    initial_revisions = $initRevCount
    initial_comments = $initComCount
    case_accept = @{{ before_rev = $beforeRevA; after_rev = $afterRevA; before_com = $beforeComA; after_com = $afterComA; p0_text = $p0A; scope_count = $scopeCountA }}
    case_reject = @{{ before_rev = $beforeRevB; after_rev = $afterRevB; before_com = $beforeComB; after_com = $afterComB; p0_text = $p0B; scope_count = $scopeCountB }}
    case_resolve = @{{ before_rev = $beforeRevC; after_rev = $afterRevC; before_com = $beforeComC; after_com = $afterComC; resolved_index = $resolvedIdx; done_flag = $doneFlagC; p2_unchanged = ($p2BeforeC -eq $p2AfterC); p2_text = $p2AfterC }}
    case_accept_all = @{{ remaining_revisions = $afterRevD; remaining_comments = $afterComD; p0_text = $p0D; p1_text = $p1D; p2_text = $p2D; table_text = $tblD }}
  }}
  Write-Output ($obj | ConvertTo-Json -Compress -Depth 6)
}} finally {{
  if ($word -ne $null) {{ try {{ $word.Quit() }} catch {{}} }}
}}
"""
        com = run_ps_word_script(ps)
        if not com.get("word_available"):
            receipt = {
                "schema_version": "1.0.0",
                "gate": "NATIVE_WORD_HYBRID_REVIEW_COM",
                "executed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "os": platform.platform(),
                "status": "NOT_RUN" if com.get("status") == "NOT_RUN" else "FAIL",
                "details": com,
            }
            if receipt_path:
                receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return receipt

        # Run round-trip decision-audit on Word-saved files!
        rt_accept = udr.run_unified_review(case_accept, mode="decision-audit", review_manifest=manifest)
        rt_reject = udr.run_unified_review(case_reject, mode="decision-audit", review_manifest=manifest)
        rt_resolve = udr.run_unified_review(case_resolve, mode="decision-audit", review_manifest=manifest)
        rt_accept_all = udr.run_unified_review(case_accept_all, mode="decision-audit", review_manifest=manifest)
        submission = work / "submission.docx"
        submission_receipt = udr.run_unified_review(case_accept_all, mode="clean-revised-copy", target=submission,
                                                   approved=True, expected_sha256=sha256(case_accept_all), finalize_applied=True)
        before_text = [p.text for p in Document(case_accept_all).paragraphs]
        after_text = [p.text for p in Document(submission).paragraphs]
        with zipfile.ZipFile(submission) as package:
            submission_without_comments = not any("comments" in name.lower() and name.startswith("word/") for name in package.namelist())

        cA = com["case_accept"]
        cB = com["case_reject"]
        cC = com["case_resolve"]
        cD = com["case_accept_all"]

        checks = {
            "original_unchanged_sha256": sha256(src) == orig_sha,
            "pdf_exported_nonempty": out_pdf.is_file() and out_pdf.stat().st_size > 2000,
            "accept_one_reduces_only_targeted_pair": cA["scope_count"] == 2 and cA["after_rev"] == cA["before_rev"] - 2 and cA["after_com"] == cA["before_com"],
            "accept_one_roundtrip_detected_accepted": len(rt_accept["accepted_finding_ids"]) == 1 and len(rt_accept["pending_finding_ids"]) == gen["tracked_count"] - 1,
            "reject_one_reduces_only_targeted_pair": cB["scope_count"] == 2 and cB["after_rev"] == cB["before_rev"] - 2 and cB["after_com"] == cB["before_com"],
            "reject_one_roundtrip_detected_rejected": len(rt_reject["rejected_finding_ids"]) == 1 and len(rt_reject["pending_finding_ids"]) == gen["tracked_count"] - 1,
            "resolve_comment_keeps_text_and_other_items": (
                cC["done_flag"] is True
                and cC["p2_unchanged"] is True
                and cC["after_rev"] == cC["before_rev"]
                and cC["after_com"] == cC["before_com"]
            ),
            "resolve_comment_roundtrip_detected_resolved": rt_resolve["resolved_comments_count"] == 1 and len(rt_resolve["resolved_finding_ids"]) == 1,
            "accept_all_clears_revisions_keeps_method_claim_and_numbers": (
                cD["remaining_revisions"] == 0
                and "استخدام" in cD["p0_text"]
                and "مسؤولية" in cD["p0_text"]
                and "2025" in cD["p0_text"]
                and "2.4" in cD["p0_text"]
                and "باستخدام" in cD["p1_text"]
            ) and (p2_claim in cD["p2_text"]) and ("ارتفاع" in cD["table_text"]) and ("45" in cD["table_text"]),
            "accept_all_still_blocks_submission_until_comments_resolved": (
                rt_accept_all["pending_revisions_count"] == 0
                and rt_accept_all["unresolved_comments_count"] >= 1
                and rt_accept_all["submission_ready"] is False
            ),
            "submission_strips_comments_after_native_acceptance": (
                before_text == after_text and submission_without_comments and submission_receipt["pending_revisions"] == 0
            ),
        }

        all_pass = all(checks.values())
        receipt = {
            "schema_version": "1.0.0",
            "gate": "NATIVE_WORD_HYBRID_REVIEW_COM",
            "executed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "os": platform.platform(),
            "word_version": com["word_version"],
            "word_build": com["word_build"],
            "status": "PASS" if all_pass else "FAIL",
            "original_sha256": orig_sha,
            "hybrid_output_sha256": gen["output_sha256"],
            "tracked_count": gen["tracked_count"],
            "comment_only_count": gen["comment_only_count"],
            "checks": checks,
            "word_com_observed": {
                "initial_revisions": com["initial_revisions"],
                "initial_comments": com["initial_comments"],
                "accept_one": {"before_rev": cA["before_rev"], "after_rev": cA["after_rev"], "after_com": cA["after_com"]},
                "reject_one": {"before_rev": cB["before_rev"], "after_rev": cB["after_rev"], "after_com": cB["after_com"]},
                "resolve_comment": {"done_flag": cC["done_flag"], "p2_unchanged": cC["p2_unchanged"], "after_rev": cC["after_rev"], "after_com": cC["after_com"]},
                "accept_all": {"remaining_revisions": cD["remaining_revisions"], "remaining_comments": cD["remaining_comments"]},
            },
            "roundtrip_summary": {
                "after_accept_one": {"accepted": rt_accept["accepted_finding_ids"], "pending": rt_accept["pending_finding_ids"]},
                "after_reject_one": {"rejected": rt_reject["rejected_finding_ids"], "pending": rt_reject["pending_finding_ids"]},
                "after_resolve_comment": {"resolved_comments": rt_resolve["resolved_comments_count"], "resolved_findings": rt_resolve["resolved_finding_ids"]},
                "after_accept_all": {"pending_revisions": rt_accept_all["pending_revisions_count"], "unresolved_comments": rt_accept_all["unresolved_comments_count"], "submission_ready": rt_accept_all["submission_ready"]},
            },
        }
        if receipt_path:
            receipt_path.parent.mkdir(parents=True, exist_ok=True)
            receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return receipt


if __name__ == "__main__":
    out_receipt = ROOT / "reports" / "word_native_review_com_receipt.json"
    res = verify_word_native_review_com(out_receipt)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if res["status"] != "PASS":
        raise SystemExit(1)

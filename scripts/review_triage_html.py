# -*- coding: utf-8 -*-
"""SIRAG Self-Contained Split-Pane Review & Citation Triage HTML Builder.

Generates a single offline HTML file (RTL Arabic default with LTR toggle) pairing
page-marked manuscript excerpts with structured review issues (`dismissed` triage
state), `field_comparisons`, and the strict `retrieved_bibtex` empty-when-unverified
guard. Treats all manuscript text, comments, and metadata strictly as untrusted
passive data.

Pure Python 3.9+ standard library (zero external dependencies, zero CDN calls).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

_EXTERNAL_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,256}$")
_PAGE_RE = re.compile(r"<!--\s*page\s*:\s*(\d+)\s*-->", re.IGNORECASE)
_SEVERITY_ORDER = {"CRITICAL": 0, "MAJOR": 1, "MINOR": 2, "SUGGESTION": 3}


def validate_external_id(value: str) -> str:
    """Validate an external target/run identifier to prevent flag injection or traversal."""
    s = str(value or "").strip()
    if not s or s.startswith("-") or not _EXTERNAL_ID_RE.match(s):
        raise ValueError(f"Invalid external ID token: {s!r}")
    return s


def make_run_dir(base_dir: Path, run_id: str) -> Path:
    """Create and return an isolated run-scoped directory under base_dir."""
    safe_id = validate_external_id(run_id)
    base = Path(base_dir).resolve()
    target = (base / f"review_{safe_id}").resolve()
    if base not in target.parents:
        raise ValueError("Run directory escapes base_dir")
    target.mkdir(parents=True, exist_ok=True)
    return target


def _safe_http_url(url: Any) -> str | None:
    s = str(url or "").strip()
    if not s:
        return None
    parsed = urlparse(s)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return s
    return None


def _escape_json_for_script(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False)
    return (
        raw.replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _split_pages(manuscript_text: str) -> list[dict[str, Any]]:
    text = str(manuscript_text or "")
    if not text.strip():
        return []
    matches = list(_PAGE_RE.finditer(text))
    if not matches:
        return [{"page": 1, "text": text.strip()}]
    pages: list[dict[str, Any]] = []
    for idx, m in enumerate(matches):
        pno = int(m.group(1))
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        pages.append({"page": pno, "text": text[start:end].strip()})
    return pages


def _normalize_issues(issues: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for idx, item in enumerate(issues or [], start=1):
        if not isinstance(item, dict):
            continue
        sev = str(item.get("severity") or "MINOR").upper()
        if sev not in _SEVERITY_ORDER:
            sev = "MINOR"
        cit = item.get("citation_report")
        clean_cit: dict[str, Any] | None = None
        if isinstance(cit, dict):
            urls = [u for u in (_safe_http_url(x) for x in (cit.get("grounding_urls") or [])) if u]
            bib = str(cit.get("retrieved_bibtex") or "").strip() or None
            clean_cit = {
                "final_verdict": str(cit.get("final_verdict") or "UNVERIFIED"),
                "field_comparisons": [c for c in (cit.get("field_comparisons") or []) if isinstance(c, dict)],
                "search_rationale": str(cit.get("search_rationale") or "").strip() or None,
                "grounding_urls": urls,
                "retrieved_bibtex": bib,
            }
        page = item.get("page")
        out.append({
            "id": str(item.get("id") or f"issue-{idx}"),
            "severity": sev,
            "category": str(item.get("category") or "general"),
            "page": int(page) if isinstance(page, int) and not isinstance(page, bool) and page > 0 else None,
            "locator": str(item.get("locator") or "").strip(),
            "quote": str(item.get("quote") or "").strip(),
            "summary": str(item.get("summary") or item.get("message") or "").strip(),
            "suggested_edit": str(item.get("suggested_edit") or "").strip(),
            "dismissed": bool(item.get("dismissed", False)),
            "citation_report": clean_cit,
        })
    out.sort(key=lambda x: (_SEVERITY_ORDER.get(x["severity"], 9), x["page"] or 999999, x["id"]))
    return out


def _normalize_citations(citation_results: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in citation_results or []:
        if not isinstance(item, dict):
            continue
        bib = str(item.get("retrieved_bibtex") or "").strip() or None
        out.append({
            "key": str(item.get("key") or "unknown"),
            "status": str(item.get("status") or "unknown"),
            "reason": str(item.get("reason") or ""),
            "source": item.get("source"),
            "doi": item.get("doi"),
            "note": str(item.get("note") or "").strip() or None,
            "field_comparisons": [c for c in (item.get("field_comparisons") or []) if isinstance(c, dict)],
            "retrieved_bibtex": bib,
        })
    return out


def build_triage_html(
    *,
    title: str = "تقرير مراجعة SIRAG",
    issues: list[dict[str, Any]] | None = None,
    citation_results: list[dict[str, Any]] | None = None,
    manuscript_text: str = "",
    direction: str = "rtl",
    needs_web_fallback: list[str] | None = None,
) -> str:
    """Build a self-contained HTML string with zero external dependencies."""
    dir_attr = "ltr" if str(direction).lower() == "ltr" else "rtl"
    payload = {
        "title": str(title or "SIRAG Review Triage"),
        "direction": dir_attr,
        "issues": _normalize_issues(issues),
        "citations": _normalize_citations(citation_results),
        "needs_web_fallback": [str(k) for k in (needs_web_fallback or [])],
        "pages": _split_pages(manuscript_text),
    }
    safe_title = html.escape(payload["title"], quote=True)
    safe_json = _escape_json_for_script(payload)

    return f"""<!DOCTYPE html>
<html lang="ar" dir="{dir_attr}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{safe_title}</title>
<style>
  :root {{
    --bg: #f6f7f9; --surface: #ffffff; --ink: #1a202c; --muted: #5a6577;
    --border: #d9dee7; --accent: #1d4ed8; --crit: #b91c1c; --maj: #c2410c;
    --min: #a16207; --sug: #0f766e; --ok: #15803d; --warn-bg: #fef2f2;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --bg: #0f172a; --surface: #1e293b; --ink: #e2e8f0; --muted: #94a3b8;
      --border: #334155; --accent: #60a5fa; --warn-bg: #3b1c1c;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: "Segoe UI", Tahoma, Arial, sans-serif; background: var(--bg); color: var(--ink); }}
  header {{ display: flex; flex-wrap: wrap; gap: .75rem; align-items: center; justify-content: space-between;
            padding: .85rem 1.2rem; background: var(--surface); border-bottom: 1px solid var(--border); }}
  header h1 {{ margin: 0; font-size: 1.05rem; }}
  .controls {{ display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; }}
  button, label.toggle {{ font: inherit; font-size: .82rem; padding: .3rem .65rem; border: 1px solid var(--border);
                          background: var(--surface); color: var(--ink); border-radius: 6px; cursor: pointer; }}
  button.active {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
  main {{ display: grid; grid-template-columns: 1.15fr .85fr; gap: 1rem; padding: 1rem; height: calc(100vh - 60px); }}
  @media (max-width: 900px) {{ main {{ grid-template-columns: 1fr; height: auto; }} }}
  .pane {{ background: var(--surface); border: 1px solid var(--border); border-radius: 10px; overflow: auto; padding: 1rem; }}
  .card {{ border: 1px solid var(--border); border-inline-start-width: 4px; border-radius: 8px; padding: .75rem; margin-bottom: .75rem; }}
  .card.CRITICAL {{ border-inline-start-color: var(--crit); }}
  .card.MAJOR {{ border-inline-start-color: var(--maj); }}
  .card.MINOR {{ border-inline-start-color: var(--min); }}
  .card.SUGGESTION {{ border-inline-start-color: var(--sug); }}
  .card.dismissed {{ opacity: .6; border-style: dashed; }}
  .badge {{ display: inline-block; font-size: .72rem; font-weight: 700; padding: .12rem .45rem; border-radius: 999px;
            border: 1px solid var(--border); margin-inline-end: .35rem; }}
  .badge.bad {{ color: var(--crit); background: var(--warn-bg); border-color: var(--crit); }}
  .badge.ok {{ color: var(--ok); border-color: var(--ok); }}
  .quote {{ background: var(--bg); border-radius: 6px; padding: .45rem .6rem; font-size: .86rem; margin: .4rem 0; white-space: pre-wrap; }}
  .meta {{ font-size: .78rem; color: var(--muted); }}
  table {{ width: 100%; border-collapse: collapse; font-size: .8rem; margin-top: .4rem; }}
  th, td {{ border: 1px solid var(--border); padding: .28rem .4rem; text-align: start; }}
  .page-block {{ border-bottom: 1px solid var(--border); padding-bottom: .8rem; margin-bottom: .8rem; }}
  .page-block h3 {{ margin: 0 0 .35rem; font-size: .85rem; color: var(--accent); }}
  .page-block pre {{ margin: 0; white-space: pre-wrap; font-family: inherit; font-size: .88rem; line-height: 1.55; }}
  .bib-missing {{ color: var(--muted); font-size: .8rem; font-style: italic; }}
  .jump {{ color: var(--accent); cursor: pointer; text-decoration: underline; background: none; border: none; padding: 0; font-size: .8rem; }}
  a {{ color: var(--accent); }}
</style>
</head>
<body>
<header>
  <div>
    <h1 id="page-title">{safe_title}</h1>
    <div class="meta" id="summary-line"></div>
  </div>
  <div class="controls">
    <button type="button" data-filter="ALL" class="active">الكل</button>
    <button type="button" data-filter="CRITICAL">CRITICAL</button>
    <button type="button" data-filter="MAJOR">MAJOR</button>
    <button type="button" data-filter="MINOR">MINOR</button>
    <button type="button" data-filter="SUGGESTION">SUGGESTION</button>
    <button type="button" data-filter="CITATIONS">الاستشهادات</button>
    <label class="toggle"><input type="checkbox" id="show-dismissed"> عرض المرفوضة (dismissed)</label>
    <button type="button" id="dir-toggle">RTL / LTR</button>
  </div>
</header>
<main>
  <section class="pane" id="triage-pane" aria-label="Review and citations"></section>
  <section class="pane" id="manuscript-pane" aria-label="Manuscript text"></section>
</main>
<script id="sirag-triage-data" type="application/json">{safe_json}</script>
<script>
(function () {{
  const data = JSON.parse(document.getElementById("sirag-triage-data").textContent || "{{}}");
  const triagePane = document.getElementById("triage-pane");
  const msPane = document.getElementById("manuscript-pane");
  const summaryLine = document.getElementById("summary-line");
  const showDismissedEl = document.getElementById("show-dismissed");
  let activeFilter = "ALL";

  function el(tag, cls, text) {{
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }}

  function renderManuscript() {{
    msPane.innerHTML = "";
    const pages = data.pages || [];
    if (!pages.length) {{
      msPane.appendChild(el("p", "meta", "لم يُرفق نص مخطوطة لهذا التقرير."));
      return;
    }}
    pages.forEach(p => {{
      const block = el("div", "page-block");
      block.id = "ms-page-" + p.page;
      block.appendChild(el("h3", "", "صفحة " + p.page));
      block.appendChild(el("pre", "", p.text));
      msPane.appendChild(block);
    }});
  }}

  function renderComparisons(rows) {{
    if (!rows || !rows.length) return null;
    const tbl = el("table");
    const thead = el("thead");
    const hr = el("tr");
    ["الحقل", "المتوقع", "الموجود", "التطابق"].forEach(h => hr.appendChild(el("th", "", h)));
    thead.appendChild(hr);
    tbl.appendChild(thead);
    const tbody = el("tbody");
    rows.forEach(r => {{
      const tr = el("tr");
      tr.appendChild(el("td", "", r.field || ""));
      tr.appendChild(el("td", "", r.expected === undefined ? "" : r.expected));
      tr.appendChild(el("td", "", r.found === undefined ? "" : r.found));
      tr.appendChild(el("td", "", r.match ? "✓" : "✗ مختلف"));
      tbody.appendChild(tr);
    }});
    tbl.appendChild(tbody);
    return tbl;
  }}

  function renderBibGuard(bib) {{
    if (bib) {{
      const pre = el("pre", "quote", bib);
      return pre;
    }}
    return el("div", "bib-missing", "لم يُسترجَع BibTeX مُحقَّق — لم يتم توليد أي مدخل من الذاكرة.");
  }}

  function renderTriage() {{
    triagePane.innerHTML = "";
    const showDismissed = showDismissedEl.checked;
    const allIssues = data.issues || [];
    const activeCount = allIssues.filter(i => !i.dismissed).length;
    const dismissedCount = allIssues.length - activeCount;
    const citCount = (data.citations || []).length;
    const fbCount = (data.needs_web_fallback || []).length;
    summaryLine.textContent = "الملاحظات النشطة: " + activeCount + " | المؤرشفة (dismissed): " + dismissedCount +
                              " | الاستشهادات: " + citCount + " | بحاجة لبحث احتياطي: " + fbCount;

    if (activeFilter !== "CITATIONS") {{
      const filtered = allIssues.filter(i => (showDismissed || !i.dismissed) && (activeFilter === "ALL" || i.severity === activeFilter));
      filtered.forEach(issue => {{
        const card = el("article", "card " + issue.severity + (issue.dismissed ? " dismissed" : ""));
        const top = el("div");
        top.appendChild(el("span", "badge" + (issue.severity === "CRITICAL" ? " bad" : ""), issue.severity));
        top.appendChild(el("span", "badge", issue.id));
        if (issue.dismissed) top.appendChild(el("span", "badge", "dismissed"));
        if (issue.page) {{
          const btn = el("button", "jump", "الانتقال إلى صفحة " + issue.page);
          btn.type = "button";
          btn.addEventListener("click", () => {{
            const target = document.getElementById("ms-page-" + issue.page);
            if (target) target.scrollIntoView({{ behavior: "smooth", block: "start" }});
          }});
          top.appendChild(btn);
        }}
        card.appendChild(top);
        if (issue.summary) card.appendChild(el("p", "", issue.summary));
        if (issue.quote) card.appendChild(el("div", "quote", issue.quote));
        if (issue.suggested_edit) card.appendChild(el("div", "meta", "التعديل المقترح: " + issue.suggested_edit));
        if (issue.citation_report) {{
          const cr = issue.citation_report;
          const wrap = el("div");
          wrap.appendChild(el("div", "meta", "حكم الاستشهاد: " + cr.final_verdict));
          const tbl = renderComparisons((cr.field_comparisons || []).filter(c => c.match === false));
          if (tbl) wrap.appendChild(tbl);
          if (cr.search_rationale) wrap.appendChild(el("div", "meta", cr.search_rationale));
          if (cr.grounding_urls && cr.grounding_urls.length) {{
            const ul = el("ul", "meta");
            cr.grounding_urls.forEach(u => {{
              const li = el("li");
              const a = el("a", "", u);
              a.href = u;
              a.target = "_blank";
              a.rel = "noopener noreferrer";
              li.appendChild(a);
              ul.appendChild(li);
            }});
            wrap.appendChild(ul);
          }}
          wrap.appendChild(renderBibGuard(cr.retrieved_bibtex));
          card.appendChild(wrap);
        }}
        triagePane.appendChild(card);
      }});
      if (!filtered.length && activeFilter !== "ALL") {{
        triagePane.appendChild(el("p", "meta", "لا توجد ملاحظات مطابقة لهذا الفلتر."));
      }}
    }}

    if (activeFilter === "ALL" || activeFilter === "CITATIONS") {{
      const cits = data.citations || [];
      if (cits.length) {{
        triagePane.appendChild(el("h2", "", "التحقق من الاستشهادات"));
        if (fbCount) {{
          triagePane.appendChild(el("p", "meta", "مراجع بحاجة لبحث احتياطي (web fallback): " + data.needs_web_fallback.join(", ")));
        }}
        cits.forEach(c => {{
          const bad = c.status !== "verified" && c.status !== "found-add-doi";
          const card = el("article", "card " + (bad ? "MAJOR" : "SUGGESTION"));
          card.appendChild(el("span", "badge " + (bad ? "bad" : "ok"), c.status));
          card.appendChild(el("span", "badge", c.key));
          if (c.source) card.appendChild(el("span", "meta", "المصدر: " + c.source));
          if (c.reason) card.appendChild(el("p", "", c.reason));
          if (c.note) card.appendChild(el("div", "meta", c.note));
          const tbl = renderComparisons(c.field_comparisons);
          if (tbl) card.appendChild(tbl);
          card.appendChild(renderBibGuard(c.retrieved_bibtex));
          triagePane.appendChild(card);
        }});
      }}
    }}
  }}

  document.querySelectorAll("button[data-filter]").forEach(btn => {{
    btn.addEventListener("click", () => {{
      document.querySelectorAll("button[data-filter]").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      activeFilter = btn.getAttribute("data-filter") || "ALL";
      renderTriage();
    }});
  }});
  showDismissedEl.addEventListener("change", renderTriage);
  document.getElementById("dir-toggle").addEventListener("click", () => {{
    document.documentElement.dir = document.documentElement.dir === "rtl" ? "ltr" : "rtl";
  }});

  renderManuscript();
  renderTriage();
}})();
</script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build a self-contained RTL/LTR review & citation triage HTML report.")
    ap.add_argument("--issues", help="JSON file containing review issues list")
    ap.add_argument("--citations", help="JSON file from citation_verifier_batch.py")
    ap.add_argument("--manuscript", help="Optional page-marked Markdown or text manuscript file")
    ap.add_argument("--title", default="تقرير مراجعة SIRAG")
    ap.add_argument("--direction", choices=("rtl", "ltr"), default="rtl")
    ap.add_argument("--out", required=True, help="Output HTML file path")
    args = ap.parse_args(argv)

    issues = json.loads(Path(args.issues).read_text(encoding="utf-8")) if args.issues else []
    if isinstance(issues, dict):
        issues = issues.get("review_issues") or issues.get("issues") or []
    cit_payload = json.loads(Path(args.citations).read_text(encoding="utf-8")) if args.citations else {}
    cit_results = cit_payload.get("results") if isinstance(cit_payload, dict) else cit_payload
    fallback = cit_payload.get("needs_web_fallback") if isinstance(cit_payload, dict) else []
    ms_text = Path(args.manuscript).read_text(encoding="utf-8") if args.manuscript else ""

    html_out = build_triage_html(
        title=args.title,
        issues=issues,
        citation_results=cit_results or [],
        manuscript_text=ms_text,
        direction=args.direction,
        needs_web_fallback=fallback or [],
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")
    print(json.dumps({"status": "OK", "output": str(out_path), "bytes": len(html_out.encode("utf-8"))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

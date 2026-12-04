"""Read-only public metadata verifier for V4.1 reference URLs (titles, HTTP status, section headings)."""
import argparse
import html
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
TITLE_RE = re.compile(r"<title[^>]*>([\s\S]*?)</title>", re.I)
H_RE = re.compile(r"<h([1-3])[^>]*>([\s\S]*?)</h\1>", re.I)
TAG_RE = re.compile(r"<[^>]+>")


def clean_text(raw: str, limit: int = 180) -> str:
    txt = TAG_RE.sub(" ", raw)
    txt = html.unescape(re.sub(r"\s+", " ", txt)).strip()
    return txt[:limit]


def check_url(entry: dict, timeout: int = 10) -> dict:
    url = entry["url"]
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return {**entry, "http_status": None, "access_state": "INVALID_URL", "title": None, "headings": []}
    headers = {"User-Agent": "SIRAG-Reference-Verifier/1.0 (Academic Metadata Check)"}
    try:
        resp = requests.get(url, timeout=timeout, headers=headers, allow_redirects=True, stream=True)
        ctype = (resp.headers.get("content-type") or "").lower()
        body = ""
        if "html" in ctype or "text" in ctype or "json" in ctype or "xml" in ctype:
            chunks = []
            read_bytes = 0
            for chunk in resp.iter_content(chunk_size=16384):
                chunks.append(chunk)
                read_bytes += len(chunk)
                if read_bytes >= 256_000:
                    break
            body = b"".join(chunks).decode(resp.encoding or "utf-8", errors="replace")
        resp.close()
        title_m = TITLE_RE.search(body)
        title = clean_text(title_m.group(1)) if title_m else None
        headings = [clean_text(m.group(2), 120) for m in H_RE.finditer(body)]
        headings = [h for h in headings if h][:8]
        is_pdf = "pdf" in ctype or url.lower().endswith(".pdf")
        state = "WEB_PAGE_CHECKED" if resp.status_code == 200 and not is_pdf else (
            "PDF_HEAD_OR_BINARY_CHECKED" if resp.status_code == 200 and is_pdf else f"HTTP_{resp.status_code}"
        )
        return {
            **entry,
            "http_status": resp.status_code,
            "final_url": resp.url,
            "content_type": ctype.split(";")[0].strip(),
            "access_state": state,
            "title": title,
            "headings": headings,
            "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
    except Exception as exc:
        return {
            **entry,
            "http_status": None,
            "access_state": "UNAVAILABLE",
            "error": type(exc).__name__,
            "title": None,
            "headings": [],
            "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }


def extract_v41_urls(plan_path: Path) -> list[dict]:
    lines = plan_path.read_text(encoding="utf-8").splitlines()
    entries = []
    seen = set()
    row_re = re.compile(r"^\|\s*((?:GRS|GRB)-\d+|X?(?:AR|WR|EX|GIS|NLP)\d+)\s*\|\s*(.+?)\s*\|")
    url_re = re.compile(r"https?://[^\s\)\]>\"']+")
    for i, line in enumerate(lines, 1):
        m = row_re.match(line)
        if not m:
            continue
        rid = m.group(1)
        urls = url_re.findall(line)
        if not urls:
            continue
        url = urls[0].rstrip(".,;:")
        key = (rid, url)
        if key in seen:
            continue
        seen.add(key)
        entries.append({"source_id": rid, "plan_line": i, "url": url})
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan_md", type=Path)
    parser.add_argument("out_json", type=Path)
    args = parser.parse_args()
    entries = extract_v41_urls(args.plan_md)
    results = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = {pool.submit(check_url, e): e for e in entries}
        for fut in as_completed(futs):
            results.append(fut.result())
    results.sort(key=lambda x: x["plan_line"])
    summary = {
        "total_checked": len(results),
        "http_200": sum(1 for r in results if r["http_status"] == 200),
        "non_200": sum(1 for r in results if r["http_status"] not in (None, 200)),
        "unavailable": sum(1 for r in results if r["http_status"] is None),
        "results": results,
    }
    args.out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

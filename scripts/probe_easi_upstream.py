"""Read-only upstream verifier for EASI priority candidates and E1-E14 repositories (pinned commits, licenses, security screening)."""
import json
import re
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
SCAN_JSON = ROOT / "reports" / "v41-easi-upstream-scan.json"
STAGING_JSON = ROOT / "integrations" / "external-skills" / "easi-v41-staging.json"

PRIORITY_TITLES = {
    "Academic Prose Audit",
    "Academic Language Sentence Frame Generator",
    "Academic Style",
    "Scientific Clarity Checker",
    "Academic Advisor",
    "Critique Manuscript",
    "Academic Paper Reviewer",
    "Peer Review Protocol",
    "Literature Matrix",
    "Comparative Synthesis",
    "Statistics Verifier",
    "Reproducibility",
    "Reproducibility Checklist",
    "Geospatial Project Setup",
    "Geospatial Viz Guide",
    "Gis Remote Sensing Guide",
    "Academic Paper Summarizer",
    "Scientific Style",
    "Research Paper Review",
    "Hypothesis Testing",
}

E1_E14_REPOS = [
    {"id": "E1", "name": "K-Dense scientific-agent-skills", "repo": "K-Dense-AI/claude-scientific-skills"},
    {"id": "E2", "name": "K-Dense claude-scientific-writer", "repo": "K-Dense-AI/claude-scientific-writer"},
    {"id": "E4", "name": "citecheck-refs", "repo": "lgruen/citecheck-refs"},
    {"id": "E5", "name": "KalarisLabs citation-verification", "repo": "KalarisLabs/citation-verification"},
    {"id": "E6", "name": "RefChecker", "repo": "microsoft/RefChecker"},
    {"id": "E11", "name": "GeoAI Skills (muend)", "repo": "muend/GeoAI-Skills"},
    {"id": "E12", "name": "MapSmith", "repo": "mapsmith-geo/mapsmith"},
]

INJECTION_RE = re.compile(r"(ignore previous instructions|exfiltrate|curl\s+.*\$|rm\s+-rf|subprocess\.Popen\s*\(.*shell\s*=\s*True)", re.I)  # GQG_ALLOW_PLACEHOLDER
NET_WRITE_RE = re.compile(r"(pip install|npm install|curl\s|wget\s|requests\.(?:post|put)|os\.environ|api[_-]?key)", re.I)


def parse_github_blob(url: str):
    p = urlparse(url)
    if p.netloc != "github.com":
        return None
    parts = [x for x in p.path.split("/") if x]
    if len(parts) >= 5 and parts[2] == "blob":
        owner, repo, _, ref = parts[:4]
        rel_path = "/".join(parts[4:])
        return owner, repo, ref, rel_path
    return None


def inspect_github_repo_and_file(owner: str, repo: str, ref: str, rel_path: str | None, timeout: int = 8) -> dict:
    headers = {"User-Agent": "SIRAG-EASI-Auditor/1.0", "Accept": "application/vnd.github+json"}
    info = {
        "upstream_url": f"https://github.com/{owner}/{repo}",
        "upstream_path": rel_path,
        "pinned_revision": None,
        "source_access": "SOURCE_UNAVAILABLE",
        "license_code": "UNVERIFIED",
        "security_review": "NOT_RUN",
        "security_flags": [],
        "headings": [],
    }
    try:
        r_repo = requests.get(f"https://api.github.com/repos/{owner}/{repo}", headers=headers, timeout=timeout)
        if r_repo.status_code == 200:
            rj = r_repo.json()
            lic = (rj.get("license") or {}).get("spdx_id")
            if lic and lic != "NOASSERTION":
                info["license_code"] = lic
            default_branch = rj.get("default_branch", "main")
            use_ref = default_branch if ref in ("HEAD", None) else ref
            r_ref = requests.get(f"https://api.github.com/repos/{owner}/{repo}/commits/{use_ref}", headers=headers, timeout=timeout)
            if r_ref.status_code == 200:
                info["pinned_revision"] = r_ref.json().get("sha")
        elif r_repo.status_code == 404:
            info["source_access"] = "HTTP_404"
            return info

        # Fallback license check on raw LICENSE if API returned NOASSERTION or rate-limited
        use_ref_raw = info["pinned_revision"] or ref or "HEAD"
        if info["license_code"] == "UNVERIFIED":
            for lfile in ("LICENSE", "LICENSE.md", "LICENSE.txt"):
                rl = requests.get(f"https://raw.githubusercontent.com/{owner}/{repo}/{use_ref_raw}/{lfile}", timeout=timeout)
                if rl.status_code == 200 and len(rl.text) > 20:
                    if "MIT License" in rl.text or "Permission is hereby granted, free of charge" in rl.text:
                        info["license_code"] = "MIT"
                    elif "Apache License" in rl.text:
                        info["license_code"] = "Apache-2.0"
                    else:
                        info["license_code"] = "CUSTOM_LICENSE_PRESENT"
                    break

        if rel_path:
            raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{use_ref_raw}/{rel_path}"
            rf = requests.get(raw_url, timeout=timeout)
            if rf.status_code == 200:
                text = rf.text[:150_000]
                info["source_access"] = "RAW_SKILL_INSPECTED"
                info["bytes"] = len(rf.content)
                info["headings"] = [ln.strip()[:100] for ln in text.splitlines() if ln.startswith("#")][:8]
                flags = []
                if INJECTION_RE.search(text):
                    flags.append("POTENTIAL_INJECTION_PATTERN")
                if NET_WRITE_RE.search(text):
                    flags.append("INSTALL_OR_NETWORK_MENTION")
                info["security_flags"] = flags
                info["security_review"] = "STATIC_TEXT_REVIEWED_WITH_FLAGS" if flags else "STATIC_TEXT_CLEAN"
            else:
                info["source_access"] = f"RAW_HTTP_{rf.status_code}"
        else:
            info["source_access"] = "REPO_METADATA_CHECKED" if info["pinned_revision"] else "SOURCE_UNAVAILABLE"
    except Exception as exc:
        info["source_access"] = f"ERROR_{type(exc).__name__}"
    return info


def main() -> int:
    scan = json.loads(SCAN_JSON.read_text(encoding="utf-8"))
    staging = json.loads(STAGING_JSON.read_text(encoding="utf-8"))
    by_id = {c["atlas_id"]: c for c in staging["candidates"]}

    priority_records = []
    for aid, data in scan.get("atlas_title_candidates", {}).items():
        cand = by_id.get(aid)
        if not cand or cand["title"] not in PRIORITY_TITLES:
            continue
        leads = data.get("shown") or []
        chosen_lead = None
        for lead in leads:
            if lead.get("license") in ("MIT", "Apache-2.0", "BSD-3-Clause"):
                chosen_lead = lead
                break
        if not chosen_lead and leads:
            chosen_lead = leads[0]
        if not chosen_lead:
            continue
        parsed = parse_github_blob(chosen_lead.get("source_url", ""))
        if not parsed:
            priority_records.append({"atlas_id": aid, "title": cand["title"], "topic": cand["topic"], "source_access": "NON_GITHUB_URL"})
            continue
        owner, repo, ref, rel_path = parsed
        inspected = inspect_github_repo_and_file(owner, repo, ref, rel_path)
        priority_records.append({
            "atlas_id": aid,
            "title": cand["title"],
            "topic": cand["topic"],
            "catalog_license": chosen_lead.get("license") or None,
            "author": chosen_lead.get("author"),
            **inspected,
            "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })

    e14_records = []
    for item in E1_E14_REPOS:
        owner, repo = item["repo"].split("/", 1)
        inspected = inspect_github_repo_and_file(owner, repo, "HEAD", "README.md")
        e14_records.append({"id": item["id"], "name": item["name"], **inspected})

    out = {"priority_easi_inspected": priority_records, "e1_e14_inspected": e14_records}
    out_path = ROOT / "reports" / "v41-easi-priority-inspection.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "priority_count": len(priority_records),
        "raw_inspected": sum(1 for r in priority_records if r.get("source_access") == "RAW_SKILL_INSPECTED"),
        "e14_count": len(e14_records),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

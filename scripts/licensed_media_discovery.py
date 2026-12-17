#!/usr/bin/env python3
"""SIRAG Licensed Scientific Media Discovery (Wikimedia Commons & NASA Image Library).

Security & Scientific Honesty Contract:
  - Network is DENIED by default (`approve_network=True` / `--approve-network` required).
  - Accepts ONLY verified open licenses (Public Domain, CC0, CC-BY, CC-BY-SA) and rejects
    all-rights-reserved or unknown-license images.
  - Records exact source URL, author, license, attribution string, and optional SHA-256
    when explicitly downloaded into an authorized project folder (`Visuals/Licensed_Photos/`).
  - Never treats a documentary photo or conceptual diagram as a measured geographic map.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

USER_AGENT = "SIRAG-LicensedMediaDiscovery/1.0 (academic-research; attribution-preserving)"
ALLOWED_HOSTS = frozenset((
    "commons.wikimedia.org",
    "upload.wikimedia.org",
    "images-api.nasa.gov",
    "images-assets.nasa.gov",
))
ALLOWED_LICENSE_RX = re.compile(
    r"(?:public\s*domain|\bpd\b|\bcc0\b|cc[\s-]*by(?:[\s-]*sa)?[\s-]*\d(?:\.\d)?|us\s+government|nasa)",
    re.I,
)
BLOCKED_LICENSE_RX = re.compile(
    r"(?:all\s+rights\s+reserved|copyrighted\s+free\s+use\s+prohibited|non-commercial|\bnc\b|\bnd\b|fair\s+use)",
    re.I,
)
MAX_DOWNLOAD_BYTES = 25 * 1024 * 1024


def strip_html(text: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", str(text or "")).split())


def is_open_license(license_text: str) -> bool:
    clean = strip_html(license_text)
    if not clean:
        return False
    if BLOCKED_LICENSE_RX.search(clean):
        return False
    return bool(ALLOWED_LICENSE_RX.search(clean))


def parse_wikimedia_response(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Filter Wikimedia Commons API JSON to open-licensed scientific/documentary images."""
    pages = (payload.get("query") or {}).get("pages") or {}
    results: list[dict[str, Any]] = []
    for page in pages.values():
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = str(info.get("mime") or "")
        if not mime.startswith("image/"):
            continue
        meta = info.get("extmetadata") or {}
        lic = strip_html((meta.get("LicenseShortName") or {}).get("value") or (meta.get("UsageTerms") or {}).get("value") or "")
        if not is_open_license(lic):
            continue
        author = strip_html((meta.get("Artist") or {}).get("value") or "Unknown contributor")
        title = str(page.get("title") or "").removeprefix("File:")
        img_url = str(info.get("url") or "")
        desc_url = str(info.get("descriptionurl") or "")
        if not img_url.startswith("https://"):
            continue
        results.append({
            "provider": "wikimedia_commons",
            "visual_tier": "LICENSED_PHOTO",
            "title": title,
            "author": author,
            "license": lic,
            "image_url": img_url,
            "source_page_url": desc_url,
            "mime": mime,
            "width": info.get("width"),
            "height": info.get("height"),
            "attribution": f"{title} by {author} ({lic}) via Wikimedia Commons ({desc_url})",
        })
    return results


def parse_nasa_response(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse NASA Image & Video Library API JSON (Public Domain NASA media)."""
    items = (payload.get("collection") or {}).get("items") or []
    results: list[dict[str, Any]] = []
    for item in items:
        data_list = item.get("data") or []
        links = item.get("links") or []
        if not data_list or not links:
            continue
        meta = data_list[0]
        if meta.get("media_type") != "image":
            continue
        img_link = next((lnk.get("href") for lnk in links if lnk.get("rel") == "preview" and str(lnk.get("href", "")).startswith("https://")), None)
        if not img_link:
            continue
        nasa_id = str(meta.get("nasa_id") or "")
        title = str(meta.get("title") or nasa_id)
        center = str(meta.get("center") or "NASA")
        source_url = f"https://images.nasa.gov/details-{urllib.parse.quote(nasa_id)}" if nasa_id else "https://images.nasa.gov/"
        results.append({
            "provider": "nasa_image_library",
            "visual_tier": "LICENSED_PHOTO",
            "title": title,
            "author": center,
            "license": "Public Domain (NASA)",
            "image_url": img_link,
            "source_page_url": source_url,
            "mime": "image/jpeg",
            "width": None,
            "height": None,
            "attribution": f"{title} — {center} / NASA (Public Domain, {source_url})",
        })
    return results


def _fetch_json(url: str, timeout: int = 20) -> dict[str, Any]:
    host = urllib.parse.urlsplit(url).hostname or ""
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"Host not in open-media allowlist: {host}")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(4 * 1024 * 1024)
    return json.loads(raw.decode("utf-8"))


def search_licensed_media(
    query: str,
    *,
    providers: tuple[str, ...] = ("wikimedia", "nasa"),
    limit: int = 5,
    approve_network: bool = False,
) -> dict[str, Any]:
    """Search verified open-licensed scientific/documentary photos when network is explicitly approved."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Non-empty media search query required")
    if not (1 <= int(limit) <= 20):
        raise ValueError("limit must be between 1 and 20")
    if approve_network is not True:
        return {
            "status": "BLOCKED_NETWORK_DENY",
            "query": query,
            "approve_network": False,
            "results": [],
            "reason": "Explicit approve_network=True (--approve-network) required before querying external open-media APIs.",
        }

    found: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    q_enc = urllib.parse.quote(query.strip())

    if "wikimedia" in providers:
        url = (
            "https://commons.wikimedia.org/w/api.php?action=query&format=json"
            f"&generator=search&gsrnamespace=6&gsrsearch={q_enc}&gsrlimit={limit}"
            "&prop=imageinfo&iiprop=url|extmetadata|mime|size"
        )
        try:
            found.extend(parse_wikimedia_response(_fetch_json(url)))
        except Exception as exc:
            errors.append({"provider": "wikimedia", "error": type(exc).__name__})

    if "nasa" in providers:
        url = f"https://images-api.nasa.gov/search?q={q_enc}&media_type=image&page_size={limit}"
        try:
            found.extend(parse_nasa_response(_fetch_json(url)))
        except Exception as exc:
            errors.append({"provider": "nasa", "error": type(exc).__name__})

    return {
        "status": "PASS" if found else ("PARTIAL" if errors else "NO_OPEN_LICENSE_MATCHES"),
        "query": query,
        "approve_network": True,
        "count": len(found),
        "results": found[: limit * len(providers)],
        "errors": errors,
        "limitations": "Documentary photos only; verify relevance, date, and attribution terms manually. Never present as a measured map.",
    }


def download_licensed_item(item: dict[str, Any], target_dir: str | Path, *, approve_network: bool = False) -> dict[str, Any]:
    """Download a single verified open-licensed image into an authorized folder with SHA-256 provenance."""
    if approve_network is not True:
        raise PermissionError("Explicit approve_network=True required to download media")
    if not is_open_license(str(item.get("license") or "")):
        raise ValueError("Refusing to download item without verified open license")
    url = str(item.get("image_url") or "")
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError("Image URL host is outside open-media allowlist")

    out_dir = Path(target_dir).resolve()
    if out_dir.is_symlink():
        raise ValueError("Target directory symlink refused")
    out_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(parsed.path).suffix.lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        ext = ".jpg"
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", str(item.get("title") or "media"))[:64].strip("_") or "media"
    dest = out_dir / f"{safe_stem}{ext}"
    if dest.exists():
        raise FileExistsError(f"Target image already exists: {dest}")

    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read(MAX_DOWNLOAD_BYTES + 1)
    if len(data) > MAX_DOWNLOAD_BYTES:
        raise ValueError("Downloaded image exceeds 25 MB safety limit")
    digest = hashlib.sha256(data).hexdigest()
    dest.write_bytes(data)

    prov = {
        "file": str(dest),
        "sha256": digest,
        "bytes": len(data),
        "visual_tier": "LICENSED_PHOTO",
        "provider": item.get("provider"),
        "license": item.get("license"),
        "author": item.get("author"),
        "source_page_url": item.get("source_page_url"),
        "image_url": url,
        "attribution": item.get("attribution"),
    }
    (out_dir / f"{safe_stem}.provenance.json").write_text(json.dumps(prov, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return prov


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("query", help="Search query for open-licensed scientific/documentary images")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--approve-network", action="store_true")
    ap.add_argument("--providers", default="wikimedia,nasa")
    args = ap.parse_args(argv)
    provs = tuple(p.strip() for p in args.providers.split(",") if p.strip())
    res = search_licensed_media(args.query, providers=provs, limit=args.limit, approve_network=args.approve_network)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

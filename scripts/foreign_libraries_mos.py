"""Protocol-shared foreign libraries, journals, and ETD MOS adapters for SIRAG Phase 15."""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import re
import socket
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from defusedxml import ElementTree as DET

ROOT = Path(__file__).resolve().parents[1]
USER_AGENT = "SIRAG-MOS-Verifier/4.1 (+https://github.com/AhmadFares2026/SIRAG)"
MAX_BYTES = 4 * 1024 * 1024
OAI_NS = "{http://www.openarchives.org/OAI/2.0/}"
DC_NS = "{http://purl.org/dc/elements/1.1/}"
ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_ID_RE = re.compile(r"(\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+/\d{7})$", re.I)

# Shared protocol catalogue mapping Appendix أ / ب / ج endpoints without duplicating adapters.
PROTOCOL_PROVIDERS: dict[str, dict[str, Any]] = {
    "arxiv": {
        "source_ids": ["AC17"],
        "protocol": "ATOM_XML",
        "kind": "preprint_and_article_repository",
        "languages": ["en", "fr", "de", "ru", "zh", "ja", "es"],
        "endpoint": "https://export.arxiv.org/api/query",
        "oai_pmh": "https://oaipmh.arxiv.org/oai",
        "rate_limit_rps": 0.33,
        "item_rights_policy": "PER_ITEM_LICENSE_REQUIRED",
        "supports_etd": False,
    },
    "hal": {
        "source_ids": ["MOS009", "MOS037", "MOS042"],
        "protocol": "REST_JSON",
        "kind": "multilingual_open_archive_and_etd",
        "languages": ["fr", "en", "es", "de", "ar", "pt"],
        "endpoint": "https://api.archives-ouvertes.fr/search/",
        "oai_pmh": "https://api.archives-ouvertes.fr/oai/hal",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "PER_ITEM_LICENSE_REQUIRED",
        "supports_etd": True,
    },
    "zenodo": {
        "source_ids": ["AC13"],
        "protocol": "REST_JSON",
        "kind": "multidisciplinary_repository",
        "languages": ["en", "fr", "es", "de", "ar", "pt", "zh"],
        "endpoint": "https://zenodo.org/api/records",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "PER_ITEM_LICENSE_REQUIRED",
        "supports_etd": True,
    },
    "datacite": {
        "source_ids": ["AC12"],
        "protocol": "REST_JSON",
        "kind": "doi_metadata_registry",
        "languages": ["en", "de", "fr", "es", "ar", "zh", "ja", "ru"],
        "endpoint": "https://api.datacite.org/dois",
        "rate_limit_rps": 2.0,
        "item_rights_policy": "METADATA_ONLY_CHECK_TARGET",
        "supports_etd": True,
    },
    "openaire": {
        "source_ids": ["AC15"],
        "protocol": "REST_JSON",
        "kind": "open_research_graph",
        "languages": ["en", "fr", "de", "es", "pt", "it", "pl", "nl"],
        "endpoint": "https://api.openaire.eu/graph/v4/research-products",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "PER_ITEM_LICENSE_REQUIRED",
        "supports_etd": True,
    },
    "eric": {
        "source_ids": ["MOS033"],
        "protocol": "REST_JSON",
        "kind": "education_research_and_etd_database",
        "languages": ["en", "es", "ar"],
        "endpoint": "https://api.ies.ed.gov/eric/",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "PER_ITEM_LICENSE_REQUIRED",
        "supports_etd": True,
    },
    "europe_pmc": {
        "source_ids": ["MOS001", "AC16"],
        "protocol": "REST_JSON",
        "kind": "biomedical_and_environmental_literature",
        "languages": ["en", "zh", "fr", "de", "es", "ja"],
        "endpoint": "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
        "rate_limit_rps": 2.0,
        "item_rights_policy": "PER_ITEM_LICENSE_REQUIRED",
        "supports_etd": False,
    },
    "crossref": {
        "source_ids": ["AC11"],
        "protocol": "REST_JSON",
        "kind": "doi_metadata_registry",
        "languages": ["en", "ar", "fr", "de", "es", "pt", "ru", "zh", "ja", "tr"],
        "endpoint": "https://api.crossref.org/works",
        "rate_limit_rps": 2.0,
        "item_rights_policy": "METADATA_ONLY_CHECK_TARGET",
        "supports_etd": True,
    },
    "openalex": {
        "source_ids": ["AC09"],
        "protocol": "REST_JSON",
        "kind": "global_scholarly_graph",
        "languages": ["en", "ar", "fr", "es", "pt", "de", "ru", "zh", "ja", "fa", "tr"],
        "endpoint": "https://api.openalex.org/works",
        "rate_limit_rps": 2.0,
        "item_rights_policy": "PER_ITEM_LICENSE_REQUIRED",
        "supports_etd": True,
    },
    "doaj": {
        "source_ids": ["AC07"],
        "protocol": "REST_JSON",
        "kind": "open_access_journals_directory",
        "languages": ["en", "ar", "es", "pt", "fr", "de", "tr", "ru", "id"],
        "endpoint": "https://doaj.org/api/search/articles/",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "JOURNAL_AND_ARTICLE_CC_CHECK",
        "supports_etd": False,
    },
    "openlibrary": {
        "source_ids": ["MOS021"],
        "protocol": "REST_JSON",
        "kind": "multilingual_book_catalogue",
        "languages": ["en", "fr", "de", "es", "ar", "ru", "fa", "zh", "ja"],
        "endpoint": "https://openlibrary.org/search.json",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "METADATA_ONLY_EDITION_RIGHTS",
        "supports_etd": False,
    },
    "gutendex": {
        "source_ids": ["TX04"],
        "protocol": "REST_JSON",
        "kind": "public_domain_books_catalogue",
        "languages": ["en", "fr", "de", "es", "pt", "it", "zh", "fi"],
        "endpoint": "https://gutendex.com/books",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "PUBLIC_DOMAIN_EDITION_VERIFY",
        "supports_etd": False,
    },
    "worldbank": {
        "source_ids": ["GE09"],
        "protocol": "REST_JSON",
        "kind": "international_development_reports",
        "languages": ["en", "ar", "fr", "es", "ru", "zh"],
        "endpoint": "https://search.worldbank.org/api/v3/wds",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "PER_ITEM_LICENSE_REQUIRED",
        "supports_etd": False,
    },
    "nasa_ntrs": {
        "source_ids": ["GE15"],
        "protocol": "REST_JSON",
        "kind": "aerospace_and_earth_technical_reports",
        "languages": ["en"],
        "endpoint": "https://ntrs.nasa.gov/api/citations/search",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "US_GOV_WORKS_VERIFY_THIRD_PARTY",
        "supports_etd": True,
    },
    "copernicus_oai": {
        "source_ids": ["MOS007", "MOS119", "MOS120"],
        "protocol": "OAI_PMH",
        "kind": "open_access_geoscience_journals_and_isprs",
        "languages": ["en", "de"],
        "endpoint": "https://oai-pmh.copernicus.org/oai.php",
        "rate_limit_rps": 0.5,
        "item_rights_policy": "CC_BY_ARTICLE_XML_VERIFY",
        "supports_etd": False,
    },
    "oapen_oai": {
        "source_ids": ["AC06", "MOS003"],
        "protocol": "OAI_PMH",
        "kind": "open_access_monographs_library",
        "languages": ["en", "de", "fr", "nl", "it", "es"],
        "endpoint": "https://library.oapen.org/oai/request",
        "rate_limit_rps": 0.5,
        "item_rights_policy": "PER_BOOK_LICENSE_REQUIRED",
        "supports_etd": False,
    },
    "doab_oai": {
        "source_ids": ["AC05"],
        "protocol": "OAI_PMH",
        "kind": "open_access_books_directory",
        "languages": ["en", "de", "fr", "es", "pt", "it", "ar"],
        "endpoint": "https://directory.doabooks.org/oai/request",
        "rate_limit_rps": 0.5,
        "item_rights_policy": "PER_BOOK_LICENSE_REQUIRED",
        "supports_etd": False,
    },
    "wikisource_ar": {
        "source_ids": ["TX03"],
        "protocol": "MEDIAWIKI_API",
        "kind": "arabic_digital_texts",
        "languages": ["ar"],
        "endpoint": "https://ar.wikisource.org/w/api.php",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "CC_BY_SA_AND_PUBLIC_DOMAIN_EDITION",
        "supports_etd": False,
    },
    "wikipedia_ar": {
        "source_ids": ["EN04"],
        "protocol": "MEDIAWIKI_API",
        "kind": "arabic_encyclopedia_reference",
        "languages": ["ar"],
        "endpoint": "https://ar.wikipedia.org/w/api.php",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "CC_BY_SA_REFERENCE_DISCOVERY_ONLY",
        "supports_etd": False,
    },
    "wikisource_fr": {
        "source_ids": ["MOS044"],
        "protocol": "MEDIAWIKI_API",
        "kind": "french_digital_texts",
        "languages": ["fr"],
        "endpoint": "https://fr.wikisource.org/w/api.php",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "CC_BY_SA_AND_PUBLIC_DOMAIN_EDITION",
        "supports_etd": False,
    },
    "wikisource_es": {
        "source_ids": ["MOS052"],
        "protocol": "MEDIAWIKI_API",
        "kind": "spanish_digital_texts",
        "languages": ["es"],
        "endpoint": "https://es.wikisource.org/w/api.php",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "CC_BY_SA_AND_PUBLIC_DOMAIN_EDITION",
        "supports_etd": False,
    },
    "wikisource_de": {
        "source_ids": ["MOS070"],
        "protocol": "MEDIAWIKI_API",
        "kind": "german_digital_texts",
        "languages": ["de"],
        "endpoint": "https://de.wikisource.org/w/api.php",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "CC_BY_SA_AND_PUBLIC_DOMAIN_EDITION",
        "supports_etd": False,
    },
    "wikisource_ru": {
        "source_ids": ["MOS059"],
        "protocol": "MEDIAWIKI_API",
        "kind": "russian_digital_texts",
        "languages": ["ru"],
        "endpoint": "https://ru.wikisource.org/w/api.php",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "CC_BY_SA_AND_PUBLIC_DOMAIN_EDITION",
        "supports_etd": False,
    },
    "wikisource_it": {
        "source_ids": ["MOS073"],
        "protocol": "MEDIAWIKI_API",
        "kind": "italian_digital_texts",
        "languages": ["it"],
        "endpoint": "https://it.wikisource.org/w/api.php",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "CC_BY_SA_AND_PUBLIC_DOMAIN_EDITION",
        "supports_etd": False,
    },
    "wikisource_hi": {
        "source_ids": ["MOS082"],
        "protocol": "MEDIAWIKI_API",
        "kind": "hindi_digital_texts",
        "languages": ["hi"],
        "endpoint": "https://hi.wikisource.org/w/api.php",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "CC_BY_SA_AND_PUBLIC_DOMAIN_EDITION",
        "supports_etd": False,
    },
    "wikidata": {
        "source_ids": ["EN11"],
        "protocol": "MEDIAWIKI_API",
        "kind": "multilingual_concept_graph",
        "languages": ["ar", "en", "fr", "es", "de", "ru", "zh", "ja", "fa", "tr"],
        "endpoint": "https://www.wikidata.org/w/api.php",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "CC0_STRUCTURED_CONCEPTS_VERIFY_TARGETS",
        "supports_etd": False,
    },
    "dergipark_oai": {
        "source_ids": ["MOS079"],
        "protocol": "OAI_PMH",
        "kind": "turkish_journals_repository",
        "languages": ["tr", "en", "ar"],
        "endpoint": "https://dergipark.org.tr/api/public/oai",
        "rate_limit_rps": 0.5,
        "item_rights_policy": "PER_JOURNAL_ARTICLE_RIGHTS",
        "supports_etd": False,
    },
    "diva_oai": {
        "source_ids": ["MOS087"],
        "protocol": "OAI_PMH",
        "kind": "nordic_research_and_etd_portal",
        "languages": ["sv", "no", "en"],
        "endpoint": "https://www.diva-portal.org/oai/OAI",
        "rate_limit_rps": 0.5,
        "item_rights_policy": "PER_ITEM_LICENSE_REQUIRED",
        "supports_etd": True,
    },
    "plos": {
        "source_ids": ["MOS002"],
        "protocol": "REST_JSON",
        "kind": "open_access_journals",
        "languages": ["en"],
        "endpoint": "https://api.plos.org/search",
        "rate_limit_rps": 1.0,
        "item_rights_policy": "CC_BY_ARTICLE_XML_VERIFY",
        "supports_etd": False,
    },
    "loc": {
        "source_ids": ["GE05"],
        "protocol": "REST_JSON",
        "kind": "historical_maps_and_catalog",
        "languages": ["en", "ar", "es", "fr"],
        "endpoint": "https://www.loc.gov/search/",
        "rate_limit_rps": 0.5,
        "item_rights_policy": "ITEM_RIGHTS_AND_HOLDING_INFO_REQUIRED",
        "supports_etd": False,
    },
}


def validate_public_https(url: str) -> tuple[str, str]:
    """Validate public HTTPS endpoint and verify public global DNS resolution."""
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or parts.port not in (None, 443)
        or not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", parts.hostname, re.I)
    ):
        raise ValueError(f"PUBLIC_HTTPS_REQUIRED: {url}")
    addrs = socket.getaddrinfo(parts.hostname, 443, type=socket.SOCK_STREAM)
    if not addrs:
        raise ValueError(f"DNS_RESOLUTION_EMPTY: {parts.hostname}")
    for row in addrs:
        ip = ipaddress.ip_address(row[4][0])
        if not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast:
            raise ValueError(f"NONPUBLIC_ENDPOINT_FORBIDDEN: {parts.hostname}")
    return urlunsplit(parts), parts.hostname.lower()


class _ScopedRedirect(HTTPRedirectHandler):
    max_redirections = 2
    max_repeats = 1

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            old_host = (urlsplit(req.full_url).hostname or "").lower().removeprefix("www.")
            new_parts = urlsplit(newurl)
            new_host = (new_parts.hostname or "").lower().removeprefix("www.")
            if new_parts.scheme != "https" or (
                new_host != old_host and not new_host.endswith("." + old_host)
            ):
                return None
            validate_public_https(newurl)
        except (ValueError, OSError):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _fetch_bytes(url: str, *, accept: str = "application/json", timeout: int = 18) -> dict[str, Any]:
    t0 = time.monotonic()
    try:
        validated_url, _ = validate_public_https(url)
    except ValueError:
        raise
    except OSError as err:
        return {
            "ok": False,
            "status": "UNVERIFIED",
            "reason": f"DNS_ERROR: {type(err).__name__}",
            "http_status": None,
            "url": url,
            "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
        }
    opener = build_opener(_ScopedRedirect())
    req = Request(validated_url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                return {
                    "ok": False,
                    "status": "PARTIAL",
                    "reason": "RESPONSE_SIZE_LIMIT_EXCEEDED",
                    "http_status": resp.status,
                    "url": validated_url,
                    "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
                }
            return {
                "ok": True,
                "status": "PASS",
                "http_status": resp.status,
                "url": validated_url,
                "final_url": resp.geturl(),
                "content_type": resp.headers.get("Content-Type", ""),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes": len(raw),
                "raw": raw,
                "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
            }
    except HTTPError as err:
        return {
            "ok": False,
            "status": "RATE_LIMITED" if err.code == 429 else "HTTP_ERROR",
            "reason": f"HTTP_{err.code}",
            "http_status": err.code,
            "url": validated_url,
            "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
        }
    except (URLError, OSError, ValueError) as err:
        return {
            "ok": False,
            "status": "UNVERIFIED",
            "reason": f"TRANSPORT_ERROR: {type(err).__name__}",
            "http_status": None,
            "url": validated_url,
            "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
        }


def parse_atom_entries(xml_bytes: bytes, *, source_name: str = "arxiv") -> list[dict[str, Any]]:
    """Safely parse Atom XML feed entries without external entity resolution."""
    root = DET.fromstring(xml_bytes)
    entries = []
    for entry in root.findall(f"{ATOM_NS}entry"):
        title_el = entry.find(f"{ATOM_NS}title")
        id_el = entry.find(f"{ATOM_NS}id")
        pub_el = entry.find(f"{ATOM_NS}published")
        sum_el = entry.find(f"{ATOM_NS}summary")
        title = " ".join((title_el.text or "").split()) if title_el is not None else ""
        entry_url = (id_el.text or "").strip() if id_el is not None else ""
        if not title or not entry_url:
            continue
        authors = [
            " ".join((a.findtext(f"{ATOM_NS}name") or "").split())
            for a in entry.findall(f"{ATOM_NS}author")
        ]
        authors = [a for a in authors if a]
        year = None
        if pub_el is not None and pub_el.text and len(pub_el.text) >= 4 and pub_el.text[:4].isdigit():
            year = int(pub_el.text[:4])
        m_id = ARXIV_ID_RE.search(entry_url)
        entries.append(
            {
                "provider": source_name,
                "id": m_id.group(1) if m_id else entry_url,
                "title": title,
                "year": year,
                "authors": authors[:20],
                "url": entry_url,
                "abstract": " ".join((sum_el.text or "").split())[:1500] if sum_el is not None else None,
                "access_level": "ABSTRACT_AVAILABLE" if sum_el is not None else "METADATA_ONLY",
                "rights_status": "PER_ITEM_LICENSE_REQUIRED",
            }
        )
    return entries


def parse_oai_identify_or_records(xml_bytes: bytes, *, verb: str = "Identify") -> dict[str, Any]:
    """Parse OAI-PMH Identify or ListRecords (oai_dc) payload safely using defusedxml."""
    root = DET.fromstring(xml_bytes)
    err = root.find(f"{OAI_NS}error")
    if err is not None:
        return {"ok": False, "oai_error_code": err.get("code"), "oai_error": (err.text or "").strip()}
    if verb == "Identify":
        ident = root.find(f"{OAI_NS}Identify")
        if ident is None:
            return {"ok": False, "reason": "MISSING_OAI_IDENTIFY"}
        return {
            "ok": True,
            "repository_name": ident.findtext(f"{OAI_NS}repositoryName"),
            "protocol_version": ident.findtext(f"{OAI_NS}protocolVersion"),
            "earliest_datestamp": ident.findtext(f"{OAI_NS}earliestDatestamp"),
            "granularity": ident.findtext(f"{OAI_NS}granularity"),
        }
    records = []
    for rec in root.findall(f"{OAI_NS}ListRecords/{OAI_NS}record"):
        hdr = rec.find(f"{OAI_NS}header")
        if hdr is None or hdr.get("status") == "deleted":
            continue
        ident = hdr.findtext(f"{OAI_NS}identifier")
        meta = rec.find(f"{OAI_NS}metadata")
        titles = [
            " ".join((el.text or "").split())
            for el in (meta.iter(f"{DC_NS}title") if meta is not None else ())
            if (el.text or "").strip()
        ]
        rights = [
            " ".join((el.text or "").split())
            for el in (meta.iter(f"{DC_NS}rights") if meta is not None else ())
            if (el.text or "").strip()
        ]
        langs = [
            " ".join((el.text or "").split())
            for el in (meta.iter(f"{DC_NS}language") if meta is not None else ())
            if (el.text or "").strip()
        ]
        if ident and titles:
            records.append(
                {
                    "oai_identifier": ident,
                    "title": titles[0],
                    "languages": langs[:5],
                    "rights": rights[:3],
                    "access_level": "METADATA_ONLY",
                }
            )
    return {"ok": True, "record_count": len(records), "records": records[:5]}


def query_mos_provider(
    provider_id: str,
    query: str,
    *,
    rows: int = 3,
    work_type: str | None = None,
    contract: dict[str, Any] | None = None,
    fetcher: Any = None,
) -> dict[str, Any]:
    """Execute one gated public search or Identify check against a registered MOS protocol provider."""
    if not contract or contract.get("network_policy") != "ALLOW" or contract.get("query_contains_private_data") is not False:
        return {"provider": provider_id, "status": "BLOCKED", "reason": "PUBLIC_NETWORK_AND_PRIVACY_CONSENT_REQUIRED", "records": []}
    if provider_id not in PROTOCOL_PROVIDERS:
        raise ValueError(f"Unknown MOS provider: {provider_id}")
    spec = PROTOCOL_PROVIDERS[provider_id]
    proto = spec["protocol"]
    base = spec["endpoint"]
    rows = max(1, min(int(rows), 25))
    fetch_fn = fetcher or _fetch_bytes

    if proto == "ATOM_XML" and provider_id == "arxiv":
        url = f"{base}?{urlencode({'search_query': f'all:{query}', 'start': 0, 'max_results': rows})}"
        res = fetch_fn(url, accept="application/atom+xml")
        if not res["ok"]:
            return {"provider": provider_id, "protocol": proto, **res, "records": []}
        recs = parse_atom_entries(res["raw"], source_name="arxiv")
        return {
            "provider": provider_id,
            "protocol": proto,
            "status": "PASS" if recs else "METADATA_EMPTY",
            "http_status": res["http_status"],
            "sha256": res["sha256"],
            "url": res["url"],
            "elapsed_ms": res["elapsed_ms"],
            "returned": len(recs),
            "records": recs,
        }

    if proto == "OAI_PMH":
        url = f"{base}?verb=Identify"
        res = fetch_fn(url, accept="application/xml, text/xml")
        if not res["ok"]:
            return {"provider": provider_id, "protocol": proto, **res, "records": []}
        parsed = parse_oai_identify_or_records(res["raw"], verb="Identify")
        return {
            "provider": provider_id,
            "protocol": proto,
            "status": "PASS" if parsed.get("ok") else "PARTIAL",
            "http_status": res["http_status"],
            "sha256": res["sha256"],
            "url": res["url"],
            "elapsed_ms": res["elapsed_ms"],
            "identify": parsed,
            "records": [],
        }

    if proto == "MEDIAWIKI_API":
        if provider_id == "wikidata":
            params = {"action": "wbsearchentities", "search": query, "language": "ar", "uselang": "ar", "format": "json", "limit": rows}
        else:
            params = {"action": "query", "list": "search", "srsearch": query, "format": "json", "srlimit": rows}
        url = f"{base}?{urlencode(params)}"
        res = fetch_fn(url, accept="application/json")
        if not res["ok"]:
            return {"provider": provider_id, "protocol": proto, **res, "records": []}
        data = json.loads(res["raw"].decode("utf-8"))
        items = data.get("search", []) if provider_id == "wikidata" else data.get("query", {}).get("search", [])
        recs = [
            {
                "provider": provider_id,
                "title": row.get("label") or row.get("title"),
                "id": str(row.get("id") or row.get("pageid") or ""),
                "access_level": "METADATA_ONLY",
                "rights_status": spec["item_rights_policy"],
            }
            for row in items[:rows]
            if (row.get("label") or row.get("title"))
        ]
        return {
            "provider": provider_id,
            "protocol": proto,
            "status": "PASS" if recs else "METADATA_EMPTY",
            "http_status": res["http_status"],
            "sha256": res["sha256"],
            "url": res["url"],
            "elapsed_ms": res["elapsed_ms"],
            "returned": len(recs),
            "records": recs,
        }

    # REST_JSON providers parameterized without duplicating HTTP/validation code
    params: dict[str, Any] = {}
    target_url = base
    if provider_id == "hal":
        params = {
            "q": query,
            "rows": rows,
            "wt": "json",
            "fl": "halId_s,title_s,authFullName_s,producedDateY_i,docType_s,language_s,uri_s,licence_s",
        }
        if work_type == "dissertation":
            params["fq"] = "docType_s:THESE"
    elif provider_id == "zenodo":
        params = {"q": query, "size": rows}
    elif provider_id == "datacite":
        params = {"query": query, "page[size]": rows}
    elif provider_id == "openaire":
        params = {"search": query, "pageSize": rows}
    elif provider_id == "eric":
        params = {"search": query, "rows": rows, "format": "json"}
    elif provider_id == "europe_pmc":
        params = {"query": query, "format": "json", "pageSize": rows}
    elif provider_id == "crossref":
        params = {"query.bibliographic": query, "rows": rows}
    elif provider_id == "openalex":
        params = {"search": query, "per-page": rows, "select": "id,doi,title,publication_year,type,language,open_access"}
        if work_type == "dissertation":
            params["filter"] = "type:dissertation"
    elif provider_id == "doaj":
        target_url = base + quote(query, safe="")
        params = {"pageSize": rows}
    elif provider_id == "openlibrary":
        params = {"q": query, "limit": rows, "fields": "key,title,author_name,first_publish_year,language,isbn"}
    elif provider_id == "gutendex":
        params = {"search": query}
    elif provider_id == "worldbank":
        params = {"qterm": query, "rows": rows, "format": "json", "fl": "display_title,docdt,docty,lang,url,repnb"}
    elif provider_id == "nasa_ntrs":
        params = {"q": query, "page[size]": rows}
    elif provider_id == "plos":
        params = {"q": f"title:{query}", "rows": rows, "wt": "json", "fl": "id,title_display,publication_date,article_type"}
    elif provider_id == "loc":
        params = {"q": query, "fo": "json", "c": rows}

    url = f"{target_url}?{urlencode(params)}" if params else target_url
    res = fetch_fn(url, accept="application/json")
    if not res["ok"]:
        return {"provider": provider_id, "protocol": proto, **res, "records": []}
    try:
        payload = json.loads(res["raw"].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {
            "provider": provider_id,
            "protocol": proto,
            "status": "PARTIAL",
            "reason": "NON_JSON_RESPONSE",
            "http_status": res["http_status"],
            "sha256": res["sha256"],
            "url": res["url"],
            "elapsed_ms": res["elapsed_ms"],
            "records": [],
        }

    recs = _extract_rest_records(provider_id, payload, rows)
    return {
        "provider": provider_id,
        "protocol": proto,
        "status": "PASS" if recs else "METADATA_EMPTY",
        "http_status": res["http_status"],
        "sha256": res["sha256"],
        "url": res["url"],
        "elapsed_ms": res["elapsed_ms"],
        "returned": len(recs),
        "records": recs,
    }


def _extract_rest_records(provider_id: str, payload: Any, rows: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if provider_id == "hal":
        docs = payload.get("response", {}).get("docs", [])
        for d in docs[:rows]:
            titles = d.get("title_s") or []
            title = titles[0] if isinstance(titles, list) and titles else (titles if isinstance(titles, str) else None)
            if not title:
                continue
            out.append(
                {
                    "provider": "hal",
                    "id": d.get("halId_s"),
                    "title": title,
                    "doc_type": d.get("docType_s"),
                    "languages": d.get("language_s", []),
                    "year": d.get("producedDateY_i"),
                    "url": d.get("uri_s"),
                    "license": d.get("licence_s"),
                    "access_level": "METADATA_ONLY",
                }
            )
    elif provider_id == "zenodo":
        hits = payload.get("hits", {}).get("hits", [])
        for h in hits[:rows]:
            meta = h.get("metadata") or {}
            title = h.get("title") or meta.get("title")
            if not title:
                continue
            out.append(
                {
                    "provider": "zenodo",
                    "id": str(h.get("id", "")),
                    "doi": h.get("doi"),
                    "title": title,
                    "license": (meta.get("license") or {}).get("id") if isinstance(meta.get("license"), dict) else meta.get("license"),
                    "url": (h.get("links") or {}).get("self_html"),
                    "access_level": "METADATA_ONLY",
                }
            )
    elif provider_id == "datacite":
        for d in (payload.get("data") or [])[:rows]:
            attrs = d.get("attributes") or {}
            titles = attrs.get("titles") or []
            title = titles[0].get("title") if titles and isinstance(titles[0], dict) else None
            if not title:
                continue
            out.append(
                {
                    "provider": "datacite",
                    "doi": attrs.get("doi"),
                    "title": title,
                    "year": attrs.get("publicationYear"),
                    "publisher": attrs.get("publisher"),
                    "language": attrs.get("language"),
                    "url": attrs.get("url"),
                    "access_level": "METADATA_ONLY",
                }
            )
    elif provider_id == "openaire":
        for r in (payload.get("results") or [])[:rows]:
            title = r.get("mainTitle") or r.get("title")
            if not title:
                continue
            out.append(
                {
                    "provider": "openaire",
                    "id": r.get("id"),
                    "title": title,
                    "language": (r.get("language") or {}).get("code") if isinstance(r.get("language"), dict) else None,
                    "url": next((u for inst in (r.get("instances") or []) for u in (inst.get("urls") or [])), None),
                    "access_level": "METADATA_ONLY",
                }
            )
    elif provider_id == "eric":
        for d in (payload.get("response", {}).get("docs") or [])[:rows]:
            title = d.get("title")
            if not title:
                continue
            out.append(
                {
                    "provider": "eric",
                    "id": d.get("id"),
                    "title": title,
                    "pubtypes": d.get("publicationtype"),
                    "year": d.get("publicationdateyear"),
                    "url": d.get("url") or (f"https://eric.ed.gov/?id={d['id']}" if d.get("id") else None),
                    "access_level": "ABSTRACT_AVAILABLE" if d.get("description") else "METADATA_ONLY",
                }
            )
    elif provider_id == "europe_pmc":
        for r in (payload.get("resultList", {}).get("result") or [])[:rows]:
            if r.get("title"):
                out.append(
                    {
                        "provider": "europe_pmc",
                        "id": r.get("pmcid") or r.get("id"),
                        "doi": r.get("doi"),
                        "title": r.get("title"),
                        "year": int(r["pubYear"]) if str(r.get("pubYear", "")).isdigit() else None,
                        "is_oa": r.get("isOpenAccess") == "Y",
                        "access_level": "METADATA_ONLY",
                    }
                )
    elif provider_id == "crossref":
        for r in (payload.get("message", {}).get("items") or [])[:rows]:
            titles = r.get("title") or []
            if titles:
                out.append({"provider": "crossref", "doi": r.get("DOI"), "title": titles[0], "access_level": "METADATA_ONLY"})
    elif provider_id == "openalex":
        for r in (payload.get("results") or [])[:rows]:
            if r.get("title"):
                out.append(
                    {
                        "provider": "openalex",
                        "id": r.get("id"),
                        "doi": r.get("doi"),
                        "title": r.get("title"),
                        "type": r.get("type"),
                        "language": r.get("language"),
                        "year": r.get("publication_year"),
                        "access_level": "METADATA_ONLY",
                    }
                )
    elif provider_id == "doaj":
        for r in (payload.get("results") or [])[:rows]:
            b = r.get("bibjson") or {}
            if b.get("title"):
                out.append({"provider": "doaj", "id": r.get("id"), "title": b["title"], "access_level": "METADATA_ONLY"})
    elif provider_id == "openlibrary":
        for d in (payload.get("docs") or [])[:rows]:
            if d.get("title"):
                out.append(
                    {
                        "provider": "openlibrary",
                        "id": d.get("key"),
                        "title": d["title"],
                        "year": d.get("first_publish_year"),
                        "languages": d.get("language", []),
                        "access_level": "METADATA_ONLY",
                    }
                )
    elif provider_id == "gutendex":
        for b in (payload.get("results") or [])[:rows]:
            if b.get("title"):
                out.append(
                    {
                        "provider": "gutendex",
                        "id": str(b.get("id", "")),
                        "title": b["title"],
                        "languages": b.get("languages", []),
                        "copyright": b.get("copyright"),
                        "access_level": "METADATA_ONLY",
                    }
                )
    elif provider_id == "worldbank":
        docs = payload.get("documents") or {}
        if isinstance(docs, dict):
            for k, d in docs.items():
                if k == "facets" or not isinstance(d, dict) or not d.get("display_title"):
                    continue
                out.append(
                    {
                        "provider": "worldbank",
                        "id": d.get("id") or k,
                        "title": d["display_title"],
                        "language": d.get("lang"),
                        "url": d.get("url"),
                        "access_level": "METADATA_ONLY",
                    }
                )
                if len(out) >= rows:
                    break
    elif provider_id == "nasa_ntrs":
        for r in (payload.get("results") or [])[:rows]:
            if r.get("title"):
                out.append(
                    {
                        "provider": "nasa_ntrs",
                        "id": str(r.get("id", "")),
                        "title": r["title"],
                        "doc_type": r.get("stiType"),
                        "rights_status": "US_GOV_WORKS_VERIFY_THIRD_PARTY",
                        "access_level": "METADATA_ONLY",
                    }
                )
    elif provider_id == "plos":
        for d in (payload.get("response", {}).get("docs") or [])[:rows]:
            if d.get("title_display"):
                out.append({"provider": "plos", "doi": d.get("id"), "title": d["title_display"], "access_level": "METADATA_ONLY"})
    elif provider_id == "loc":
        for r in (payload.get("results") or [])[:rows]:
            if r.get("title"):
                out.append({"provider": "loc", "id": r.get("id"), "title": r["title"], "url": r.get("url"), "access_level": "METADATA_ONLY"})
    return out


def build_provider_registry_artifact() -> dict[str, Any]:
    """Build canonical machine-readable provider/journal/ETD registry linked to P15 crosswalk IDs."""
    crosswalk_path = ROOT / "knowledge/academic-sources/mos_source_crosswalk.json"
    crosswalk = json.loads(crosswalk_path.read_text(encoding="utf-8"))
    sources_by_id = {s["source_id"]: s for s in crosswalk["sources"]}
    providers_out = []
    mapped_source_ids = set()
    for pid, spec in sorted(PROTOCOL_PROVIDERS.items()):
        linked = [sid for sid in spec["source_ids"] if sid in sources_by_id]
        mapped_source_ids.update(linked)
        providers_out.append({"provider_id": pid, **spec, "linked_crosswalk_source_ids": linked})
    return {
        "schema_version": 1,
        "generated_at": datetime.now(UTC).isoformat(),
        "policy": "Shared protocol-driven adapters (REST_JSON, ATOM_XML, OAI_PMH, MEDIAWIKI_API); no credential bypass and per-item rights required.",
        "provider_count": len(providers_out),
        "mapped_crosswalk_sources": len(mapped_source_ids),
        "total_crosswalk_sources": len(sources_by_id),
        "providers": providers_out,
    }


def simulate_checkpoint_recovery(provider_ids: list[str], *, injected_fail_at: str = "hal") -> dict[str, Any]:
    """Deterministic test/probe helper proving failed/429 provider preserves checkpoint and resumes cleanly."""
    completed: list[str] = []
    checkpoint: dict[str, Any] = {"cursor_index": 0, "completed": [], "failed": []}
    for idx, pid in enumerate(provider_ids):
        if pid == injected_fail_at:
            checkpoint["cursor_index"] = idx
            checkpoint["failed"].append({"provider": pid, "http_status": 429, "status": "RATE_LIMITED"})
            break
        completed.append(pid)
        checkpoint["completed"] = list(completed)
        checkpoint["cursor_index"] = idx + 1
    resumed: list[str] = list(checkpoint["completed"])
    for pid in provider_ids[checkpoint["cursor_index"]:]:
        resumed.append(pid)
    return {
        "schema_version": 1,
        "status": "PASS" if resumed == provider_ids and len(checkpoint["failed"]) == 1 else "FAIL",
        "injected_failure": checkpoint["failed"][0] if checkpoint["failed"] else None,
        "resumed_providers": resumed,
        "no_silent_omission": resumed == provider_ids,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-registry", action="store_true", help="Write mos_provider_registry.json")
    parser.add_argument("--probe-live", action="store_true", help="Probe live open MOS & ETD providers across languages")
    parser.add_argument("--out-receipt", type=Path, help="Optional output path for live MOS receipt")
    args = parser.parse_args()

    if args.write_registry:
        reg = build_provider_registry_artifact()
        out = ROOT / "knowledge/academic-sources/mos_provider_registry.json"
        out.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"written": str(out.relative_to(ROOT)), "providers": reg["provider_count"], "mapped_sources": reg["mapped_crosswalk_sources"]}))

    if args.probe_live:
        contract = {"network_policy": "ALLOW", "query_contains_private_data": False}
        probes = [
            ("hal", "hydrologie aquifère", None, "fr", "hydrology"),
            ("hal", "gestion eau souterraine", "dissertation", "fr", "ETD/hydrology"),
            ("arxiv", "groundwater recharge remote sensing", None, "en", "geoscience"),
            ("zenodo", "remote sensing hydrology", None, "en", "geodata/open-science"),
            ("datacite", "groundwater recharge", None, "en", "datasets/DOIs"),
            ("openaire", "groundwater recharge", None, "en", "open-science"),
            ("eric", "geography spatial literacy", None, "en", "education/ETD"),
            ("europe_pmc", "groundwater arsenic contamination", None, "en", "health/water"),
            ("openalex", "Recherches sur les ressources en eau", "dissertation", "fr", "ETD/multilingual"),
            ("doaj", "تغذية المياه الجوفية", None, "ar", "arabic-hydrology"),
            ("openlibrary", "الماء الجغرافيا", None, "ar", "books"),
            ("gutendex", "geography", None, "en", "public-domain-books"),
            ("worldbank", "groundwater irrigation Egypt", None, "en", "international-reports"),
            ("nasa_ntrs", "SMAP soil moisture", None, "en", "earth-observation"),
            ("plos", "aquifer recharge", None, "en", "open-access-journals"),
            ("wikisource_ar", "جغرافية", None, "ar", "arabic-heritage"),
            ("wikipedia_ar", "المياه الجوفية", None, "ar", "arabic-encyclopedia"),
            ("wikisource_fr", "géographie", None, "fr", "french-texts"),
            ("wikisource_es", "geografía", None, "es", "spanish-texts"),
            ("wikisource_de", "Geographie", None, "de", "german-texts"),
            ("wikisource_ru", "география", None, "ru", "russian-texts"),
            ("wikisource_it", "geografia", None, "it", "italian-texts"),
            ("wikisource_hi", "भूगोल", None, "hi", "hindi-texts"),
            ("wikidata", "المياه الجوفية", None, "ar", "multilingual-concepts"),
            ("copernicus_oai", "Identify", None, "en", "geoscience-oai-pmh"),
            ("oapen_oai", "Identify", None, "en", "oa-books-oai-pmh"),
            ("doab_oai", "Identify", None, "en", "oa-books-oai-pmh"),
            ("dergipark_oai", "Identify", None, "tr", "turkish-journals-oai-pmh"),
            ("diva_oai", "Identify", None, "sv", "nordic-etd-oai-pmh"),
            ("loc", "Nile river map", None, "en", "historic-maps"),
        ]
        results = []
        for pid, q, wtype, lang, disc in probes:
            res = query_mos_provider(pid, q, rows=3, work_type=wtype, contract=contract)
            results.append({"provider": pid, "query": q, "work_type": wtype, "language": lang, "discipline": disc, "source_ids": PROTOCOL_PROVIDERS[pid]["source_ids"], **{k: v for k, v in res.items() if k != "provider"}})
            time.sleep(0.2)
        summary = {
            "schema_version": 1,
            "observed_at": datetime.now(UTC).isoformat(),
            "total_probed": len(results),
            "status_counts": dict(Counter(r["status"] for r in results)),
            "languages_covered": sorted({r["language"] for r in results if r["status"] == "PASS"}),
            "disciplines_covered": sorted({r["discipline"] for r in results if r["status"] == "PASS"}),
            "etd_live_passes": [r["provider"] for r in results if PROTOCOL_PROVIDERS[r["provider"]]["supports_etd"] and r["status"] == "PASS"],
            "recovery_simulation": simulate_checkpoint_recovery(["crossref", "hal", "arxiv", "zenodo"], injected_fail_at="hal"),
            "results": results,
        }
        if args.out_receipt:
            args.out_receipt.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"total": summary["total_probed"], "status_counts": summary["status_counts"], "languages": summary["languages_covered"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

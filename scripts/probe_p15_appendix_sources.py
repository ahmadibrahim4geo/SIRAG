"""Check public endpoints from the P15 source plan without ingesting publication text."""

import argparse
import hashlib
import ipaddress
import json
import re
import socket
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from functools import lru_cache
from html.parser import HTMLParser
from http.client import HTTPException, InvalidURL
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


MAX_PREFIX = 96 * 1024
RIGHTS_PREFIX = 256 * 1024
LICENSE_URL = re.compile(
    r"https?://(?:www\.)?creativecommons\.org/(?:licenses/(?:by|by-(?:nc|nd|sa|nc-sa|nc-nd))"
    r"|publicdomain/(?:zero|mark))/[1-4]\.\d(?:/(?:[a-z][a-z]|igo))?/?", re.I)
RIGHTS_FIELDS = {"dc.rights", "dcterms.rights", "dcterms.license", "cc:license",
                 "citation_license", "license", "copyright"}
GATE_TITLES = ("just a moment", "attention required", "access denied", "verify you are human",
               "forbidden", "request rejected", "robot check", "website blocked", "login required",
               "request blocked", "error 403", "page not found", "404 not found", "captcha")
RIGHTS_LABEL = re.compile(
    r"copyright|licen[sc](?:e|ing)|re-?use|rights\s*(?:and|&)\s*access|droit[s]?\s+d['’]auteur"
    r"|réutilisation|derechos de autor|direitos autorais|urheberrecht|nutzungsrechte"
    r"|حقوق النشر|حقوق الاستخدام|إعادة الاستخدام|الترخيص|حق نشر|حق مؤلف"
    r"|著作権|版权|版權|авторск\w+ прав", re.I)
ITEM_PATH = re.compile(
    r"/(?:article/view/\d+|articles/(?:PMC\d+|\d[^/]*|s\d{4,}[^/]+)|"
    r"doi/(?:full/|abs/)?10\.\d{4,}/|handle/\d|stories/\d|record/\d|books/\d|items/[\da-f]{8}-|"
    r"abs/\d{4}\.\d{4,}|\d{4}-\d{4}/\d+/\d+/\d+)", re.I)
ITEM_META = {"citation_title", "citation_doi", "citation_language", "citation_publication_date",
             "citation_journal_title", "citation_issn", "dc.identifier.doi", "dcterms.identifier"}
NON_RECORD_SUFFIX = re.compile(r"(?:\.(?:png|jpe?g|gif|svg|webp|pdf|zip|xml|json)|/pdf|/download)/?$", re.I)


def web_url(url):
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None or
            parts.port not in (None, 443) or "." not in parts.hostname or
            not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", parts.hostname, re.I)):
        raise ValueError("PUBLIC_HTTPS_ENDPOINT_REQUIRED")
    return parts


@lru_cache(maxsize=512)
def assert_public_dns(host):
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(row[4][0]).is_global for row in addresses):
        raise ValueError("NONPUBLIC_ENDPOINT")


def visible_url(url):
    parts = urlsplit(url)
    return urlunsplit(parts._replace(query="", fragment=""))


def host_key(host):
    return host.lower().removeprefix("www.")


class ScopedRedirect(HTTPRedirectHandler):
    max_redirections = 2
    max_repeats = 1

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        initial, target = urlsplit(req.full_url), urlsplit(newurl)
        try:
            web_url(newurl)
            source_host, target_host = host_key(initial.hostname), host_key(target.hostname)
            if target_host != source_host and not target_host.endswith("." + source_host):
                return None
            assert_public_dns(target.hostname)
        except (ValueError, OSError):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class PublicPageMetadata(HTMLParser):
    def __init__(self, origin):
        super().__init__(convert_charrefs=True)
        self.origin = origin
        self.reading_title = False
        self.title_parts = []
        self.interface_language = None
        self.rights_fields = set()
        self.license_links = set()

    def handle_starttag(self, tag, attributes):
        fields = dict(attributes)
        if tag == "html" and self.interface_language is None:
            lang = fields.get("lang") or fields.get("xml:lang") or ""
            if re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8}){0,4}", lang):
                self.interface_language = lang
        if tag == "title":
            self.reading_title = True
        if tag == "meta":
            name = (fields.get("name") or fields.get("property") or "").lower()
            value = (fields.get("content") or "").strip()
            if name in RIGHTS_FIELDS and value:
                self.rights_fields.add(name)
                if LICENSE_URL.fullmatch(value):
                    self.license_links.add(value)
        if tag in ("a", "link") and "license" in (fields.get("rel") or "").lower().split():
            self.rights_fields.add("rel=license")
            resolved = urljoin(self.origin, fields.get("href") or "")
            if LICENSE_URL.fullmatch(resolved):
                self.license_links.add(resolved)

    def handle_endtag(self, tag):
        if tag == "title":
            self.reading_title = False

    def handle_data(self, data):
        if self.reading_title and not self.title_parts:
            self.title_parts.append(data[:300])


class RightsLinkMetadata(PublicPageMetadata):
    def __init__(self, origin):
        super().__init__(origin)
        self.current_link = None
        self.policy_links = {}

    def handle_starttag(self, tag, attributes):
        super().handle_starttag(tag, attributes)
        if tag == "a":
            fields = dict(attributes)
            self.current_link = (fields.get("href") or "", [fields.get("aria-label") or ""])

    def handle_data(self, data):
        super().handle_data(data)
        if self.current_link and len(self.current_link[1]) < 16:
            self.current_link[1].append(data[:140])

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if tag != "a" or self.current_link is None:
            return
        href, chunks = self.current_link
        self.current_link = None
        if not href or len(href) > 1000 or href.startswith(("#", "mailto:", "javascript:")):
            return
        label = " ".join(" ".join(chunks).split())[:140]
        try:
            resolved = urljoin(self.origin, href)
            target = web_url(resolved)
        except ValueError:
            return
        if (host_key(target.hostname) != host_key(urlsplit(self.origin).hostname) or target.query or
                visible_url(resolved) == visible_url(self.origin)):
            return
        label_match = RIGHTS_LABEL.search(label)
        path_match = RIGHTS_LABEL.search(target.path)
        if label_match or path_match:
            safe_path = quote(target.path, safe="/:@!$&'()*+,;=%")
            policy = urlunsplit(target._replace(path=safe_path, query="", fragment=""))
            self.policy_links.setdefault(policy, (0 if label_match else 1, label))

    def candidates(self):
        return [{"url":url,"label":label or None}
                for url, (_, label) in sorted(self.policy_links.items(), key=lambda row: (row[1][0], row[0]))[:5]]


class ItemRightsMetadata(RightsLinkMetadata):
    def __init__(self, origin):
        super().__init__(origin)
        self.items = {}
        self.item_metadata = {}
        self.item_licenses = {}

    def handle_starttag(self, tag, attributes):
        super().handle_starttag(tag, attributes)
        fields = dict(attributes)
        if tag == "meta":
            name = (fields.get("name") or fields.get("property") or "").lower()
            value = " ".join((fields.get("content") or "").split())
            if name in ITEM_META and value:
                self.item_metadata.setdefault(name, value[:350])
            if name in RIGHTS_FIELDS and LICENSE_URL.fullmatch(value):
                self.item_licenses.setdefault(name, value)
        if tag == "a" and len(self.items) < 8:
            href = fields.get("href") or ""
            if not href or len(href) > 700:
                return
            try:
                url = urljoin(self.origin, href)
                target = web_url(url)
            except ValueError:
                return
            if (not target.query and host_key(target.hostname) == host_key(urlsplit(self.origin).hostname)
                    and ITEM_PATH.search(target.path) and not NON_RECORD_SUFFIX.search(target.path)
                    and visible_url(url) != visible_url(self.origin)):
                self.items.setdefault(visible_url(url), None)


def observe_page(raw, charset, origin, *, find_policy=False, find_items=False):
    document = (ItemRightsMetadata(origin) if find_items else
                RightsLinkMetadata(origin) if find_policy else PublicPageMetadata(origin))
    try:
        html = raw.decode(charset or "utf-8", errors="replace")
    except LookupError:
        html = raw.decode("utf-8", errors="replace")
    document.feed(html)
    title = " ".join(" ".join(document.title_parts).split())
    blocked = any(title.lower().startswith(phrase) for phrase in GATE_TITLES)
    if blocked:
        return {"result":"ACCESS_WALL", "title":title}
    return {"result":"PAGE_METADATA_OBSERVED" if title else "HTTP_BODY_NO_PAGE_METADATA",
            "title":title or None, "declared_interface_language":document.interface_language,
            "page_rights_indicators":sorted(document.rights_fields), "page_license_links":sorted(document.license_links),
            **({"policy_links":document.candidates()} if find_policy or find_items else {}),
            **({"item_candidates":list(document.items), "work_metadata":document.item_metadata,
                "work_license_fields":document.item_licenses} if find_items else {})}


def probe_endpoint(url, opener=None, *, find_policy=False, find_items=False):
    receipt = {"requested_url":url, "checked_at":datetime.now(UTC).isoformat(timespec="seconds"),
               "license_scope":"ENDPOINT_ONLY", "item_reuse_verified":False}
    try:
        target = web_url(url)
        if opener is None:
            assert_public_dns(target.hostname)
            opener = build_opener(ScopedRedirect())
        request = Request(url, headers={"Accept":"text/html, application/json, application/xml;q=0.6, */*;q=0.2",
                                       "User-Agent":"SIRAG-P15-Source-Verification/1"})
        with opener.open(request, timeout=7) as response:
            mime = response.headers.get_content_type()
            receipt.update(http_status=response.status, resolved_url=visible_url(response.geturl()), media_type=mime)
            if mime not in {"text/html", "application/xhtml+xml"}:
                return {**receipt, "result":"HTTP_MEDIA_HEADER_ONLY"}
            prefix = response.read(RIGHTS_PREFIX if find_policy or find_items else MAX_PREFIX)
            return {**receipt, "prefix_bytes":len(prefix), "prefix_sha256":hashlib.sha256(prefix).hexdigest(),
                    **observe_page(prefix, response.headers.get_content_charset(), response.geturl(),
                                   find_policy=find_policy, find_items=find_items)}
    except HTTPError as error:
        result = ("REDIRECT_REQUIRES_REVIEW" if 300 <= error.code < 400 else
                  "ACCESS_RESTRICTED" if error.code in (401, 403, 429, 451) else
                  "HTTP_ERROR")
        receipt.update(result=result, http_status=error.code)
        if result == "REDIRECT_REQUIRES_REVIEW":
            receipt["redirect_host"] = urlsplit(urljoin(url, error.headers.get("Location", ""))).hostname
    except (ValueError, InvalidURL) as error:
        receipt.update(result="ENDPOINT_OUTSIDE_PROBE_SCOPE",
                       reason=str(error) if str(error).isupper() else "INVALID_ENDPOINT_OR_RESPONSE")
    except (URLError, OSError, TimeoutError, HTTPException) as error:
        cause = getattr(error, "reason", error)
        disposition = ("DNS_UNRESOLVED" if isinstance(cause, socket.gaierror) else
                       "TIMEOUT" if isinstance(cause, TimeoutError) else "TRANSPORT_ERROR")
        receipt.update(result=disposition, error_type=type(cause).__name__)
    return receipt


def batch_probe(inventory, *, retry_transient=False):
    rows = inventory["entries"] + inventory["academic_candidates"]
    by_url = defaultdict(list)
    for row in rows:
        url = inventory_url(row)
        by_url[url].append(row.get("entry_id", row.get("candidate_id")))
    by_host = defaultdict(list)
    for url in by_url:
        by_host[host_key(urlsplit(url).hostname)].append(url)

    def check_host(urls):
        results = []
        for url in urls:
            check = probe_endpoint(url)
            results.append(check)
            if check.get("http_status") == 429:
                results.extend({"requested_url":remaining, "result":"SKIPPED_RATE_LIMIT",
                                "license_scope":"ENDPOINT_ONLY","item_reuse_verified":False}
                               for remaining in urls[len(results):])
                break
        return results

    with ThreadPoolExecutor(max_workers=8) as workers:
        observations = [item for result in workers.map(check_host, by_host.values()) for item in result]
    retries = []
    if retry_transient:
        retries = [item for item in observations if item["result"] == "TIMEOUT" or
                   item.get("error_type") in ("ConnectionResetError", "RemoteDisconnected")]
        for item in retries:
            item["retry"] = probe_endpoint(item["requested_url"])
    for item in observations:
        item["plan_rows"] = by_url[item["requested_url"]]
    return {"schema_version":1,"status_v14":"PARTIAL","plan_sha256":inventory["plan_sha256"],
            "scope":"Public endpoint and HTML-page declarations only. Every item licence needs its own evidence.",
            "planned_rows":len(rows),"unique_requested_endpoints":len(by_url),
            "endpoint_results":dict(Counter(item["result"] for item in observations)),
            "effective_endpoint_results":dict(Counter(item.get("retry", item)["result"] for item in observations)),
            "retried_endpoints":len(retries),
            "observations":observations}


def inventory_url(row):
    original = row["urls"][0]
    parsed = urlsplit(original)
    return urlunsplit(parsed._replace(scheme="https" if parsed.scheme == "http" else parsed.scheme, fragment=""))


def review_open_rights(inventory, review, prior_endpoints):
    plan = inventory["plan_sha256"]
    if any(source["plan_sha256"] != plan for source in (review, prior_endpoints)):
        raise ValueError("Rights targets and endpoint results must use the same P15 plan")
    open_ids = {row["id"] for row in review["rows"] if row["status_v14"] == "NOT_RUN"}
    routes = {row.get("entry_id", row.get("candidate_id")): inventory_url(row)
              for row in inventory["entries"] + inventory["academic_candidates"]}
    prior = {row["requested_url"]:row.get("retry", row) for row in prior_endpoints["observations"]}
    by_host = defaultdict(list)
    for url in sorted({routes[row] for row in open_ids}):
        by_host[host_key(urlsplit(url).hostname)].append(url)

    def policy_checks(urls):
        results = {}
        limited = any(prior[url].get("http_status") == 429 for url in urls)
        for url in urls:
            history = prior[url]
            if limited or history["result"] != "PAGE_METADATA_OBSERVED":
                result = {"state":"REQUIRES_OFFICIAL_ALTERNATIVE","previous_endpoint_result":history["result"]}
            else:
                landing = probe_endpoint(url, find_policy=True)
                candidates = landing.get("policy_links", ())
                result = {"landing":landing, "state":"NO_POLICY_LINK_OBSERVED"}
                if landing["result"] != "PAGE_METADATA_OBSERVED":
                    result["state"] = "REQUIRES_OFFICIAL_ALTERNATIVE"
                elif candidates:
                    policy_url = candidates[0]["url"]
                    policy = probe_endpoint(policy_url)
                    result.update(policy=policy, state="POLICY_PAGE_OBSERVED" if
                                  policy["result"] == "PAGE_METADATA_OBSERVED" else "POLICY_PAGE_UNVERIFIED")
                    limited = policy.get("http_status") == 429
                limited = limited or landing.get("http_status") == 429
            results[url] = result
        return results

    with ThreadPoolExecutor(max_workers=6) as workers:
        findings = {url: row for group in workers.map(policy_checks, by_host.values()) for url, row in group.items()}
    required = {
        "REQUIRES_OFFICIAL_ALTERNATIVE":"OFFICIAL_ENDPOINT_AND_ITEM_EDITION_RIGHTS",
        "NO_POLICY_LINK_OBSERVED":"ITEM_EDITION_AND_ITEM_RIGHTS_NOTICE",
        "POLICY_PAGE_OBSERVED":"ITEM_EDITION_AND_ITEM_RIGHTS_NOTICE",
        "POLICY_PAGE_UNVERIFIED":"VERIFIED_POLICY_AND_ITEM_EDITION_RIGHTS",
    }
    rows = [{"id":key,"endpoint":routes[key], "result":findings[routes[key]]["state"],
             "item_reuse_verified":False, "item_coverage":"BLOCKED", "item_sample_evidence_ids":[],
             "required_evidence":required[findings[routes[key]]["state"]]} for key in sorted(open_ids)]
    return {"schema_version":1,"status_v14":"PARTIAL","plan_sha256":plan,
            "scope":"Missing appendix rows. Locate first-party policies; item reuse must still be checked separately.",
            "rows":rows,"distinct_endpoints":len(findings),
            "row_results":dict(Counter(row["result"] for row in rows)),"endpoint_evidence":findings}


def review_unresolved_items(inventory, previous):
    """Try official work records for the remaining rows, without authorizing ingestion."""
    plan = inventory["plan_sha256"]
    if previous["plan_sha256"] != plan:
        raise ValueError("Prior rights evidence must use the same P15 plan")
    by_id = {r.get("entry_id", r.get("candidate_id")):r
             for r in inventory["entries"] + inventory["academic_candidates"]}
    by_host = defaultdict(list)
    open_rows = [row for row in previous["rows"] if not row["item_sample_evidence_ids"]]
    by_url = defaultdict(list)
    for row in open_rows:
        by_url[row["endpoint"]].append(row["id"])
    for url in sorted(by_url):
        by_host[host_key(urlsplit(url).hostname)].append(url)

    def from_landing(url):
        original = previous["endpoint_evidence"][url]
        prior_status = original.get("landing", {}).get("http_status")
        if prior_status == 429 or original.get("policy", {}).get("http_status") == 429:
            return {"result":"RATE_LIMITED","required_evidence":"OFFICIAL_RATE_LIMITED_OR_ALTERNATE_RECORD"}
        routes = dict.fromkeys(inventory_url({"urls":[value]})
                               for key in by_url[url] for value in by_id[key]["urls"])
        checks = []
        for route in routes:
            landing = probe_endpoint(route, find_items=True)
            checks.append(landing)
            if landing.get("http_status") == 429:
                return {"landing_checks":checks,"result":"RATE_LIMITED",
                        "required_evidence":"OFFICIAL_RATE_LIMITED_OR_ALTERNATE_RECORD"}
            work = None
            candidates = landing.get("item_candidates", [])
            if ITEM_PATH.search(urlsplit(landing.get("resolved_url", route)).path):
                work = landing
            elif candidates:
                work = probe_endpoint(candidates[0], find_items=True)
            if work:
                metadata = work.get("work_metadata", {})
                licenses = work.get("work_license_fields", {})
                if (metadata.get("citation_title") and metadata.get("citation_doi") and
                        "citation_license" in licenses):
                    return {"landing_checks":checks,"work_record":work,"result":"ITEM_LICENSE_METADATA_OBSERVED",
                            "required_evidence":"REVIEW_PRIVATE_USE_AND_VERSION_RIGHTS"}
                return {"landing_checks":checks,"work_record":work,"result":"ITEM_REQUIRES_LICENSE_EVIDENCE",
                        "required_evidence":"OFFICIAL_WORK_AND_EDITION_RIGHTS"}
        outcome = ("NO_ITEM_LINK_DISCOVERED" if any(c["result"] == "PAGE_METADATA_OBSERVED" for c in checks)
                   else "OFFICIAL_ITEM_PATH_UNAVAILABLE")
        return {"landing_checks":checks,"result":outcome,"required_evidence":"OFFICIAL_WORK_AND_EDITION_RIGHTS"}

    def check_host(urls):
        return {url:from_landing(url) for url in urls}

    with ThreadPoolExecutor(max_workers=8) as pool:
        evidence = {url:row for group in pool.map(check_host, by_host.values()) for url, row in group.items()}
    rows = [{"id":row["id"],"endpoint":row["endpoint"],"result":evidence[row["endpoint"]]["result"],
             "required_evidence":evidence[row["endpoint"]]["required_evidence"],"item_reuse_verified":False}
            for row in open_rows]
    return {"schema_version":1,"status_v14":"PARTIAL","plan_sha256":plan,
            "scope":"Official record discovery for previously unresolved items. Releases and item reuse are not authorized by this report.",
            "rows":rows,"distinct_endpoints":len(evidence),"endpoint_evidence":evidence,
            "row_results":dict(Counter(row["result"] for row in rows))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--retry-transient", action="store_true", help="Retry temporary transport interruptions once")
    parser.add_argument("--open-review", type=Path, help="Read the remaining rows from this prior appendix review")
    parser.add_argument("--prior-endpoints", type=Path, help="Reuse recorded refusals and response states")
    parser.add_argument("--unresolved-items", type=Path, help="Find first-party work records for rows without item evidence")
    args = parser.parse_args()
    if bool(args.open_review) != bool(args.prior_endpoints):
        parser.error("The open-review and prior-endpoints files must be supplied together")
    inventory = json.loads(args.inventory.read_bytes())
    if args.unresolved_items:
        if args.open_review or args.retry_transient:
            parser.error("Select only one probe mode")
        report = review_unresolved_items(inventory, json.loads(args.unresolved_items.read_bytes()))
        summary = {"rows":len(report["rows"]), "results":report["row_results"]}
    elif args.open_review:
        report = review_open_rights(inventory, json.loads(args.open_review.read_bytes()),
                                    json.loads(args.prior_endpoints.read_bytes()))
        summary = {"rows":len(report["rows"]),"results":report["row_results"]}
    else:
        report = batch_probe(inventory, retry_transient=args.retry_transient)
        summary = {"endpoints":report["unique_requested_endpoints"],"results":report["effective_endpoint_results"]}
    with args.out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()

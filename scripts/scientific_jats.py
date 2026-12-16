"""Inspect one rights-cleared JATS article and recover a version-bound passage."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from lxml import etree

MAX_BYTES = 8 * 1024 * 1024
XLINK = "{http://www.w3.org/1999/xlink}href"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
CC_LICENSE = re.compile(r"https?://creativecommons\.org/(?:licenses/by(?:-sa)?/\d\.\d|publicdomain/zero/1\.0)/?$")
DOI = re.compile(r"10\.\d{4,9}/[^\s<>]{1,200}", re.I)
OAI_NAMESPACE = "{http://www.openarchives.org/OAI/2.0/}"
NLM_NAMESPACE = "http://dtd.nlm.nih.gov/2.0/xsd/archivearticle"
COPERNICUS_ID = re.compile(r"oai:publications\.copernicus\.org:[a-zA-Z0-9-]{1,80}")
PLOS_JOURNALS = {"pone":"plosone", "pclm":"climate", "pwat":"water"}


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class PlosArchiveRedirect(HTTPRedirectHandler):
    signature_keys = {"X-Amz-Algorithm", "X-Amz-Date", "X-Amz-SignedHeaders", "X-Amz-Credential",
                      "X-Amz-Expires", "X-Amz-Signature"}

    def __init__(self, doi):
        self.doi = doi

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        origin, target = urlsplit(req.full_url), urlsplit(newurl)
        name = self.doi.rsplit(".", 2)[-2:]
        article_file = ".".join(name) + ".xml"
        edition_path = rf"/{re.escape(self.doi)}/[1-9][0-9]*/{re.escape(article_file)}"
        keys = [key for key, _ in parse_qsl(target.query)] if len(target.query) <= 2048 else ["INVALID"]
        if (origin.netloc != "journals.plos.org" or target.scheme != "https" or
                target.netloc != "plos-corpus-prod.storage.googleapis.com" or
                (target.query and (set(keys) != self.signature_keys or len(keys) != len(self.signature_keys))) or
                not re.fullmatch(edition_path, unquote(target.path))):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _text(node):
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


def inspect_jats(raw, *, expected_pmcid=None, quote=None, local_rights_approved=False,
                 expected_oai_id=None, expected_doi=None):
    if len(raw) > MAX_BYTES:
        raise ValueError("JATS payload exceeds the article limit")
    if quote is not None and (not isinstance(quote, str) or not 3 <= len(quote.strip()) <= 250):
        raise ValueError("An exact quote query must contain 3–250 characters")
    parser = etree.XMLParser(resolve_entities=False, load_dtd=False, no_network=True, huge_tree=False)
    root = etree.fromstring(raw, parser)
    tree = root.getroottree()
    internal_dtd = tree.docinfo.internalDTD
    if internal_dtd is not None and any(internal_dtd.iterentities()):
        raise ValueError("JATS documents with entity declarations are outside this extraction scope")
    if expected_oai_id is not None:
        if root.tag != OAI_NAMESPACE + "OAI-PMH":
            return {"status": "FAIL", "reason": "NOT_AN_OAI_RESPONSE", "access_level": "UNAVAILABLE"}
        if root.find(f"{OAI_NAMESPACE}error") is not None:
            return {"status": "BLOCKED_EXTERNAL", "reason": "OAI_RECORD_UNAVAILABLE", "access_level": "UNAVAILABLE"}
        records = root.findall(f"{OAI_NAMESPACE}GetRecord/{OAI_NAMESPACE}record")
        if len(records) != 1:
            return {"status": "FAIL", "reason": "OAI_RECORD_NOT_UNIQUE", "access_level": "UNAVAILABLE"}
        header = records[0].find(f"{OAI_NAMESPACE}header")
        if header is None or header.findtext(f"{OAI_NAMESPACE}identifier") != expected_oai_id:
            return {"status": "FAIL", "reason": "OAI_IDENTIFIER_MISMATCH", "access_level": "UNAVAILABLE"}
        if header.get("status") == "deleted":
            return {"status": "BLOCKED_EXTERNAL", "reason": "OAI_RECORD_DELETED", "access_level": "UNAVAILABLE"}
        container = records[0].find(f"{OAI_NAMESPACE}metadata")
        articles = [] if container is None else [
            child for child in container if child.tag in {"article", f"{{{NLM_NAMESPACE}}}article"}
        ]
        if len(articles) != 1:
            return {"status": "FAIL", "reason": "OAI_JATS_ARTICLE_NOT_UNIQUE", "access_level": "UNAVAILABLE"}
        root = articles[0]
    article_ns = etree.QName(root).namespace
    if etree.QName(root).localname != "article" or article_ns not in (None, NLM_NAMESPACE):
        return {"status": "FAIL", "reason": "NOT_A_JATS_ARTICLE", "access_level": "UNAVAILABLE"}

    default_ns = {"": article_ns} if article_ns else {}
    namespaces = {"jats": article_ns} if article_ns else {}
    prefix = "jats:" if article_ns else ""
    metadata = root.find("front/article-meta", default_ns)
    body = root.find("body", default_ns)
    if metadata is None:
        return {"status": "FAIL", "reason": "JATS_ARTICLE_METADATA_MISSING", "access_level": "UNAVAILABLE"}
    identifiers = {node.get("pub-id-type"): _text(node)
                   for node in metadata.findall("article-id", default_ns) if node.get("pub-id-type")}
    pmcid = identifiers.get("pmcid", identifiers.get("pmc", ""))
    if pmcid.isdecimal():
        pmcid = "PMC" + pmcid
    if expected_pmcid is not None and pmcid != expected_pmcid:
        return {"status": "FAIL", "reason": "JATS_PMCID_MISMATCH", "access_level": "UNAVAILABLE"}
    if expected_doi is not None:
        dois = {_text(node).lower() for node in metadata.findall("article-id[@pub-id-type='doi']", default_ns)}
        if dois != {expected_doi.lower()}:
            return {"status": "FAIL", "reason": "JATS_DOI_MISMATCH", "access_level": "UNAVAILABLE"}
    license_links = []
    for license_node in metadata.findall("permissions/license", default_ns):
        for node in license_node.iter():
            if not isinstance(node.tag, str):
                continue
            if uri := node.get(XLINK):
                license_links.append(uri)
            if etree.QName(node).localname == "license_ref":
                license_links.append(_text(node))
    license_url = next((url for url in license_links if CC_LICENSE.fullmatch(url)), None)
    result = {"status": "PARTIAL", "source_sha256": hashlib.sha256(raw).hexdigest(),
              "source": {"pmcid": pmcid or None, "doi": identifiers.get("doi"),
                         "title": _text(metadata.find("title-group/article-title", default_ns)) or None,
                         "language": root.get(XML_LANG), "article_type": root.get("article-type"),
                         "license_url": license_url},
              "access_level": "ABSTRACT_AVAILABLE" if metadata.find("abstract", default_ns) is not None else "METADATA_ONLY",
              "claim_support": "NOT_CHECKED"}
    if expected_oai_id is not None:
        result["source"]["oai_identifier"] = expected_oai_id
        namespaces["oai"] = OAI_NAMESPACE[1:-1]
    if namespaces:
        result["source"]["locator_namespaces"] = namespaces
    if body is None or not body.xpath(f".//{prefix}p[normalize-space(.) != '']", namespaces=namespaces):
        return {**result, "reason": "NO_ARTICLE_BODY"}
    if not license_url and local_rights_approved is not True:
        return {**result, "reason": "ITEM_RIGHTS_UNVERIFIED"}

    paragraphs = body.xpath(
        f".//{prefix}p[not(ancestor::{prefix}table-wrap or ancestor::{prefix}fig or "
        f"ancestor::{prefix}supplementary-material) and normalize-space(.) != '']", namespaces=namespaces)
    if not paragraphs:
        return {**result, "reason": "NO_SUPPORTED_BODY_PARAGRAPHS"}
    passages = []
    needle = " ".join(quote.split()) if quote else None
    if needle:
        for paragraph in paragraphs:
            content = _text(paragraph)
            position = content.find(needle)
            if position < 0:
                continue
            section_tag = f"{{{article_ns}}}sec" if article_ns else "sec"
            section = next(paragraph.iterancestors(section_tag), None)
            section_title = _text(section.find("title", default_ns)) if section is not None else ""
            relative = tree.getelementpath(paragraph).replace(OAI_NAMESPACE, "oai:").replace(f"{{{NLM_NAMESPACE}}}", "jats:")
            root_prefix = "oai:" if expected_oai_id is not None else prefix
            locator = f"/{root_prefix}{etree.QName(tree.getroot()).localname}/{relative}"
            passages.append({"locator": locator, "section": section_title or None,
                             "text_sha256": hashlib.sha256(content.encode()).hexdigest(),
                             "offsets_in_normalized_paragraph": [position, position + len(needle)],
                             "exact_query_text": needle,
                             "occurrences_in_paragraph": content.count(needle)})
    return {**result, "status": "PASS", "access_level": "FULL_TEXT", "paragraph_count": len(paragraphs),
            "table_count": len(body.findall(".//table-wrap", default_ns)), "figure_count": len(body.findall(".//fig", default_ns)),
            "passages": passages[:25], "matching_paragraph_count": len(passages)}


def inspect_europe_pmc(pmcid, *, quote=None, approve_public_read=False):
    if approve_public_read is not True:
        return {"status": "BLOCKED_EXTERNAL", "reason": "PUBLIC_READ_NOT_APPROVED"}
    if not isinstance(pmcid, str) or not re.fullmatch(r"PMC[1-9][0-9]{0,10}", pmcid):
        raise ValueError("A valid PMCID is required")
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
    return _read_public_jats(url, expected_pmcid=pmcid, quote=quote)


def inspect_copernicus(identifier, doi, *, quote=None, approve_public_read=False):
    if approve_public_read is not True:
        return {"status": "BLOCKED_EXTERNAL", "reason": "PUBLIC_READ_NOT_APPROVED"}
    if not isinstance(identifier, str) or not COPERNICUS_ID.fullmatch(identifier):
        raise ValueError("A Copernicus OAI-PMH record identifier is required")
    if not isinstance(doi, str) or not DOI.fullmatch(doi):
        raise ValueError("An expected DOI is required")
    query = urlencode({"verb": "GetRecord", "metadataPrefix": "pmc", "identifier": identifier})
    return _read_public_jats(f"https://oai-pmh.copernicus.org/oai.php?{query}",
                            expected_oai_id=identifier, expected_doi=doi, quote=quote)


def inspect_plos(doi, *, quote=None, approve_public_read=False):
    if approve_public_read is not True:
        return {"status": "BLOCKED_EXTERNAL", "reason": "PUBLIC_READ_NOT_APPROVED"}
    match = re.fullmatch(r"10\.1371/journal\.(pone|pclm|pwat)\.[0-9]{7}", doi, re.I) if isinstance(doi, str) else None
    if match is None:
        raise ValueError("A supported PLOS ONE, PLOS Climate or PLOS Water DOI is required")
    journal = PLOS_JOURNALS[match[1].lower()]
    query = urlencode({"id":doi.lower(), "type":"manuscript"})
    return _read_public_jats(f"https://journals.plos.org/{journal}/article/file?{query}",
                             redirects=PlosArchiveRedirect(doi.lower()),
                             expected_doi=doi, quote=quote)


def _read_public_jats(url, *, redirects=None, **expected):
    request = Request(url, headers={"Accept": "application/xml", "User-Agent": "SIRAG-local-JATS/1"})
    try:
        with build_opener(redirects if redirects is not None else RejectRedirects()).open(request, timeout=15) as response:
            if response.headers.get_content_type() not in ("application/xml", "text/xml"):
                return {"status": "FAIL", "reason": "PROVIDER_RETURNED_NON_XML", "source_url": url}
            raw = response.read(MAX_BYTES + 1)
            target = urlsplit(response.geturl())
            resolved_url = urlunsplit(target._replace(query="", fragment=""))
    except HTTPError as exc:
        return {"status": "BLOCKED_EXTERNAL", "reason": "PROVIDER_HTTP_ERROR", "http_status": exc.code, "source_url": url}
    except (URLError, TimeoutError, OSError):
        return {"status": "BLOCKED_EXTERNAL", "reason": "PROVIDER_UNREACHABLE", "source_url": url}
    try:
        result = inspect_jats(raw, **expected)
    except (etree.XMLSyntaxError, ValueError):
        return {"status": "FAIL", "reason": "INVALID_PROVIDER_ARTICLE", "source_url": url}
    initial = urlsplit(url)
    redirected = target.netloc != initial.netloc or target.path != initial.path
    return {**result, "source_url": url, **({"resolved_url":resolved_url} if redirected else {})}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--europe-pmc-json", action="store_true", help="Read a public PMCID and explicit read approval on stdin")
    parser.add_argument("--copernicus-json", action="store_true", help="Read one Copernicus identifier, DOI and explicit read approval")
    parser.add_argument("--plos-json", action="store_true", help="Read a supported PLOS DOI and explicit read approval")
    parser.add_argument("--local", type=Path)
    parser.add_argument("--local-rights-approved", action="store_true")
    parser.add_argument("--quote")
    args = parser.parse_args()
    if args.europe_pmc_json:
        result = inspect_europe_pmc(**json.load(sys.stdin))
    elif args.copernicus_json:
        result = inspect_copernicus(**json.load(sys.stdin))
    elif args.plos_json:
        result = inspect_plos(**json.load(sys.stdin))
    elif args.local and args.local_rights_approved:
        with args.local.open("rb") as file:
            result = inspect_jats(file.read(MAX_BYTES + 1), quote=args.quote, local_rights_approved=True)
    else:
        parser.error("Provide a public provider request or a local source with explicit rights approval")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

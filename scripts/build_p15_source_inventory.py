"""Extract the owner-supplied P15 source inventory without fetching or importing content."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

SOURCE_A = re.compile(r"(?:AR|TX|AC|EN|GE)\d{2}$")
SOURCE_B = re.compile(r"(B\d{3})\s*/\s*((?:MOS\d{3}|(?:AR|TX|AC|EN|GE)\d{2}))$")
URL = re.compile(r"https?://[^\s\[\]()<>]+")
C_GROUPS = {"ج.1": "journal_or_platform", "ج.2": "etd_or_discovery", "ج.3": "standard_or_tool"}
MOS_SECTION_LANGUAGES = {3: ("en",), 4: ("en",), 5: ("fr",), 6: ("es", "pt"), 7: ("zh",),
                         8: ("ru",), 9: ("fa",), 10: ("de",)}
REFERENCE_ID = re.compile(r"\b(?:AR|TX|AC|EN|GE)\d{2}\b|\bMOS\d{3}\b")
ROUTES = {
    "shamela.ws": ("SHAMELA_AUTHORIZED_LOCAL_EXPORT", "LOCAL", "sirag_lookup_knowledge", "query.shamela"),
    "europepmc.org": ("EUROPE_PMC_JATS", "ITEM_RIGHTS_REQUIRED", "sirag_lookup_knowledge", "query.europe_pmc"),
    "pmc.ncbi.nlm.nih.gov": ("EUROPE_PMC_AND_PMC_METADATA", "ITEM_RIGHTS_REQUIRED", "sirag_discover_literature", "providers: europe_pmc"),
    "copernicus.org": ("COPERNICUS_OAI_JATS", "ITEM_RIGHTS_REQUIRED", "sirag_lookup_knowledge", "query.copernicus_oai"),
    "isprs-archives.copernicus.org": ("COPERNICUS_OAI_PMH", "ITEM_RIGHTS_REQUIRED", "foreign_libraries_mos", "copernicus_oai"),
    "isprs-annals.copernicus.org": ("COPERNICUS_OAI_PMH", "ITEM_RIGHTS_REQUIRED", "foreign_libraries_mos", "copernicus_oai"),
    "plos.org": ("PLOS_JATS", "ITEM_RIGHTS_REQUIRED", "sirag_lookup_knowledge", "query.plos_jats"),
    "openalex.org": ("OPENALEX_METADATA", "METADATA", "sirag_discover_literature", "providers: openalex"),
    "crossref.org": ("CROSSREF_METADATA", "METADATA", "sirag_discover_literature", "providers: crossref"),
    "doaj.org": ("DOAJ_METADATA", "METADATA", "sirag_discover_literature", "providers: doaj"),
    "arxiv.org": ("ARXIV_ATOM_API", "ITEM_RIGHTS_REQUIRED", "sirag_discover_literature", "providers: arxiv"),
    "hal.science": ("HAL_REST_AND_ETD_API", "ITEM_RIGHTS_REQUIRED", "sirag_discover_literature", "providers: hal"),
    "theses.fr": ("HAL_TEL_ETD_API", "ITEM_RIGHTS_REQUIRED", "sirag_discover_literature", "providers: hal"),
    "tel.archives-ouvertes.fr": ("HAL_TEL_ETD_API", "ITEM_RIGHTS_REQUIRED", "sirag_discover_literature", "providers: hal"),
    "zenodo.org": ("ZENODO_REST_API", "ITEM_RIGHTS_REQUIRED", "sirag_discover_literature", "providers: zenodo"),
    "support.datacite.org": ("DATACITE_REST_API", "METADATA", "sirag_discover_literature", "providers: datacite"),
    "openaire.eu": ("OPENAIRE_GRAPH_API", "ITEM_RIGHTS_REQUIRED", "sirag_discover_literature", "providers: openaire"),
    "eric.ed.gov": ("ERIC_REST_API", "ITEM_RIGHTS_REQUIRED", "sirag_discover_literature", "providers: eric"),
    "doabooks.org": ("DOAB_OAI_PMH", "ITEM_RIGHTS_REQUIRED", "foreign_libraries_mos", "doab_oai"),
    "oapen.org": ("OAPEN_OAI_PMH", "ITEM_RIGHTS_REQUIRED", "foreign_libraries_mos", "oapen_oai"),
    "library.oapen.org": ("OAPEN_OAI_PMH", "ITEM_RIGHTS_REQUIRED", "foreign_libraries_mos", "oapen_oai"),
    "openresearchlibrary.org": ("OAPEN_ORL_OAI_PMH", "ITEM_RIGHTS_REQUIRED", "foreign_libraries_mos", "oapen_oai"),
    "dergipark.org.tr": ("DERGIPARK_OAI_PMH", "ITEM_RIGHTS_REQUIRED", "foreign_libraries_mos", "dergipark_oai"),
    "ar.wikisource.org": ("MEDIAWIKI_API", "CC_BY_SA_AND_PUBLIC_DOMAIN", "foreign_libraries_mos", "wikisource_ar"),
    "ar.wikipedia.org": ("MEDIAWIKI_API", "CC_BY_SA_DISCOVERY_ONLY", "foreign_libraries_mos", "wikipedia_ar"),
    "fr.wikisource.org": ("MEDIAWIKI_API", "CC_BY_SA_AND_PUBLIC_DOMAIN", "foreign_libraries_mos", "wikisource_fr"),
    "es.wikisource.org": ("MEDIAWIKI_API", "CC_BY_SA_AND_PUBLIC_DOMAIN", "foreign_libraries_mos", "wikisource_es"),
    "de.wikisource.org": ("MEDIAWIKI_API", "CC_BY_SA_AND_PUBLIC_DOMAIN", "foreign_libraries_mos", "wikisource_de"),
    "ru.wikisource.org": ("MEDIAWIKI_API", "CC_BY_SA_AND_PUBLIC_DOMAIN", "foreign_libraries_mos", "wikisource_ru"),
    "it.wikisource.org": ("MEDIAWIKI_API", "CC_BY_SA_AND_PUBLIC_DOMAIN", "foreign_libraries_mos", "wikisource_it"),
    "hi.wikisource.org": ("MEDIAWIKI_API", "CC_BY_SA_AND_PUBLIC_DOMAIN", "foreign_libraries_mos", "wikisource_hi"),
    "wikidata.org": ("WIKIDATA_MEDIAWIKI_API", "CC0_CONCEPTS", "foreign_libraries_mos", "wikidata"),
    "openknowledge.worldbank.org": ("WORLDBANK_WDS_API", "ITEM_RIGHTS_REQUIRED", "foreign_libraries_mos", "worldbank"),
    "earthdata.nasa.gov": ("NASA_CMR_AND_NTRS_API", "ITEM_RIGHTS_REQUIRED", "foreign_libraries_mos", "nasa_ntrs"),
    "gutenberg.org": ("GUTENDEX_METADATA_API", "PUBLIC_DOMAIN_CHECK", "foreign_libraries_mos", "gutendex"),
    "openlibrary.org": ("OPENLIBRARY_SEARCH_API", "METADATA", "foreign_libraries_mos", "openlibrary"),
    "loc.gov": ("LOC_JSON_CATALOGUE", "ITEM_RIGHTS_REQUIRED", "foreign_libraries_mos", "loc"),
}
ARABIC_USE_CASES = {
    "arabic_language": ("AR01:AR09", "TX01:TX05", "EN06"),
    "academic_arabic": ("AR06", "AR07", "AR10", "TX05", "AC02", "AC05:AC08", "GE09:GE17"),
    "terminology_and_translation": ("EN01", "EN06:EN11", "AC02", "GE10:GE16"),
    "encyclopaedia_and_language_discovery": ("EN02:EN05",),
    "academic_discovery_and_citation": ("AC01:AC17", "AR01:AR10", "TX01:TX02"),
    "historical_geography_and_travel": ("AR01:AR10", "TX01:TX02", "GE01:GE08"),
    "modern_geography_and_geomatics": ("AC02", "AC05:AC09", "EN08:EN11", "GE05:GE18"),
    "climate_water_and_soil": ("AC02", "AC05:AC09", "EN08:EN09", "GE09:GE17"),
    "human_and_economic_geography": ("AC01:AC09", "AR06:AR07", "GE09:GE11", "GE16"),
}
REVIEW_REQUIREMENTS = {
    "arabic_library": "Title, author, editor or edition, work/source identifiers, printed volume/page or section, item rights.",
    "historic_map": "Holding institution, edition or archival shelf mark, date, image or folio locator, rights and any unknown CRS.",
    "terminology": "Concept or entry ID, language, edition or revision, definition locator and item rights.",
    "scholarly_source": "Original language, discipline, item type, work and edition identity, full-text locator, access and reuse rights.",
    "journal_or_platform": "Journal identity and ISSN, publisher, article DOI and version, item rights and text locator.",
    "etd_or_discovery": "Institutional item identifier, degree and awarding body, author, version, rights and page or section.",
    "standard_or_tool": "Official endpoint or executable version and license, relevant capability and an observed result.",
}


def url_key(url):
    value = urlsplit(url)
    return urlunsplit((value.scheme.lower(), value.netloc.lower(), value.path.rstrip("/"), value.query, value.fragment))


def catalog(plan_path):
    raw = plan_path.read_bytes()
    appendix, group, c_kind, section = None, None, None, None
    canonical, entries, candidates, shamela = {}, [], [], []
    for number, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        if hit := re.match(r"^## الملحق \(([أبج])\)", line):
            appendix, group, section = hit[1], None, None
        if heading := re.match(r"^#{3,4} (.+)", line):
            heading_text = heading[1]
            if appendix == "ج":
                c_kind = C_GROUPS.get(heading_text.split(maxsplit=1)[0])
            elif section_heading := re.match(r"^(\d+)\. (.+)", heading_text):
                section = int(section_heading[1])
                group = section_heading[2]
        if not line.startswith("|"):
            continue
        columns = [part.strip() for part in re.split(r"(?<!\\)\|", line.strip("|"))]
        first = columns[0]
        if appendix is None and len(columns) == 4 and columns[1].isdigit() and columns[3].isdigit():
            shamela.extend({"label": columns[i], "count_in_plan": int(columns[i + 1]), "plan_line": number} for i in (0, 2))
        links = list(dict.fromkeys(URL.findall(line)))
        if appendix == "ج" and c_kind and len(columns) == 3 and links:
            key = hashlib.sha256(f"{c_kind}\n{url_key(links[0])}".encode()).hexdigest()[:16]
            candidates.append({"candidate_id":f"P15C-{key}", "appendix":"ج", "kind": c_kind, "label": first,
                               "url": links[0], "urls": links, "plan_line": number,
                               "plan_notes": columns[2], "validation_status": "NOT_RUN"})
            continue
        if appendix == "أ" and SOURCE_A.fullmatch(first):
            entry_id = source_id = first
            label = re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", columns[1]).split(" — ", 1)[0]
        elif appendix == "ب" and (mapping := SOURCE_B.fullmatch(first)):
            entry_id, source_id = mapping.groups()
            label = columns[1]
        else:
            continue
        if not links:
            raise ValueError(f"Missing source URL at plan line {number}")
        row = {"entry_id": entry_id, "source_id": source_id, "appendix": appendix, "group": group, "section_number":section,
               "label": label, "plan_line": number, "urls": links, "plan_fields": columns[2:],
               "plan_language_hints":list(MOS_SECTION_LANGUAGES.get(section, ())) if appendix == "ب" else [],
               "plan_priority":columns[-1] if appendix == "أ" and columns[-1] in {"A","B","C","D"} else None,
               "plan_mos_class":columns[-1] if appendix == "ب" and columns[-1] in {"A","B","C","D"} else None}
        entries.append(row)
        source = canonical.setdefault(source_id, {"source_id": source_id, "name": label, "entry_ids": [],
                                                "names": [], "urls": [], "access_status": "NOT_RUN",
                                                "rights_status": "UNVERIFIED_PER_ITEM",
                                                "allowed_storage": "METADATA_ONLY"})
        source["entry_ids"].append(entry_id)
        if label not in source["names"]:
            source["names"].append(label)
        for link in links:
            if url_key(link) not in {url_key(url) for url in source["urls"]}:
                source["urls"].append(link)

    by_url = {}
    for key, source in canonical.items():
        for link in source["urls"]:
            by_url.setdefault(url_key(link), []).append(key)
        route_specs = dict.fromkeys(ROUTES[host] for link in source["urls"]
                                   if (host := (urlsplit(link).hostname or "").removeprefix("www.")) in ROUTES)
        source["configured_routes"] = [{"id":route,"scope":scope,"entry_point":entry_point,"input":parameter,
                                         "current_round_validation":"NOT_RUN"}
                                        for route, scope, entry_point, parameter in route_specs]
    for row in candidates:
        row["matched_source_ids"] = sorted({source_id for link in row["urls"] for source_id in by_url.get(url_key(link), ())})
        row["mentioned_source_ids"] = sorted(set(REFERENCE_ID.findall(row["plan_notes"])) & canonical.keys())
    ids_a = [entry["entry_id"] for entry in entries if entry["appendix"] == "أ"]
    ids_b = [entry["entry_id"] for entry in entries if entry["appendix"] == "ب"]
    if (len(ids_a) != 61 or len(set(ids_a)) != 61 or ids_b != [f"B{i:03d}" for i in range(1, 139)]
            or len(canonical) != 181 or len(shamela) != 40):
        raise ValueError("Inventory does not match the P15 v4 plan identifiers and section counts")
    return {"schema_version": 2, "plan_sha256": hashlib.sha256(raw).hexdigest(),
            "counts": {"appendix_a": len(ids_a), "appendix_b": len(ids_b), "candidate_sources": len(canonical),
                       "appendix_c_additional_rows": len(candidates), "shamela_plan_sections": len(shamela),
                       "shamela_plan_total": sum(row["count_in_plan"] for row in shamela)},
            "entries": entries, "sources": list(canonical.values()), "academic_candidates": candidates,
            "shamela_plan_sections": shamela}


def _in_range(source, spec):
    first, sep, last = spec.partition(":")
    return source == first if not sep else source[:2] == first[:2] and first <= source <= last


def review_appendices(inventory, observations):
    """Attach scoped observations to each plan row without treating aliases as more works."""
    records = inventory["entries"] + inventory["academic_candidates"]
    ids = {row.get("entry_id", row.get("candidate_id")) for row in records}
    evidence = {}
    seen = set()
    for note in observations:
        key = note["id"]
        locator = note["locator"]
        source = urlsplit(note["source_url"])
        linked = note["plan_rows"]
        if (key in seen or not isinstance(linked, list) or not linked or set(linked) - ids or
                source.scheme != "https" or not source.hostname or not locator or
                note["access_level"] not in {"CATALOGUE", "METADATA", "ABSTRACT", "FULL_TEXT", "TOOL_RUNTIME"}):
            raise ValueError(f"Invalid or unlinked appendix observation: {key}")
        seen.add(key)
        for row_id in set(linked):
            evidence.setdefault(row_id, []).append(key)

    source_routes = {row["source_id"]: [route["id"] for route in row["configured_routes"]]
                     for row in inventory["sources"]}
    rows = []
    for row in records:
        row_id = row.get("entry_id", row.get("candidate_id"))
        appendix = row["appendix"]
        item = {"id":row_id, "appendix":appendix, "plan_line":row["plan_line"],
                "status_v14":"PARTIAL" if row_id in evidence else "NOT_RUN",
                "evidence_ids":evidence.get(row_id, [])}
        if appendix == "أ":
            item["planned_use_cases"] = [
                key for key, patterns in ARABIC_USE_CASES.items() if any(_in_range(row_id, spec) for spec in patterns)
            ]
            if not item["planned_use_cases"]:
                raise ValueError(f"No intended SIRAG use for {row_id}")
            group = ("historic_map" if row_id.startswith("GE") and int(row_id[2:]) <= 8 else
                     "terminology" if row_id.startswith("EN") else
                     "arabic_library" if row_id.startswith(("AR","TX")) else "scholarly_source")
        elif appendix == "ب":
            group = "scholarly_source"
            item.update(plan_language_hints=row["plan_language_hints"], plan_discipline=row["plan_fields"][0],
                        plan_access_hint=row["plan_fields"][1])
        else:
            group = row["kind"]
            item["related_source_ids"] = sorted(set(row["matched_source_ids"]) | set(row["mentioned_source_ids"]))
        item["required_for_acceptance"] = REVIEW_REQUIREMENTS[group]
        if "source_id" in row:
            item["source_id"] = row["source_id"]
            item["configured_routes"] = source_routes[row["source_id"]]
        if row_id == "AR01":
            item.update(status_v14="BLOCKED_EXTERNAL",
                        blocker="Public index sampled. Requires authorized edition-level export or official service plus item rights.")
        rows.append(item)
    return {"schema_version":1, "status_v14":"PARTIAL", "plan_sha256":inventory["plan_sha256"],
            "policy":"Scope is per evidence sample. A planned route or catalogue access does not verify content, rights or claim support.",
            "shamela_sections": [
                {"plan_line":section["plan_line"], "label":section["label"],
                 "catalogue_count_in_plan":section["count_in_plan"], "edition_validation":"BLOCKED_EXTERNAL"}
                for section in inventory["shamela_plan_sections"]
            ], "rows":rows, "observations":observations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--review-out", type=Path, help="Optional per-entry review of all three appendices")
    parser.add_argument("--observations", type=Path, help="JSON list of observed source samples for the appendix review")
    args = parser.parse_args()
    result = catalog(args.plan)
    if args.observations and not args.review_out:
        parser.error("Observations require a review output")
    if args.review_out:
        notes = json.loads(args.observations.read_text(encoding="utf-8-sig")) if args.observations else []
        review = review_appendices(result, notes)
        with args.review_out.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(review, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result["counts"]))


if __name__ == "__main__":
    main()

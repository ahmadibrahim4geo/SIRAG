# -*- coding: utf-8 -*-
"""SIRAG Research Knowledge Graph Builder & Analyzer (S3).

Turns a bibliography (BibTeX, CSL-JSON, or citation_expansion output) into a
heterogeneous research knowledge graph:
  Node types: paper, author, venue, topic
  Edge types: authored_by, published_in, about, cites

Exports NetworkX-compatible node-link JSON (`graph.json`), GraphML, Neo4j
`nodes.csv`/`edges.csv`, Obsidian Markdown vault wikilinks, and Mermaid
citation subgraphs. Computes pure-Python in-degree, Brandes betweenness
centrality, and connected-component communities without requiring networkx.

Never silently merges authors by bare name unless an explicit verified ORCID
or OpenAlex author ID is present. Pure Python 3.9+ standard library.
"""
from __future__ import annotations

import argparse
import collections
import csv
import io
import json
import re
import sys
import xml.sax.saxutils as saxutils
from pathlib import Path
from typing import Any

try:
    from scripts.citation_verifier_batch import norm_doi, parse_bib
except ImportError:
    from citation_verifier_batch import norm_doi, parse_bib


def _slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9\u0600-\u06FF_-]+", "_", str(text or "").strip()).strip("_")
    return s[:80] or "node"


def build_knowledge_graph(records: list[dict[str, Any]], *, edges_override: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []
    edge_keys: set[tuple[str, str, str]] = set()
    paper_by_doi: dict[str, str] = {}

    def add_node(nid: str, ntype: str, label: str, **attrs: Any) -> None:
        if nid not in nodes:
            nodes[nid] = {"id": nid, "type": ntype, "label": label, **{k: v for k, v in attrs.items() if v is not None}}

    def add_edge(src: str, dst: str, etype: str) -> None:
        ek = (src, dst, etype)
        if src != dst and ek not in edge_keys:
            edge_keys.add(ek)
            edges.append({"source": src, "target": dst, "type": etype})

    for idx, rec in enumerate(records, start=1):
        pid = str(rec.get("id") or rec.get("key") or f"paper_{idx}")
        pnode = f"paper:{pid}"
        doi = norm_doi(rec.get("doi") or rec.get("DOI"))
        title = str(rec.get("title") or pid)
        year = rec.get("year")
        if year is None and isinstance(rec.get("issued"), dict):
            dp = rec["issued"].get("date-parts") or [[None]]
            year = dp[0][0]
        add_node(
            pnode,
            "paper",
            title,
            doi=doi,
            year=year,
            openalex_id=rec.get("openalex_id"),
            cited_by_count=rec.get("cited_by_count"),
            university_repo=rec.get("university_repo"),
        )
        if doi:
            paper_by_doi[doi] = pnode

        # Authors: only share author node across papers if ORCID or verified OpenAlex author ID is present
        raw_authors = rec.get("authors") or rec.get("author") or []
        if isinstance(raw_authors, str):
            raw_authors = [a.strip() for a in re.split(r"\s+and\s+", raw_authors, flags=re.IGNORECASE) if a.strip()]
        for a_idx, a in enumerate(raw_authors):
            if isinstance(a, dict):
                aname = a.get("name") or a.get("display_name") or f"{a.get('given', '')} {a.get('family', '')}".strip() or a.get("literal", "")
                orcid = a.get("orcid")
                oa_aid = a.get("openalex_id")
            else:
                aname = str(a).strip()
                orcid = None
                oa_aid = None
            if not aname:
                continue
            if orcid:
                aid = f"author:orcid:{orcid}"
                disamb = "VERIFIED_ORCID"
            elif oa_aid:
                aid = f"author:oa:{oa_aid}"
                disamb = "VERIFIED_OPENALEX"
            else:
                # Scoped per paper to prevent silent name-only author merging
                aid = f"author:unverified:{pid}:{a_idx}_{_slug(aname)}"
                disamb = "UNVERIFIED_NAME_SCOPED_TO_PAPER"
            add_node(aid, "author", aname, orcid=orcid, openalex_id=oa_aid, disambiguation=disamb)
            add_edge(pnode, aid, "authored_by")

        venue = rec.get("journal") or rec.get("venue") or rec.get("container-title") or (rec.get("fields") or {}).get("journal")
        if venue:
            vid = f"venue:{_slug(venue)}"
            add_node(vid, "venue", str(venue))
            add_edge(pnode, vid, "published_in")

        topics = rec.get("topics") or rec.get("keywords") or []
        if isinstance(topics, str):
            topics = [t.strip() for t in re.split(r"[,;]", topics) if t.strip()]
        for t in topics[:10]:
            tid = f"topic:{_slug(t)}"
            add_node(tid, "topic", str(t))
            add_edge(pnode, tid, "about")

    # Citation edges from record `cites` / `references` or explicit edges_override
    for idx, rec in enumerate(records, start=1):
        pid = str(rec.get("id") or rec.get("key") or f"paper_{idx}")
        src = f"paper:{pid}"
        for target in (rec.get("cites") or rec.get("references") or []):
            tstr = str(target).strip()
            tdoi = norm_doi(tstr)
            dst = paper_by_doi.get(tdoi) if tdoi else (f"paper:{tstr}" if f"paper:{tstr}" in nodes else None)
            if dst:
                add_edge(src, dst, "cites")

    for e in (edges_override or []):
        s = e.get("citing_id") or e.get("source")
        t = e.get("cited_id") or e.get("target")
        if s and t:
            sn = s if s in nodes else f"paper:{s}"
            tn = t if t in nodes else f"paper:{t}"
            if sn in nodes and tn in nodes:
                add_edge(sn, tn, "cites")

    metrics = analyze_citation_subgraph(nodes, edges)
    return {
        "schema_version": "1.0",
        "directed": True,
        "multigraph": False,
        "nodes": list(nodes.values()),
        "links": edges,
        "summary": {
            "node_counts_by_type": dict(collections.Counter(n["type"] for n in nodes.values())),
            "edge_counts_by_type": dict(collections.Counter(e["type"] for e in edges)),
            "author_merge_policy": "STRICT_VERIFIED_ID_ONLY",
        },
        "analysis": metrics,
        "limitations": "Edges reflect supplied records only; author disambiguation requires explicit ORCID or OpenAlex ID.",
    }


def analyze_citation_subgraph(nodes: dict[str, dict[str, Any]], edges: list[dict[str, Any]]) -> dict[str, Any]:
    paper_ids = [nid for nid, d in nodes.items() if d["type"] == "paper"]
    adj: dict[str, list[str]] = {p: [] for p in paper_ids}
    undir: dict[str, set[str]] = {p: set() for p in paper_ids}
    in_deg: dict[str, int] = {p: 0 for p in paper_ids}

    for e in edges:
        if e["type"] == "cites" and e["source"] in adj and e["target"] in adj:
            adj[e["source"]].append(e["target"])
            in_deg[e["target"]] += 1
            undir[e["source"]].add(e["target"])
            undir[e["target"]].add(e["source"])

    # Brandes algorithm for unweighted directed betweenness centrality
    betweenness: dict[str, float] = {p: 0.0 for p in paper_ids}
    for s in paper_ids:
        stack: list[str] = []
        pred: dict[str, list[str]] = {w: [] for w in paper_ids}
        sigma: dict[str, int] = {w: 0 for w in paper_ids}
        sigma[s] = 1
        dist: dict[str, int] = {w: -1 for w in paper_ids}
        dist[s] = 0
        q: collections.deque[str] = collections.deque([s])
        while q:
            v = q.popleft()
            stack.append(v)
            for w in adj[v]:
                if dist[w] < 0:
                    q.append(w)
                    dist[w] = dist[v] + 1
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        delta: dict[str, float] = {w: 0.0 for w in paper_ids}
        while stack:
            w = stack.pop()
            for v in pred[w]:
                if sigma[w]:
                    delta[v] += (sigma[v] / sigma[w]) * (1.0 + delta[w])
            if w != s:
                betweenness[w] += delta[w]

    # Connected components as baseline communities
    visited: set[str] = set()
    communities: list[list[str]] = []
    for p in paper_ids:
        if p in visited:
            continue
        comp: list[str] = []
        dq = collections.deque([p])
        visited.add(p)
        while dq:
            u = dq.popleft()
            comp.append(u)
            for nxt in undir[u]:
                if nxt not in visited:
                    visited.add(nxt)
                    dq.append(nxt)
        communities.append(sorted(comp))

    top_foundations = sorted(paper_ids, key=lambda p: (-in_deg[p], p))[:10]
    top_bridges = sorted(paper_ids, key=lambda p: (-betweenness[p], p))[:10]
    return {
        "in_degree": in_deg,
        "betweenness": {k: round(v, 4) for k, v in betweenness.items()},
        "top_foundational_papers": [{"id": p, "in_degree": in_deg[p]} for p in top_foundations if in_deg[p] > 0],
        "top_bridging_papers": [{"id": p, "betweenness": round(betweenness[p], 4)} for p in top_bridges if betweenness[p] > 0],
        "communities_count": len(communities),
        "communities": communities,
    }


def export_graphml(graph: dict[str, Any]) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">',
        '  <key id="type" for="all" attr.name="type" attr.type="string"/>',
        '  <key id="label" for="node" attr.name="label" attr.type="string"/>',
        '  <graph id="SIRAG_KG" edgedefault="directed">',
    ]
    for n in graph["nodes"]:
        nid = saxutils.escape(str(n["id"]), {'"': "&quot;"})
        lbl = saxutils.escape(str(n.get("label", "")))
        ntype = saxutils.escape(str(n.get("type", "")))
        lines.append(f'    <node id="{nid}"><data key="type">{ntype}</data><data key="label">{lbl}</data></node>')
    for idx, e in enumerate(graph["links"], start=1):
        s = saxutils.escape(str(e["source"]), {'"': "&quot;"})
        t = saxutils.escape(str(e["target"]), {'"': "&quot;"})
        et = saxutils.escape(str(e["type"]))
        lines.append(f'    <edge id="e{idx}" source="{s}" target="{t}"><data key="type">{et}</data></edge>')
    lines.extend(["  </graph>", "</graphml>"])
    return "\n".join(lines) + "\n"


def export_csv_tables(graph: dict[str, Any]) -> tuple[str, str]:
    nbuf, ebuf = io.StringIO(), io.StringIO()
    nw = csv.writer(nbuf)
    nw.writerow(["id:ID", ":LABEL", "label", "doi", "year"])
    for n in graph["nodes"]:
        nw.writerow([n["id"], n["type"], n.get("label", ""), n.get("doi", ""), n.get("year", "")])
    ew = csv.writer(ebuf)
    ew.writerow([":START_ID", ":END_ID", ":TYPE"])
    for e in graph["links"]:
        ew.writerow([e["source"], e["target"], e["type"]])
    return nbuf.getvalue(), ebuf.getvalue()


def export_mermaid_citations(graph: dict[str, Any]) -> str:
    lines = ["flowchart LR"]
    node_map = {n["id"]: n for n in graph["nodes"]}
    for idx, e in enumerate(graph["links"]):
        if e["type"] != "cites":
            continue
        sid = f"N_{_slug(e['source'])}"
        tid = f"N_{_slug(e['target'])}"
        slbl = str(node_map.get(e["source"], {}).get("label", e["source"]))[:40].replace('"', "'")
        tlbl = str(node_map.get(e["target"], {}).get("label", e["target"]))[:40].replace('"', "'")
        lines.append(f'  {sid}["{slbl}"] --> {tid}["{tlbl}"]')
    return "\n".join(lines) + "\n"


def write_outputs(graph: dict[str, Any], out_dir: Path, *, write_vault: bool = True) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    gj = out_dir / "graph.json"
    gml = out_dir / "graph.graphml"
    ncsv = out_dir / "nodes.csv"
    ecsv = out_dir / "edges.csv"
    mmd = out_dir / "citations.mmd"
    gj.write_text(json.dumps(graph, ensure_ascii=False, indent=2), encoding="utf-8")
    gml.write_text(export_graphml(graph), encoding="utf-8")
    ntxt, etxt = export_csv_tables(graph)
    ncsv.write_text(ntxt, encoding="utf-8")
    ecsv.write_text(etxt, encoding="utf-8")
    mmd.write_text(export_mermaid_citations(graph), encoding="utf-8")
    out = {"graph_json": str(gj), "graphml": str(gml), "nodes_csv": str(ncsv), "edges_csv": str(ecsv), "mermaid": str(mmd)}
    if write_vault:
        vdir = out_dir / "vault"
        vdir.mkdir(parents=True, exist_ok=True)
        for n in graph["nodes"]:
            if n["type"] == "paper":
                linked = [f"- [[{_slug(e['target'])}]] ({e['type']})" for e in graph["links"] if e["source"] == n["id"]]
                body = f"# {n['label']}\n\n- ID: `{n['id']}`\n- DOI: `{n.get('doi') or 'N/A'}`\n\n## Links\n" + ("\n".join(linked) or "- None") + "\n"
                (vdir / f"{_slug(n['id'])}.md").write_text(body, encoding="utf-8")
        out["vault_dir"] = str(vdir)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG Research Knowledge Graph Builder")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        payload = json.loads(sys.stdin.read() or "{}")
        records = parse_bib(payload["bib_text"]) if payload.get("bib_text") else (payload.get("records") or [])
        g = build_knowledge_graph(records, edges_override=payload.get("edges"))
        if payload.get("include_exports"):
            g["graphml"] = export_graphml(g)
            g["mermaid"] = export_mermaid_citations(g)
        if payload.get("out_dir"):
            g["written_files"] = write_outputs(g, Path(payload["out_dir"]), write_vault=bool(payload.get("write_vault", True)))
        print(json.dumps(g, ensure_ascii=False))
        return 0
    ap.error("Use --stdin-json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

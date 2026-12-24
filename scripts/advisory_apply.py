"""Apply reviewed advisory edit export to an exact DOCX version, never original.

Run only after advisory_session approved selection. The export is trusted local
researcher-reviewed data, not authorization by itself. The agent must verify
TaskContract at execution. Only exact eligible run locators 'run:N' and one
language category per invocation; use existing repair adapter for numbering.
"""
import argparse
import json
import re
from pathlib import Path
from review_modes import review,sha
from word_revisions import track

def apply(source,target,records,mode,approved=False):
    if approved is not True or not isinstance(records,list) or not records:
        raise ValueError("Explicit reviewed selection approval required")
    if mode not in ("clean","red","red-underline","highlight","comments","track"):
        raise ValueError("Explicit supported review mode required")
    before=sha(source)
    categories={r.get("category") for r in records}
    if len(categories)!=1 or not categories<={"spelling","grammar","punctuation","style","methodology","science"}:
        raise ValueError("One supported category per execution; re-review other edits against new version")
    category=next(iter(categories));ids=set();indices=set();edits=[]
    if any(str(r.get("locator","")).startswith("paragraph:") for r in records):
        if mode not in ("clean","red","red-underline","highlight"):raise ValueError("Paragraph span mode requires supported copy editor")
        from cross_run_review import apply_spans
        for r in records:
            m=re.fullmatch(r"paragraph:(0|[1-9][0-9]*):(0|[1-9][0-9]*):(0|[1-9][0-9]*)",r.get("locator",""))
            if not m or not isinstance(r.get("id"),str) or not r["id"] or r["id"] in ids or r.get("source_sha256")!=before or type(r.get("proposal_revision")) is not int or r["proposal_revision"]<1:raise ValueError("Mixed, stale or invalid reviewed paragraph locator")
            ids.add(r["id"]);i,a,b=map(int,m.groups())
            edits.append({"id":r["id"],"paragraph_index":i,"start":a,"end":b,"original":r["original"],"replacement":r["replacement"],"rationale":"Researcher-reviewed advisory selection revision "+str(r["proposal_revision"]),"meaning_reviewed":True})
        result=apply_spans(source,target,{"approved":True,"source_sha256":before,"category":category,"mode":mode,"edits":edits})
        return {**result,"selected_issue_ids":[r["id"] for r in records],"applied_ids":[r["id"] for r in records] if mode!="highlight" else [],"proposed_or_marked_ids":[r["id"] for r in records] if mode=="highlight" else [],"verification":"STRUCTURAL_ONLY","pagination":"RECHECK_REQUIRED"}
    for r in records:
        ident=r.get("id");loc=r.get("locator")
        m=re.fullmatch(r"run:(0|[1-9][0-9]*)",loc or "")
        if not isinstance(ident,str) or not ident or ident in ids or not m or r.get("source_sha256")!=before or type(r.get("proposal_revision")) is not int or r["proposal_revision"]<1:
            raise ValueError("Stale or invalid selected advisory edit")
        index=int(m.group(1))
        if index in indices:raise ValueError("Overlapping edits; consolidate and re-review")
        ids.add(ident);indices.add(index)
        edits.append({"index":index,"category":category,"original":r["original"],"replacement":r["replacement"],"explanation":r.get("explanation","")})
    result=track(source,target,edits,category) if mode=="track" else review(source,target,edits,category,mode)
    return {**result,"selected_issue_ids":[r["id"] for r in records],
            "applied_ids":[r["id"] for r in records] if mode in ("clean","red","red-underline") else [],
            "proposed_or_marked_ids":[r["id"] for r in records] if mode in ("track","highlight","comments") else [],
            "verification":"STRUCTURAL_ONLY","pagination":"RECHECK_REQUIRED"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source");p.add_argument("target");p.add_argument("selection");p.add_argument("--mode",required=True);p.add_argument("--approved",action="store_true");p.add_argument("--v10-contract");a=p.parse_args()
    if a.v10_contract:
        from v10_local_policy import require_v10_cli_contract
        require_v10_cli_contract(a.v10_contract,actions=("read","run","write"),read_paths=(a.source,a.selection),write_paths=(a.target,))
    print(json.dumps(apply(a.source,a.target,json.loads(Path(a.selection).read_text(encoding="utf-8")),a.mode,a.approved),ensure_ascii=False,indent=2))

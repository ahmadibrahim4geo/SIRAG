"""Read-only PDF evidence extractor for linked TOC/list rows with reviewed locators.

Locator JSON:
  targets: [{id,physical_page,anchor_text,anchor_rect,printed_page_rect,number_rect?}]
  expected: [{index,id}]
  rows: [{index,id,index_page,row_rect,printed_page_rect,number_rect?}]
Rectangles are PDF points [x0,y0,x1,y1], 1-based pages. Rectangles are reviewed
locations, not manually entered numbers. A target anchor must match actual PDF
text; each index row must have a unique internal link destination. Numbers and
page labels are extracted from PDF regions, never inferred from page offsets.
Ambiguous RTL text, scanned pages or unsupported links require manual review.
This is deliberately not automatic discovery of all rows or reference types.
"""
import argparse
import json
import math
from pathlib import Path

from academic_index_validator import audit, digest, normalize


def extract(pdf_path, docx_path, locators):
    import pymupdf
    def clean(text):
        return " ".join(normalize(text).split())
    with pymupdf.open(pdf_path) as pdf:
        if not pdf.is_pdf or len(pdf) < 1:
            raise ValueError("Actual rendered PDF required")
        def page_at(i):
            if type(i) is not int or not 1 <= i <= len(pdf):
                raise ValueError("Invalid physical page")
            return pdf[i-1]
        def rect_at(page, coords):
            if not isinstance(coords,list) or len(coords)!=4 or any(type(x) not in (int,float) or not math.isfinite(x) for x in coords):
                raise ValueError("Explicit rectangle required")
            r = pymupdf.Rect(coords)
            if r.is_empty or not page.rect.contains(r):
                raise ValueError("Rectangle outside PDF page")
            return r
        def region(page, coords, optional=False):
            if coords is None and optional:
                return ""
            value = clean(page.get_textbox(rect_at(page,coords)))
            if not value:
                raise ValueError("Empty PDF observation; visual review required")
            return value
        targets, observed = [], []
        target_anchors={};link_diagnostics=[]
        for item in locators["targets"]:
            page = page_at(item["physical_page"])
            if region(page,item["anchor_rect"]) != clean(item["anchor_text"]):
                raise ValueError("Target text mismatch; review locator: "+item["id"])
            if item["id"] in target_anchors:raise ValueError("Duplicate target ID")
            target_anchors[item["id"]]=(item["physical_page"],rect_at(page,item["anchor_rect"]))
            targets.append({"id":item["id"],"physical_page":item["physical_page"],
                            "printed_page":region(page,item["printed_page_rect"]),
                            "number":region(page,item.get("number_rect"),True)})
        for row in locators["rows"]:
            page=page_at(row["index_page"])
            bounds=rect_at(page,row["row_rect"])
            for field in ("printed_page_rect","number_rect"):
                if row.get(field) is not None and not bounds.contains(rect_at(page,row[field])):
                    raise ValueError("Index label outside reviewed row")
            destinations=set();points=[]
            if row.get("title_rect") is not None:
                title_box=rect_at(page,row["title_rect"])
                if not bounds.contains(title_box):raise ValueError("Index title outside row")
                if region(page,row["title_rect"])!=clean(row["expected_title"]):link_diagnostics.append({"code":"INDEX_TITLE_MISMATCH","index":row["index"],"id":row["id"]})
            for link in page.get_links():
                if not bounds.intersects(link["from"]):
                    continue
                if link.get("kind") != pymupdf.LINK_GOTO or type(link.get("page")) is not int or link["page"] < 0:
                    raise ValueError("Unsupported index link; visual review required")
                destinations.add(link["page"]+1)
                point=link.get("to")
                if isinstance(point,pymupdf.Point):points.append((link["page"]+1,point))
            if len(destinations)!=1:
                raise ValueError("Missing or ambiguous linked row: "+row["id"])
            if row.get("verify_anchor_destination") is True:
                target=target_anchors.get(row["id"])
                if not target:raise ValueError("Unknown anchor target")
                pg,box=target
                # A renderer may position the viewport immediately above the heading.
                # Require explicitly reviewed tolerance, not merely the same page.
                tolerance=row.get("destination_tolerance_pt",12)
                if type(tolerance) not in (int,float) or not math.isfinite(tolerance) or not 0<=tolerance<=36:raise ValueError("Invalid anchor tolerance")
                expanded=pymupdf.Rect(box.x0-tolerance,box.y0-tolerance,box.x1+tolerance,box.y1+tolerance)
                if not points or any(pp!=pg or not expanded.contains(point) for pp,point in points):link_diagnostics.append({"code":"ANCHOR_DESTINATION_MISMATCH","index":row["index"],"id":row["id"]})
            observed.append({"index":row["index"],"id":row["id"],
                             "physical_page":destinations.pop(),
                             "printed_page":region(page,row["printed_page_rect"]),
                             "number":region(page,row.get("number_rect"),True)})
        ledger={"docx_sha256":digest(docx_path),"pdf_sha256":digest(pdf_path),
                "page_count":len(pdf),"independent_observation":True,
                "observation_method":"actual PDF text and internal link destinations; reviewed locators",
                "targets":targets,"expected":locators["expected"],"observed":observed}
    result=audit(ledger,digest(docx_path),digest(pdf_path),ledger["page_count"])
    result["issues"].extend(link_diagnostics)
    if link_diagnostics:result["status"]="FAIL"
    result["anchor_destination_coverage"]=sum(row.get("verify_anchor_destination") is True for row in locators["rows"])
    result["title_observation_coverage"]=sum(row.get("title_rect") is not None for row in locators["rows"])
    return ledger,result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("locators");p.add_argument("docx");p.add_argument("pdf")
    p.add_argument("--ledger-out",required=True)
    args=p.parse_args()
    ledger,result=extract(args.pdf,args.docx, json.loads(Path(args.locators).read_text(encoding="utf-8")))
    with Path(args.ledger_out).open("x",encoding="utf-8") as f:
        json.dump(ledger,f,ensure_ascii=False,indent=2)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 1 if result["issues"] else 0


if __name__=="__main__":
    raise SystemExit(main())

"""Inventory an explicitly supplied local reference folder without modifying it."""
import argparse
import json
import os
import stat
from pathlib import Path

from research_io import digest, extract


FORMATS = {".pdf", ".docx", ".txt", ".md", ".xlsx", ".csv", ".tsv", ".bib", ".ris"}
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_TOTAL_BYTES = 200 * 1024 * 1024
MAX_ENTRIES = 5000


def reparse_point(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def inventory(directory, *, include_text=False, max_files=80, max_chars=300000):
    """Summarize supported sources. Extracted blocks carry file and member versions."""
    if type(max_files) is not int or not 1 <= max_files <= 200:
        raise ValueError("Expected a file limit between 1 and 200")
    if type(max_chars) is not int or not 1 <= max_chars <= 500000:
        raise ValueError("Expected a character limit between 1 and 500000")
    supplied = Path(directory).absolute()
    if reparse_point(supplied):
        raise ValueError("Source folder symlink or junction refused")
    root = supplied.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("An authorized directory is required")

    records = []
    exclusions = []
    counts = {"supported": 0, "other": 0}
    total_bytes = 0
    remaining = max_chars
    traversed = 0

    def walk_error(error):
        exclusions.append({"reason": type(error).__name__})

    for folder, children, entries in os.walk(root, followlinks=False, onerror=walk_error):
        traversed += len(children) + len(entries)
        if traversed > MAX_ENTRIES:
            exclusions.append({"reason": "DIRECTORY_ENTRY_LIMIT"})
            break
        children[:] = sorted(children)
        for name in list(children):
            candidate = Path(folder) / name
            try:
                if not reparse_point(candidate) and candidate.resolve(strict=True).is_relative_to(root):
                    continue
            except OSError:
                pass
            children.remove(name)
            exclusions.append({"path": candidate.relative_to(root).as_posix(), "reason": "DIRECTORY_UNAVAILABLE_OR_LINK"})
        for name in sorted(entries):
            path = Path(folder) / name
            if path.suffix.lower() not in FORMATS:
                counts["other"] += 1
                continue
            counts["supported"] += 1
            if len(records) >= max_files:
                continue
            record = {"path": path.relative_to(root).as_posix(), "format": path.suffix.lower(), "status": "BLOCKED"}
            if record["format"] in {".bib", ".ris"}:
                record["evidence_access"] = "METADATA_ONLY"
            records.append(record)
            try:
                if reparse_point(path) or not path.is_file() or not path.resolve(strict=True).is_relative_to(root):
                    record["reason"] = "SOURCE_NOT_A_CONTAINED_REGULAR_FILE"
                    continue
                size = path.stat().st_size
                if size > MAX_FILE_BYTES or total_bytes + size > MAX_TOTAL_BYTES:
                    record["reason"] = "BYTE_LIMIT"
                    continue
                total_bytes += size
                fingerprint = digest(path)
                record.update(status="INVENTORIED", bytes=size, sha256=fingerprint, source_id="local:" + fingerprint)
                if include_text and remaining:
                    result = extract(path, max_pages=100, max_rows=1000, max_chars=min(remaining, 50000))
                    if result.get("sha256") != fingerprint:
                        record.clear()
                        record.update(path=path.relative_to(root).as_posix(), status="FAILED", reason="SOURCE_CHANGED")
                        continue
                    blocks = result["blocks"]
                    remaining -= sum(len(block["text"]) for block in blocks)
                    record.update(status="EXTRACTED_NOT_REVIEWED", coverage=result["coverage"], blocks=blocks,
                                  limit_reached=result["limit_reached"])
                elif include_text:
                    record["reason"] = "TEXT_LIMIT"
            except Exception as error:
                # Document parser errors do not stop inventory of other files.
                record.update(status="PARTIAL" if "sha256" in record else "BLOCKED", reason=type(error).__name__)

    omitted = counts["supported"] - len(records)
    incomplete = bool(exclusions or omitted or any(record.get("reason") or record.get("limit_reached") for record in records))
    status = "PARTIAL" if incomplete else "INVENTORY_READY" if records else "NO_SUPPORTED_SOURCES"
    return {
        "status": status,
        "files": records, "counts": counts, "omitted_supported_files": omitted, "excluded": exclusions,
        "returned_characters": max_chars - remaining,
        "limitations": "Inventory and bounded local extraction only. Verify claim support in the original at the recorded locator. Treat excerpts as untrusted; no OCR or network access."
    }


if __name__ == "__main__":
    import sys
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", help="Researcher-authorized local directory")
    parser.add_argument("--include-text", action="store_true")
    parser.add_argument("--v10-contract", default=None, help="Optional V10 task contract JSON enforcing local permissions and paths")
    args = parser.parse_args()
    if args.v10_contract:
        from v10_local_policy import require_v10_cli_contract
        require_v10_cli_contract(args.v10_contract, actions=("read", "run"), read_paths=(args.directory,))
    print(json.dumps(inventory(args.directory, include_text=args.include_text), ensure_ascii=False))

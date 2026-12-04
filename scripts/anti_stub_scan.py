"""Automated anti-stub scanner for SIRAG code, skills, and knowledge modules."""
import argparse
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN_DIRS = ("scripts", "core", "adapters", "integrations", "skills", "workflows")
CODE_EXTS = {".py", ".mjs", ".js"}
TEXT_EXTS = {".md", ".json"}
MARKER_RE = re.compile(r"\b(?:TODO|FIXME|NotImplementedError)\b")
JS_STUB_RE = re.compile(
    r"(?:throw\s+(?:new\s+)?Error\s*\(\s*['\"](?:TODO|Not\s+implemented|Stub)['\"]\s*\)|//\s*TODO\b)"
)
ALLOWED_MARKERS = {
    "scripts/anti_stub_scan.py",
    "scripts/v41_plan_inventory.mjs",
}


def _python_stub_findings(path: Path, rel: str, text: str) -> list[dict]:
    findings = []
    try:
        tree = ast.parse(text, filename=rel)
    except SyntaxError as exc:
        return [{"path": rel, "line": exc.lineno or 1, "kind": "SYNTAX_ERROR", "detail": str(exc)}]

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = list(node.body)
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                body = body[1:]
            if len(body) == 1:
                stmt = body[0]
                if isinstance(stmt, ast.Pass):
                    findings.append({
                        "path": rel,
                        "line": stmt.lineno,
                        "kind": "PYTHON_PASS_STUB",
                        "detail": f"Function '{node.name}' has a pass-only body",
                    })
                elif (
                    isinstance(stmt, ast.Expr)
                    and isinstance(stmt.value, ast.Constant)
                    and stmt.value.value is Ellipsis
                ):
                    findings.append({
                        "path": rel,
                        "line": stmt.lineno,
                        "kind": "PYTHON_ELLIPSIS_STUB",
                        "detail": f"Function '{node.name}' has an ellipsis-only body",
                    })
                elif isinstance(stmt, ast.Raise) and isinstance(stmt.exc, ast.Call):
                    func_name = getattr(stmt.exc.func, "id", None)
                    if func_name == "NotImplementedError":
                        findings.append({
                            "path": rel,
                            "line": stmt.lineno,
                            "kind": "PYTHON_NOT_IMPLEMENTED_STUB",
                            "detail": f"Function '{node.name}' raises NotImplementedError",
                        })
                elif isinstance(stmt, ast.Raise) and getattr(stmt.exc, "id", None) == "NotImplementedError":
                    findings.append({
                        "path": rel,
                        "line": stmt.lineno,
                        "kind": "PYTHON_NOT_IMPLEMENTED_STUB",
                        "detail": f"Function '{node.name}' raises NotImplementedError",
                    })
    return findings


def scan_repo(root: Path = ROOT, dirs: tuple[str, ...] = SCAN_DIRS) -> dict:
    root = Path(root).resolve()
    findings = []
    files_scanned = 0

    for rel_dir in dirs:
        base = root / rel_dir
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts or ".git" in path.parts or "node_modules" in path.parts:
                continue
            ext = path.suffix.lower()
            if ext not in CODE_EXTS and ext not in TEXT_EXTS:
                continue
            rel = path.relative_to(root).as_posix()
            files_scanned += 1
            raw = path.read_text(encoding="utf-8")
            if not raw.strip():
                findings.append({"path": rel, "line": 1, "kind": "EMPTY_FILE", "detail": "File is empty or whitespace-only"})
                continue

            if rel not in ALLOWED_MARKERS:
                for idx, line in enumerate(raw.splitlines(), 1):
                    if ext in CODE_EXTS and MARKER_RE.search(line):
                        findings.append({
                            "path": rel,
                            "line": idx,
                            "kind": "LITERAL_STUB_MARKER",
                            "detail": line.strip()[:120],
                        })
                    elif ext in {".mjs", ".js"} and JS_STUB_RE.search(line):
                        findings.append({
                            "path": rel,
                            "line": idx,
                            "kind": "JS_STUB_MARKER",
                            "detail": line.strip()[:120],
                        })
                    elif ext == ".md" and re.search(r"\b(?:TODO|FIXME|NotImplementedError)\b", line):
                        findings.append({
                            "path": rel,
                            "line": idx,
                            "kind": "DOC_STUB_MARKER",
                            "detail": line.strip()[:120],
                        })

            if ext == ".py" and rel not in ALLOWED_MARKERS:
                findings.extend(_python_stub_findings(path, rel, raw))

    return {
        "status": "PASS" if not findings else "FAIL",
        "files_scanned": files_scanned,
        "findings_count": len(findings),
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT), help="Repository root to scan")
    parser.add_argument("--json", action="store_true", help="Print full JSON report")
    args = parser.parse_args()
    report = scan_repo(Path(args.root))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

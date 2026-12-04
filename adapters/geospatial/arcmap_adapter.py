# -*- coding: utf-8 -*-
"""
Python 3 Bridge Adapter for ArcGIS Desktop / ArcMap 10.x (Python 2.7).
Never touches original inputs; records StepExecutionRecord provenance accurately.
"""
import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path

WORKER_PY27 = Path(__file__).resolve().parent / "arcmap_worker_py27.py"
DEFAULT_ARCMAP_PYTHON = Path(r"C:\Python27\ArcGIS10.8\python.exe")

def _sha256(p: Path):
    if not p or not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def execute_arcmap_step(step_id: str, spec: dict, interpreter: str = None, timeout: int = 45) -> dict:
    py27 = Path(interpreter) if interpreter else DEFAULT_ARCMAP_PYTHON
    if not py27.is_file():
        return {
            "step_id": step_id,
            "engine": "arcmap_10x",
            "engine_version": "unknown",
            "command_or_api": "arcmap_worker_py27.py",
            "inputs": [{"path": spec.get("input_path", ""), "sha256": None}],
            "outputs": [],
            "status": "BLOCKED",
            "notes": f"ArcMap Python 2.7 executable not found at {py27}"
        }

    t0 = time.time()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(spec, tf, ensure_ascii=True)
        job_file = Path(tf.name)
    try:
        run = subprocess.run([str(py27), "-B", str(WORKER_PY27), str(job_file)], capture_output=True, text=True, timeout=timeout, check=False)
        elapsed_ms = round((time.time() - t0) * 1000.0, 2)
        if run.returncode != 0 or not run.stdout.strip():
            return {
                "step_id": step_id, "engine": "arcmap_10x", "engine_version": "10.x",
                "command_or_api": f"{py27} -B arcmap_worker_py27.py",
                "inputs": [{"path": spec.get("input_path", ""), "sha256": _sha256(Path(spec["input_path"])) if spec.get("input_path") else None}],
                "outputs": [], "elapsed_ms": elapsed_ms, "status": "FAIL",
                "notes": (run.stderr or run.stdout or f"exit {run.returncode}")[:400]
            }
        data = json.loads(run.stdout.splitlines()[-1])
        out_path = Path(data["output_path"]) if data.get("output_path") else None
        in_path = Path(spec["input_path"]) if spec.get("input_path") else None
        return {
            "step_id": step_id,
            "engine": "arcmap_10x",
            "engine_version": data.get("version") or "10.x",
            "command_or_api": data.get("tool") or f"arcpy.mapping ({spec.get('action', 'probe')})",
            "parameters": {k: v for k, v in spec.items() if k not in ("input_path", "output_path")},
            "inputs": [{"path": str(in_path), "sha256": _sha256(in_path)}] if in_path else [],
            "outputs": [{"path": str(out_path), "sha256": _sha256(out_path)}] if out_path and out_path.exists() else [],
            "elapsed_ms": elapsed_ms,
            "status": "PASS" if data.get("status") in ("PASS", "INITIALIZED") else "BLOCKED",
            "result_detail": data,
            "notes": f"License: {data.get('license', 'unknown')}, Python {data.get('python', '2.7')}"
        }
    except subprocess.TimeoutExpired:
        return {"step_id": step_id, "engine": "arcmap_10x", "engine_version": "10.x", "command_or_api": "arcmap_worker_py27.py", "inputs": [], "outputs": [], "status": "BLOCKED", "notes": "Timed out"}
    finally:
        job_file.unlink(missing_ok=True)

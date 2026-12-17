"""Optional local Waraqa OCR adapter (Python `ieasybooks/waraqa` & Rust `ieasybooks/waraqa-rs`).

Apache-2.0 external engine; never bundled inside SIRAG's MIT repository or portable ZIPs.
Runs 100% offline on CPU via ONNX Runtime when local weights are cached out-of-repo.
Zero heavy imports on module load; zero silent network downloads.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

MAX_OCR_PIXELS = 20_000_000
MAX_OCR_OUTPUT_BYTES = 2_000_000
SUPPORTED_MODELS = ("v1", "v1-int8")
WARAQA_LIMITATIONS = (
    "Waraqa v1 is tuned for printed Arabic (modern & Turath). "
    "OCR is draft text requiring visual verification; complex multi-column tables, "
    "handwriting, watermarks, and mixed-script forms require manual review."
)


def _sirag_data_root() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
        return base / "SIRAG"
    return Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share"))) / "sirag"


def _sirag_cache_root() -> Path:
    env_dir = os.environ.get("SIRAG_CACHE_DIR")
    if env_dir:
        return Path(env_dir).expanduser()
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
        return base / "SIRAG" / "cache"
    return Path(os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))) / "sirag"


def _isolated_venv_python() -> Path | None:
    env_py = os.environ.get("SIRAG_OCR_PYTHON")
    candidates: list[Path] = []
    if env_py:
        candidates.append(Path(env_py))
    tools = _sirag_data_root() / "tools"
    if os.name == "nt":
        candidates.extend([
            tools / "venv312" / "Scripts" / "python.exe",
            tools / "waraqa_venv" / "Scripts" / "python.exe",
        ])
    else:
        candidates.extend([
            tools / "venv312" / "bin" / "python",
            tools / "waraqa_venv" / "bin" / "python",
        ])
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _venv_has_package(py_exe: Path, package_name: str) -> bool:
    """Inspect isolated venv site-packages on disk without spawning heavy imports."""
    venv_root = py_exe.parent.parent
    site_candidates = [
        venv_root / "Lib" / "site-packages" / package_name,
        *(venv_root / "lib").glob(f"python*/site-packages/{package_name}"),
    ]
    return any(p.is_dir() or p.with_suffix(".py").is_file() for p in site_candidates)


def find_waraqa_binary() -> tuple[str | None, str | None]:
    """Locate isolated waraqa-rs CLI binary and optional ONNX Runtime shared library."""
    candidates: list[Path] = []
    env_bin = os.environ.get("SIRAG_WARAQA_BIN")
    if env_bin:
        candidates.append(Path(env_bin))
    hit = shutil.which("waraqa")
    if hit:
        candidates.append(Path(hit))
    tools = _sirag_data_root() / "tools" / "waraqa"
    if os.name == "nt":
        candidates.extend([
            tools / "waraqa.exe",
            tools / "bin" / "waraqa.exe",
        ])
    else:
        candidates.extend([
            tools / "waraqa",
            tools / "bin" / "waraqa",
        ])
    exe = next((str(p.resolve()) for p in candidates if p.is_file()), None)
    if not exe:
        return None, None
    exe_p = Path(exe)
    ort_candidates: list[Path] = []
    if os.environ.get("ORT_DYLIB_PATH"):
        ort_candidates.append(Path(os.environ["ORT_DYLIB_PATH"]))
    lib_name = "onnxruntime.dll" if os.name == "nt" else ("libonnxruntime.dylib" if sys.platform == "darwin" else "libonnxruntime.so")
    ort_candidates.extend([
        exe_p.parent / lib_name,
        tools / lib_name,
    ])
    ort_lib = next((str(p.resolve()) for p in ort_candidates if p.is_file()), None)
    return exe, ort_lib


def find_waraqa_python() -> dict[str, Any]:
    """Discover optional Python `waraqa` package without importing it."""
    try:
        in_current = importlib.util.find_spec("waraqa") is not None
    except (ImportError, ValueError, AttributeError):
        in_current = False
    if in_current:
        return {"available": True, "python": sys.executable, "isolated_venv": False}
    venv_py = _isolated_venv_python()
    if venv_py and _venv_has_package(venv_py, "waraqa"):
        return {"available": True, "python": str(venv_py), "isolated_venv": True}
    return {"available": False, "python": None, "isolated_venv": False}


def find_waraqa_model_dir(model: str = "v1") -> str | None:
    """Locate locally cached Waraqa ONNX weights without making any network call."""
    env_dir = os.environ.get("SIRAG_WARAQA_MODEL_DIR") or os.environ.get("WARAQA_MODEL_DIR")
    candidates: list[Path] = []
    if env_dir:
        candidates.append(Path(env_dir))
    cache = _sirag_cache_root() / "waraqa"
    candidates.extend([
        cache / model,
        cache,
        _sirag_data_root() / "tools" / "waraqa" / "models" / model,
        _sirag_data_root() / "tools" / "waraqa" / "models",
    ])
    hf_home = Path(os.environ.get("HF_HOME", str(Path.home() / ".cache" / "huggingface")))
    hf_snap_root = hf_home / "hub" / "models--ieasybooks-org--waraqa" / "snapshots"
    if hf_snap_root.is_dir():
        for snap in sorted(hf_snap_root.iterdir(), reverse=True):
            if snap.is_dir():
                candidates.append(snap)
    for cand in candidates:
        if cand.is_dir() and any(cand.rglob("*.onnx")):
            return str(cand.resolve())
    return None


def detect_waraqa_backends(model: str = "v1") -> dict[str, Any]:
    """Read-only lazy probe for Waraqa Python & Rust runtimes and cached ONNX weights."""
    variant = model if model in SUPPORTED_MODELS else "v1"
    rs_bin, ort_lib = find_waraqa_binary()
    py_info = find_waraqa_python()
    model_dir = find_waraqa_model_dir(variant)
    rs_ready = bool(rs_bin and model_dir)
    py_ready = bool(py_info["available"] and model_dir)
    return {
        "engine": "waraqa",
        "license": "Apache-2.0",
        "model_variant": variant,
        "available": bool(rs_bin or py_info["available"]),
        "offline_ready": bool(rs_ready or py_ready),
        "auto_download": False,
        "model_dir": model_dir,
        "backends": {
            "waraqa_rs": {
                "available": bool(rs_bin),
                "binary": rs_bin,
                "ort_library": ort_lib,
                "offline_ready": rs_ready,
            },
            "waraqa_python": {
                **py_info,
                "offline_ready": py_ready,
            },
        },
        "limitations": WARAQA_LIMITATIONS,
    }


def _check_image_safety(image_path: Path, max_pixels: int) -> tuple[bool, str | None]:
    if image_path.is_symlink():
        return False, "Symlink image input is not permitted"
    if not image_path.is_file():
        return False, "Image file not found"
    try:
        from PIL import Image  # lightweight std check only when OCR actually runs

        with Image.open(image_path) as im:
            w, h = im.size
        if w <= 0 or h <= 0 or w * h > max_pixels:
            return False, f"Image exceeds OCR pixel limit ({w}x{h} > {max_pixels})"
    except ImportError:
        pass
    except Exception as exc:
        return False, f"Invalid image input: {type(exc).__name__}"
    return True, None


def _run_waraqa_rs(
    image_path: Path,
    *,
    binary: str,
    ort_lib: str | None,
    model: str,
    model_dir: str | None,
    line_mode: bool,
    timeout: int,
    max_output_bytes: int,
) -> dict[str, Any]:
    cmd = [binary]
    if model in SUPPORTED_MODELS:
        cmd.extend(["--model", model])
    if ort_lib:
        cmd.extend(["--ort-library", ort_lib])
    if model_dir:
        cmd.extend(["--model-dir", model_dir])
    if line_mode:
        cmd.append("--line")
    cmd.append(str(image_path))

    env = os.environ.copy()
    env["HF_HUB_OFFLINE"] = "1"
    if ort_lib:
        env["ORT_DYLIB_PATH"] = ort_lib
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return {"status": "OCR_FAILED", "engine": "waraqa_rs", "text": "", "confidence": None, "low_confidence": True, "reason": "TIMEOUT"}
    except OSError as exc:
        return {"status": "OCR_FAILED", "engine": "waraqa_rs", "text": "", "confidence": None, "low_confidence": True, "reason": type(exc).__name__}

    if len(proc.stdout) > max_output_bytes:
        return {"status": "OCR_FAILED", "engine": "waraqa_rs", "text": "", "confidence": None, "low_confidence": True, "reason": "OCR_OUTPUT_CAP"}
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace")[:240]
        return {"status": "OCR_FAILED", "engine": "waraqa_rs", "text": "", "confidence": None, "low_confidence": True, "stderr": err}

    text = proc.stdout.decode("utf-8", errors="replace").strip()
    words = text.split()
    return {
        "status": "OCR_OK" if text else "OCR_NO_TEXT",
        "engine": "waraqa_rs",
        "model_variant": model,
        "text": text,
        "parts": {"body": text} if text else {},
        "word_count": len(words),
        "confidence": None,
        "confidence_semantics": "UNSCORED_NEURAL_OCR_REQUIRES_VISUAL_SPOTCHECK",
        "low_confidence": len(words) == 0,
        "limitations": WARAQA_LIMITATIONS,
    }


_PYTHON_WORKER_CODE = r"""
import json, os, sys
from pathlib import Path

payload = json.loads(sys.stdin.read())
image_path = Path(payload["image_path"])
model_variant = payload.get("model", "v1")
model_dir = payload.get("model_dir")
line_mode = bool(payload.get("line_mode", False))
allow_network = bool(payload.get("allow_network", False))

if not allow_network:
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"

from waraqa import Waraqa

ocr = None
if model_dir:
    md = Path(model_dir)
    if hasattr(Waraqa, "from_dir"):
        try:
            ocr = Waraqa.from_dir(str(md))
        except Exception:
            ocr = None
    if ocr is None and hasattr(Waraqa, "from_local"):
        try:
            ocr = Waraqa.from_local(str(md))
        except Exception:
            ocr = None
if ocr is None:
    if hasattr(Waraqa, "from_hub"):
        try:
            ocr = Waraqa.from_hub(model_variant, local_files_only=not allow_network)
        except TypeError:
            ocr = Waraqa.from_hub(model_variant)
    else:
        ocr = Waraqa(model_variant)

text = ""
parts = {}
if not line_mode and hasattr(ocr, "read_page"):
    res = ocr.read_page(str(image_path))
    if isinstance(res, str):
        text = res.strip()
        parts = {"body": text} if text else {}
    elif isinstance(res, dict):
        text = str(res.get("text") or "").strip()
        parts = res.get("parts") or ({"body": text} if text else {})
    elif hasattr(res, "parts") and callable(res.parts):
        raw_parts = res.parts() or {}
        parts = {str(k): (v if isinstance(v, str) else "\n".join(map(str, v))) for k, v in raw_parts.items() if v}
        text = str(getattr(res, "text", "") or "\n".join(parts.values())).strip()
    else:
        text = str(getattr(res, "text", res) or "").strip()
        parts = {"body": text} if text else {}
else:
    if hasattr(ocr, "read"):
        try:
            res = ocr.read(str(image_path), crop=True, split=not line_mode)
        except TypeError:
            res = ocr.read(str(image_path))
    elif callable(ocr):
        res = ocr(str(image_path))
    else:
        raise RuntimeError("Unsupported Waraqa API surface")
    if isinstance(res, str):
        text = res.strip()
    elif isinstance(res, dict):
        text = str(res.get("text") or "").strip()
        parts = res.get("parts") or {}
    else:
        text = str(getattr(res, "text", res) or "").strip()
    if text and not parts:
        parts = {"body": text}

print(json.dumps({"text": text, "parts": parts}, ensure_ascii=False))
"""


def _run_waraqa_python(
    image_path: Path,
    *,
    python_exe: str,
    model: str,
    model_dir: str | None,
    line_mode: bool,
    timeout: int,
    max_output_bytes: int,
    allow_network: bool,
) -> dict[str, Any]:
    env = os.environ.copy()
    env["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    if not allow_network:
        env["HF_HUB_OFFLINE"] = "1"
    req = json.dumps({
        "image_path": str(image_path),
        "model": model,
        "model_dir": model_dir,
        "line_mode": line_mode,
        "allow_network": allow_network,
    }, ensure_ascii=False)
    try:
        proc = subprocess.run(
            [python_exe, "-c", _PYTHON_WORKER_CODE],
            input=req.encode("utf-8"),
            capture_output=True,
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return {"status": "OCR_FAILED", "engine": "waraqa_python", "text": "", "confidence": None, "low_confidence": True, "reason": "TIMEOUT"}
    except OSError as exc:
        return {"status": "OCR_FAILED", "engine": "waraqa_python", "text": "", "confidence": None, "low_confidence": True, "reason": type(exc).__name__}

    if len(proc.stdout) > max_output_bytes:
        return {"status": "OCR_FAILED", "engine": "waraqa_python", "text": "", "confidence": None, "low_confidence": True, "reason": "OCR_OUTPUT_CAP"}
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace")[-300:]
        return {"status": "OCR_FAILED", "engine": "waraqa_python", "text": "", "confidence": None, "low_confidence": True, "stderr": err}

    raw_out = proc.stdout.decode("utf-8", errors="replace").strip()
    try:
        last_line = raw_out.splitlines()[-1] if raw_out else "{}"
        parsed = json.loads(last_line)
    except json.JSONDecodeError:
        return {"status": "OCR_FAILED", "engine": "waraqa_python", "text": "", "confidence": None, "low_confidence": True, "reason": "INVALID_WORKER_JSON"}

    text = str(parsed.get("text") or "").strip()
    parts = parsed.get("parts") if isinstance(parsed.get("parts"), dict) else {}
    words = text.split()
    return {
        "status": "OCR_OK" if text else "OCR_NO_TEXT",
        "engine": "waraqa_python",
        "model_variant": model,
        "text": text,
        "parts": parts,
        "word_count": len(words),
        "confidence": None,
        "confidence_semantics": "UNSCORED_NEURAL_OCR_REQUIRES_VISUAL_SPOTCHECK",
        "low_confidence": len(words) == 0,
        "limitations": WARAQA_LIMITATIONS,
    }


def ocr_image_with_waraqa(
    image_path: str | Path,
    *,
    model: str = "v1",
    backend: str = "auto",
    line_mode: bool = False,
    timeout: int = 90,
    max_pixels: int = MAX_OCR_PIXELS,
    max_output_bytes: int = MAX_OCR_OUTPUT_BYTES,
    allow_network: bool = False,
) -> dict[str, Any]:
    """Run local Waraqa OCR on an image using cached weights (never auto-downloads by default)."""
    if model not in SUPPORTED_MODELS:
        raise ValueError(f"Unsupported Waraqa model variant: {model}")
    if backend not in ("auto", "waraqa_rs", "waraqa_python"):
        raise ValueError(f"Unsupported Waraqa backend: {backend}")

    img = Path(image_path)
    ok, err = _check_image_safety(img, max_pixels)
    if not ok:
        return {
            "status": "OCR_RASTER_LIMIT" if err and "pixel limit" in err else "OCR_FAILED",
            "engine": "waraqa",
            "text": "",
            "confidence": None,
            "low_confidence": True,
            "reason": err,
        }

    info = detect_waraqa_backends(model)
    rs_info = info["backends"]["waraqa_rs"]
    py_info = info["backends"]["waraqa_python"]
    model_dir = info["model_dir"]

    if not allow_network and not model_dir:
        return {
            "status": "OCR_UNAVAILABLE",
            "engine": "waraqa",
            "model_variant": model,
            "text": "",
            "confidence": None,
            "low_confidence": True,
            "reason": "Waraqa ONNX models not cached locally and silent network download is disabled.",
        }

    if backend in ("auto", "waraqa_python") and py_info["available"]:
        return _run_waraqa_python(
            img,
            python_exe=py_info["python"],
            model=model,
            model_dir=model_dir,
            line_mode=line_mode,
            timeout=timeout,
            max_output_bytes=max_output_bytes,
            allow_network=allow_network,
        )
    if backend in ("auto", "waraqa_rs") and rs_info["available"]:
        return _run_waraqa_rs(
            img,
            binary=rs_info["binary"],
            ort_lib=rs_info["ort_library"],
            model=model,
            model_dir=model_dir,
            line_mode=line_mode,
            timeout=timeout,
            max_output_bytes=max_output_bytes,
        )

    return {
        "status": "OCR_UNAVAILABLE",
        "engine": backend if backend != "auto" else "waraqa",
        "model_variant": model,
        "text": "",
        "confidence": None,
        "low_confidence": True,
        "reason": "Requested Waraqa runtime is not installed locally.",
    }

"""Optional local PaddleOCR-VL-1.8 adapter (0.9B VLM + PP-DocLayoutV4 for complex tables, LaTeX formulas & multilingual scans).

External open-source model (`PaddlePaddle/PaddleOCR-VL-1.8`); never bundled inside SIRAG's MIT repo.
Runs strictly offline using locally cached weights inside an isolated Python environment (e.g. venv312 + CUDA GPU).
Zero heavy imports on module load; zero silent network downloads.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

MAX_OCR_PIXELS = 20_000_000
MAX_OCR_OUTPUT_BYTES = 4_000_000
RECOMMENDED_MIN_VRAM_MB = 4096
PADDLE_VLM_LIMITATIONS = (
    "PaddleOCR-VL-1.8 is an autoregressive 0.9B VLM suited for complex tables, LaTeX formulas, "
    "charts, skewed scans, and multilingual layouts. Verify numerals, formulas, Arabic diacritics, "
    "and merged table cells against the source PDF before citation."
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
    env_py = os.environ.get("SIRAG_VLM_PYTHON") or os.environ.get("SIRAG_OCR_PYTHON")
    candidates: list[Path] = []
    if env_py:
        candidates.append(Path(env_py))
    tools = _sirag_data_root() / "tools"
    if os.name == "nt":
        candidates.extend([
            tools / "venv312" / "Scripts" / "python.exe",
            tools / "paddleocr_venv" / "Scripts" / "python.exe",
        ])
    else:
        candidates.extend([
            tools / "venv312" / "bin" / "python",
            tools / "paddleocr_venv" / "bin" / "python",
        ])
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _venv_has_package(py_exe: Path, package_name: str) -> bool:
    venv_root = py_exe.parent.parent
    site_candidates = [
        venv_root / "Lib" / "site-packages" / package_name,
        *(venv_root / "lib").glob(f"python*/site-packages/{package_name}"),
    ]
    return any(p.is_dir() or p.with_suffix(".py").is_file() for p in site_candidates)


def detect_gpu_info() -> dict[str, Any]:
    """Read-only NVIDIA GPU VRAM probe via nvidia-smi (no CUDA context initialization)."""
    smi = shutil.which("nvidia-smi")
    if not smi:
        return {"available": False, "name": None, "vram_mb": 0, "vram_sufficient": False}
    try:
        proc = subprocess.run(
            [smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return {"available": False, "name": None, "vram_mb": 0, "vram_sufficient": False}
        first = proc.stdout.strip().splitlines()[0]
        parts = [p.strip() for p in first.split(",")]
        name = parts[0] if parts else None
        vram_mb = int(float(parts[1])) if len(parts) > 1 else 0
        return {
            "available": True,
            "name": name,
            "vram_mb": vram_mb,
            "vram_sufficient": vram_mb >= RECOMMENDED_MIN_VRAM_MB,
        }
    except Exception:
        return {"available": False, "name": None, "vram_mb": 0, "vram_sufficient": False}


def find_paddleocr_vl_runtime() -> dict[str, Any]:
    """Discover optional PaddleOCR-VL runtime (`paddleocr` or `transformers`+`torch`) without importing."""
    def _has_local(mod: str) -> bool:
        try:
            return importlib.util.find_spec(mod) is not None
        except (ImportError, ValueError, AttributeError):
            return False

    if _has_local("paddleocr"):
        return {"available": True, "backend": "paddleocr", "python": sys.executable, "isolated_venv": False}
    if _has_local("transformers") and _has_local("torch"):
        return {"available": True, "backend": "transformers", "python": sys.executable, "isolated_venv": False}

    venv_py = _isolated_venv_python()
    if venv_py:
        if _venv_has_package(venv_py, "paddleocr"):
            return {"available": True, "backend": "paddleocr", "python": str(venv_py), "isolated_venv": True}
        if _venv_has_package(venv_py, "transformers") and _venv_has_package(venv_py, "torch"):
            return {"available": True, "backend": "transformers", "python": str(venv_py), "isolated_venv": True}

    return {"available": False, "backend": None, "python": None, "isolated_venv": False}


def find_paddleocr_vl_model_dir() -> str | None:
    """Locate locally cached PaddleOCR-VL-1.8 weights without making any network call."""
    env_dir = os.environ.get("SIRAG_PADDLEOCR_VL_MODEL_DIR")
    candidates: list[Path] = []
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.append(_sirag_cache_root() / "paddleocr_vl_1_8")
    hf_home = Path(os.environ.get("HF_HOME", str(Path.home() / ".cache" / "huggingface")))
    hf_snap_root = hf_home / "hub" / "models--PaddlePaddle--PaddleOCR-VL-1.8" / "snapshots"
    if hf_snap_root.is_dir():
        for snap in sorted(hf_snap_root.iterdir(), reverse=True):
            if snap.is_dir():
                candidates.append(snap)
    for cand in candidates:
        if cand.is_dir() and (
            (cand / "config.json").is_file()
            or any(cand.rglob("*.safetensors"))
            or any(cand.rglob("*.pdparams"))
        ):
            return str(cand.resolve())
    return None


def detect_paddleocr_vl() -> dict[str, Any]:
    """Read-only lazy capability probe for PaddleOCR-VL-1.8."""
    runtime = find_paddleocr_vl_runtime()
    gpu = detect_gpu_info()
    model_dir = find_paddleocr_vl_model_dir()
    offline_ready = bool(runtime["available"] and model_dir)
    return {
        "engine": "paddleocr_vl_1_8",
        "model_id": "PaddlePaddle/PaddleOCR-VL-1.8",
        "available": bool(runtime["available"]),
        "offline_ready": offline_ready,
        "auto_download": False,
        "runtime": runtime,
        "gpu": gpu,
        "model_dir": model_dir,
        "recommended_for": ["complex_tables", "latex_formulas", "multilingual_rtl_ltr", "skewed_scans", "charts"],
        "install_hint": (
            "Install into isolated venv312 (verify Hugging Face model card license first): "
            "paddlepaddle-gpu + paddleocr[doc-parser]>=3.4.0 OR transformers[torch,vision]"
        ),
        "limitations": PADDLE_VLM_LIMITATIONS,
    }


def extract_structured_elements_from_markdown(markdown: str) -> dict[str, Any]:
    """Parse candidate tables and LaTeX formulas from VLM Markdown output (tagged layout_review: NOT_RUN)."""
    tables: list[dict[str, Any]] = []
    formulas: list[str] = []

    for block in re.findall(r"<table\b[^>]*>.*?</table>", markdown, flags=re.I | re.S):
        tables.append({"format": "html", "content": block.strip(), "layout_review": "NOT_RUN"})

    md_table_lines: list[str] = []
    for line in markdown.splitlines():
        if line.strip().startswith("|") and line.strip().endswith("|"):
            md_table_lines.append(line)
        else:
            if len(md_table_lines) >= 2:
                tables.append({"format": "markdown", "content": "\n".join(md_table_lines), "layout_review": "NOT_RUN"})
            md_table_lines = []
    if len(md_table_lines) >= 2:
        tables.append({"format": "markdown", "content": "\n".join(md_table_lines), "layout_review": "NOT_RUN"})

    for m in re.findall(r"\$\$(.+?)\$\$", markdown, flags=re.S):
        clean = m.strip()
        if clean:
            formulas.append(clean)

    return {"body": markdown.strip(), "tables": tables, "formulas_latex": formulas}


_PADDLE_WORKER_CODE = r"""
import json, os, sys
from pathlib import Path

payload = json.loads(sys.stdin.read())
image_path = Path(payload["image_path"])
backend = payload["backend"]
model_dir = payload.get("model_dir")
allow_network = bool(payload.get("allow_network", False))

if not allow_network:
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"

markdown = ""
device = "cpu"

if backend == "paddleocr":
    from paddleocr import PaddleOCRVL
    kwargs = {}
    if model_dir:
        kwargs["vl_rec_model_dir"] = model_dir
    pipeline = PaddleOCRVL(**kwargs)
    output = pipeline.predict(str(image_path))
    chunks = []
    for res in output:
        if hasattr(res, "markdown") and isinstance(res.markdown, dict):
            chunks.append(str(res.markdown.get("markdown_texts") or ""))
        elif hasattr(res, "to_markdown"):
            chunks.append(str(res.to_markdown()))
        else:
            chunks.append(str(res))
    markdown = "\n\n".join(c.strip() for c in chunks if c and c.strip())
    device = "paddle"
elif backend == "transformers":
    import torch
    from PIL import Image
    from transformers import AutoModelForImageTextToText, AutoProcessor

    source = model_dir or "PaddlePaddle/PaddleOCR-VL-1.8"
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device.startswith("cuda") else torch.float32
    processor = AutoProcessor.from_pretrained(source, local_files_only=not allow_network, trust_remote_code=False)
    model = AutoModelForImageTextToText.from_pretrained(
        source,
        dtype=dtype,
        local_files_only=not allow_network,
        trust_remote_code=False,
    ).to(device)
    image = Image.open(image_path).convert("RGB")
    messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": "OCR:"}]}]
    prompt = processor.apply_chat_template(messages, add_generation_prompt=True)
    inputs = processor(text=prompt, images=[image], return_tensors="pt").to(device)
    with torch.no_grad():
        gen_ids = model.generate(**inputs, max_new_tokens=2048)
    markdown = processor.batch_decode(gen_ids[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0].strip()
else:
    raise RuntimeError(f"Unsupported backend: {backend}")

print(json.dumps({"markdown": markdown, "device": device}, ensure_ascii=False))
"""


def ocr_image_with_paddleocr_vl(
    image_path: str | Path,
    *,
    timeout: int = 180,
    max_pixels: int = MAX_OCR_PIXELS,
    max_output_bytes: int = MAX_OCR_OUTPUT_BYTES,
    allow_network: bool = False,
) -> dict[str, Any]:
    """Run local PaddleOCR-VL-1.8 on an image using cached weights inside isolated runtime."""
    img = Path(image_path)
    if img.is_symlink() or not img.is_file():
        return {"status": "OCR_FAILED", "engine": "paddleocr_vl_1_8", "text": "", "confidence": None, "low_confidence": True, "reason": "INVALID_IMAGE_PATH"}
    try:
        from PIL import Image

        with Image.open(img) as im:
            w, h = im.size
        if w <= 0 or h <= 0 or w * h > max_pixels:
            return {"status": "OCR_RASTER_LIMIT", "engine": "paddleocr_vl_1_8", "text": "", "confidence": None, "low_confidence": True, "reason": "OCR_RASTER_LIMIT"}
    except ImportError:
        pass
    except Exception as exc:
        return {"status": "OCR_FAILED", "engine": "paddleocr_vl_1_8", "text": "", "confidence": None, "low_confidence": True, "reason": type(exc).__name__}

    info = detect_paddleocr_vl()
    runtime = info["runtime"]
    model_dir = info["model_dir"]
    if not runtime["available"]:
        return {
            "status": "OCR_UNAVAILABLE",
            "engine": "paddleocr_vl_1_8",
            "text": "",
            "confidence": None,
            "low_confidence": True,
            "reason": "PaddleOCR-VL-1.8 runtime (paddleocr or transformers+torch) is not installed locally.",
        }
    if not allow_network and not model_dir:
        return {
            "status": "OCR_UNAVAILABLE",
            "engine": "paddleocr_vl_1_8",
            "text": "",
            "confidence": None,
            "low_confidence": True,
            "reason": "PaddleOCR-VL-1.8 weights not cached locally and silent network download is disabled.",
        }

    env = os.environ.copy()
    if not allow_network:
        env["HF_HUB_OFFLINE"] = "1"
        env["TRANSFORMERS_OFFLINE"] = "1"
    req = json.dumps({
        "image_path": str(img),
        "backend": runtime["backend"],
        "model_dir": model_dir,
        "allow_network": allow_network,
    }, ensure_ascii=False)
    try:
        proc = subprocess.run(
            [runtime["python"], "-c", _PADDLE_WORKER_CODE],
            input=req.encode("utf-8"),
            capture_output=True,
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return {"status": "OCR_FAILED", "engine": "paddleocr_vl_1_8", "text": "", "confidence": None, "low_confidence": True, "reason": "TIMEOUT"}
    except OSError as exc:
        return {"status": "OCR_FAILED", "engine": "paddleocr_vl_1_8", "text": "", "confidence": None, "low_confidence": True, "reason": type(exc).__name__}

    if len(proc.stdout) > max_output_bytes:
        return {"status": "OCR_FAILED", "engine": "paddleocr_vl_1_8", "text": "", "confidence": None, "low_confidence": True, "reason": "OCR_OUTPUT_CAP"}
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace")[-300:]
        return {"status": "OCR_FAILED", "engine": "paddleocr_vl_1_8", "text": "", "confidence": None, "low_confidence": True, "stderr": err}

    raw_out = proc.stdout.decode("utf-8", errors="replace").strip()
    try:
        parsed = json.loads(raw_out.splitlines()[-1] if raw_out else "{}")
    except json.JSONDecodeError:
        return {"status": "OCR_FAILED", "engine": "paddleocr_vl_1_8", "text": "", "confidence": None, "low_confidence": True, "reason": "INVALID_WORKER_JSON"}

    markdown = str(parsed.get("markdown") or "").strip()
    parts = extract_structured_elements_from_markdown(markdown)
    words = markdown.split()
    return {
        "status": "OCR_OK" if markdown else "OCR_NO_TEXT",
        "engine": "paddleocr_vl_1_8",
        "device": parsed.get("device", "unknown"),
        "text": markdown,
        "markdown": markdown,
        "parts": parts,
        "word_count": len(words),
        "confidence": None,
        "confidence_semantics": "UNSCORED_VLM_OCR_REQUIRES_VISUAL_SPOTCHECK",
        "low_confidence": len(words) == 0,
        "limitations": PADDLE_VLM_LIMITATIONS,
    }

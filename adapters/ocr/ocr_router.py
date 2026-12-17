"""Unified 3-Tier Local OCR Router for SIRAG (Waraqa + PaddleOCR-VL-1.8 + Tesseract).

Deterministic routing policy:
  - Tier 1 (Arabic/Turath printed CPU): Waraqa ONNX (`waraqa_python` / `waraqa_rs`)
  - Tier 2 (Complex tables, LaTeX formulas, multilingual RTL+LTR, skewed scans on local GPU): PaddleOCR-VL-1.8
  - Tier 3 (Guaranteed CPU fallback / Latin-primary): Tesseract OCR

Explicit engine requests never silently fall back when unavailable.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .paddleocr_vl_adapter import detect_paddleocr_vl, ocr_image_with_paddleocr_vl
from .waraqa_adapter import detect_waraqa_backends, ocr_image_with_waraqa

ALLOWED_ENGINES = ("auto", "waraqa", "waraqa-py", "waraqa-rs", "paddleocr-vl", "tesseract")
ALLOWED_PROFILES = ("auto", "arabic_turath", "scientific_complex", "multilingual_light")


def find_tesseract_binary() -> str | None:
    hit = shutil.which("tesseract")
    if hit:
        return hit
    if os.name == "nt":
        la = Path(os.environ.get("LOCALAPPDATA", ""))
        for cand in (
            la / "SIRAG" / "tools" / "tesseract" / "tesseract.exe",
            la / "SIRAG" / "tools" / "tesseract_env" / "Library" / "bin" / "tesseract.exe",
            la / "Programs" / "Tesseract-OCR" / "tesseract.exe",
            Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        ):
            if cand.is_file():
                return str(cand)
    return None


def _ocr_image_tesseract(
    image_path: Path,
    *,
    langs: str = "ara+eng+fra",
    tesseract_bin: str | None = None,
    timeout: int = 60,
) -> dict[str, Any]:
    tbin = tesseract_bin or find_tesseract_binary()
    if not tbin:
        return {
            "status": "OCR_UNAVAILABLE",
            "engine": "tesseract",
            "text": "",
            "parts": {},
            "confidence": 0.0,
            "low_confidence": True,
        }
    cmd = [tbin, str(image_path), "stdout", "-l", langs, "--psm", "6", "tsv"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {
            "status": "OCR_FAILED",
            "engine": "tesseract",
            "text": "",
            "parts": {},
            "confidence": 0.0,
            "low_confidence": True,
            "reason": type(exc).__name__,
        }
    if proc.returncode != 0:
        return {
            "status": "OCR_FAILED",
            "engine": "tesseract",
            "text": "",
            "parts": {},
            "confidence": 0.0,
            "low_confidence": True,
            "stderr": proc.stderr[:200],
        }
    words: list[str] = []
    confs: list[float] = []
    for line in proc.stdout.splitlines()[1:]:
        parts = line.split("\t")
        if len(parts) < 12:
            continue
        txt = parts[11].strip()
        try:
            c = float(parts[10])
        except ValueError:
            c = -1.0
        if txt and c >= 0:
            words.append(txt)
            confs.append(c / 100.0)
    mean_conf = round(sum(confs) / len(confs), 4) if confs else 0.0
    text = " ".join(words)
    return {
        "status": "OCR_OK",
        "engine": "tesseract",
        "text": text,
        "parts": {"body": text} if text else {},
        "confidence": mean_conf,
        "confidence_semantics": "TESSERACT_MEAN_WORD_CONFIDENCE",
        "word_count": len(words),
        "low_confidence": mean_conf < 0.80 or len(words) == 0,
        "limitations": "OCR is draft text; visually verify Arabic diacritics, numerals, tables, and formulas.",
    }


def list_available_ocr_engines(waraqa_model: str = "v1") -> dict[str, Any]:
    """Read-only summary of all 3 local OCR tiers."""
    waraqa = detect_waraqa_backends(waraqa_model)
    paddle = detect_paddleocr_vl()
    tbin = find_tesseract_binary()
    tesseract = {
        "engine": "tesseract",
        "available": bool(tbin),
        "offline_ready": bool(tbin),
        "binary": tbin,
    }
    ready_names = [
        name
        for name, ok in (
            ("waraqa", waraqa["offline_ready"]),
            ("paddleocr_vl_1_8", paddle["offline_ready"]),
            ("tesseract", tesseract["offline_ready"]),
        )
        if ok
    ]
    return {
        "engines_ready": ready_names,
        "any_ready": bool(ready_names),
        "waraqa": waraqa,
        "paddleocr_vl_1_8": paddle,
        "tesseract": tesseract,
    }


def _lang_tokens(langs: str) -> set[str]:
    return {tok.strip().lower() for tok in (langs or "").replace(",", "+").split("+") if tok.strip()}


def select_ocr_engine(
    requested_engine: str = "auto",
    *,
    langs: str = "ara+eng+fra",
    profile: str = "auto",
    waraqa_model: str = "v1",
    inventory: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deterministically select local OCR engine without silent fallback on explicit requests."""
    if requested_engine not in ALLOWED_ENGINES:
        raise ValueError(f"Unsupported OCR engine: {requested_engine}")
    if profile not in ALLOWED_PROFILES:
        raise ValueError(f"Unsupported OCR profile: {profile}")

    inv = inventory or list_available_ocr_engines(waraqa_model)
    w_ready = bool(inv["waraqa"]["offline_ready"])
    w_py_ready = bool(inv["waraqa"]["backends"]["waraqa_python"]["offline_ready"])
    w_rs_ready = bool(inv["waraqa"]["backends"]["waraqa_rs"]["offline_ready"])
    p_ready = bool(inv["paddleocr_vl_1_8"]["offline_ready"])
    p_gpu_ready = bool(p_ready and inv["paddleocr_vl_1_8"]["gpu"].get("vram_sufficient"))
    t_ready = bool(inv["tesseract"]["offline_ready"])

    # Explicit engine overrides: strict, zero silent fallback
    if requested_engine == "waraqa":
        if w_ready:
            return {"selected": "waraqa", "backend": "auto", "reason": "Explicit Waraqa requested"}
        return {"selected": None, "status": "OCR_UNAVAILABLE", "reason": "Waraqa runtime or cached ONNX weights unavailable locally."}
    if requested_engine == "waraqa-py":
        if w_py_ready:
            return {"selected": "waraqa", "backend": "waraqa_python", "reason": "Explicit Waraqa Python requested"}
        return {"selected": None, "status": "OCR_UNAVAILABLE", "reason": "Waraqa Python runtime or cached ONNX weights unavailable locally."}
    if requested_engine == "waraqa-rs":
        if w_rs_ready:
            return {"selected": "waraqa", "backend": "waraqa_rs", "reason": "Explicit Waraqa Rust CLI requested"}
        return {"selected": None, "status": "OCR_UNAVAILABLE", "reason": "Waraqa Rust binary or cached ONNX weights unavailable locally."}
    if requested_engine == "paddleocr-vl":
        if p_ready:
            return {"selected": "paddleocr_vl_1_8", "backend": "auto", "reason": "Explicit PaddleOCR-VL-1.8 requested"}
        return {"selected": None, "status": "OCR_UNAVAILABLE", "reason": "PaddleOCR-VL-1.8 runtime or cached weights unavailable locally."}
    if requested_engine == "tesseract":
        if t_ready:
            return {"selected": "tesseract", "backend": "tesseract", "reason": "Explicit Tesseract requested"}
        return {"selected": None, "status": "OCR_UNAVAILABLE", "reason": "Tesseract binary unavailable locally."}

    # Auto routing by profile & language
    tokens = _lang_tokens(langs)
    has_arabic = bool(tokens & {"ara", "ar", "arabic", "turath"})
    has_latin = bool(tokens & {"eng", "en", "fra", "fr", "deu", "de", "spa", "es"})

    if profile == "scientific_complex":
        if p_gpu_ready or p_ready:
            return {"selected": "paddleocr_vl_1_8", "backend": "auto", "reason": "Scientific complex profile routed to PaddleOCR-VL-1.8"}
        if has_arabic and not has_latin and w_ready:
            return {"selected": "waraqa", "backend": "auto", "reason": "PaddleOCR-VL-1.8 unavailable; Arabic-only fallback to Waraqa"}
        if t_ready:
            return {"selected": "tesseract", "backend": "tesseract", "reason": "PaddleOCR-VL-1.8 unavailable; fallback to Tesseract"}
        if has_arabic and w_ready:
            return {"selected": "waraqa", "backend": "auto", "reason": "Fallback to Waraqa (Arabic-focused)"}
        return {"selected": None, "status": "OCR_UNAVAILABLE", "reason": "No local OCR engine available."}

    if profile == "arabic_turath" or (has_arabic and not has_latin):
        if w_ready:
            return {"selected": "waraqa", "backend": "auto", "reason": "Arabic/Turath routed to lightweight CPU Waraqa"}
        if p_gpu_ready or p_ready:
            return {"selected": "paddleocr_vl_1_8", "backend": "auto", "reason": "Waraqa unavailable; routed to PaddleOCR-VL-1.8"}
        if t_ready:
            return {"selected": "tesseract", "backend": "tesseract", "reason": "Fallback to local Tesseract"}
        return {"selected": None, "status": "OCR_UNAVAILABLE", "reason": "No local OCR engine available."}

    if has_arabic and has_latin:
        if p_gpu_ready:
            return {"selected": "paddleocr_vl_1_8", "backend": "auto", "reason": "Mixed Arabic+Latin routed to GPU PaddleOCR-VL-1.8"}
        if t_ready:
            return {"selected": "tesseract", "backend": "tesseract", "reason": "Mixed Arabic+Latin routed to multilingual Tesseract"}
        if w_ready:
            return {"selected": "waraqa", "backend": "auto", "reason": "Fallback to Waraqa (verify non-Arabic tokens manually)"}
        return {"selected": None, "status": "OCR_UNAVAILABLE", "reason": "No local OCR engine available."}

    # Latin-only / general fallback
    if t_ready:
        return {"selected": "tesseract", "backend": "tesseract", "reason": "Non-Arabic text routed to Tesseract"}
    if p_ready:
        return {"selected": "paddleocr_vl_1_8", "backend": "auto", "reason": "Tesseract unavailable; routed to PaddleOCR-VL-1.8"}
    return {"selected": None, "status": "OCR_UNAVAILABLE", "reason": "No suitable local OCR engine available for requested languages."}


def ocr_image(
    image_path: str | Path,
    *,
    langs: str = "ara+eng+fra",
    engine: str = "auto",
    profile: str = "auto",
    waraqa_model: str = "v1",
    line_mode: bool = False,
    allow_network: bool = False,
    tesseract_bin: str | None = None,
) -> dict[str, Any]:
    """Execute local OCR via the hybrid 3-tier router."""
    decision = select_ocr_engine(engine, langs=langs, profile=profile, waraqa_model=waraqa_model)
    selected = decision.get("selected")
    if not selected:
        return {
            "status": "OCR_UNAVAILABLE",
            "engine": engine,
            "routing_reason": decision.get("reason", "Unavailable"),
            "text": "",
            "parts": {},
            "confidence": None,
            "low_confidence": True,
        }

    if selected == "waraqa":
        res = ocr_image_with_waraqa(
            image_path,
            model=waraqa_model,
            backend=decision.get("backend", "auto"),
            line_mode=line_mode,
            allow_network=allow_network,
        )
    elif selected == "paddleocr_vl_1_8":
        res = ocr_image_with_paddleocr_vl(image_path, allow_network=allow_network)
    else:
        res = _ocr_image_tesseract(Path(image_path), langs=langs, tesseract_bin=tesseract_bin)

    res.setdefault("routing_reason", decision.get("reason"))
    return res

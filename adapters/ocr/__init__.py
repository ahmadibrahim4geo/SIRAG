"""SIRAG Hybrid Local OCR Adapters (Waraqa ONNX CPU + PaddleOCR-VL-1.8 Local GPU + Tesseract Fallback).

Zero heavy imports on package load (Tier T0 safe); no silent network downloads.
"""
from .ocr_router import (
    list_available_ocr_engines,
    ocr_image,
    select_ocr_engine,
)
from .paddleocr_vl_adapter import (
    detect_paddleocr_vl,
    ocr_image_with_paddleocr_vl,
)
from .waraqa_adapter import (
    detect_waraqa_backends,
    ocr_image_with_waraqa,
)

__all__ = [
    "detect_paddleocr_vl",
    "detect_waraqa_backends",
    "list_available_ocr_engines",
    "ocr_image",
    "ocr_image_with_paddleocr_vl",
    "ocr_image_with_waraqa",
    "select_ocr_engine",
]

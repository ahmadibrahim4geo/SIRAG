"""SIRAG Arabic Diacritization Engine (DIA / سِرَاج ضَبْط)."""
from .operations import run_dia_operation
from .reviewer import review_diacritization
from .unicode_contract import (
    ORDINARY_DIACRITICS,
    check_base_text_preservation,
    strip_ordinary_diacritics,
    validate_unicode_marks,
)

__all__ = [
    "ORDINARY_DIACRITICS",
    "check_base_text_preservation",
    "review_diacritization",
    "run_dia_operation",
    "strip_ordinary_diacritics",
    "validate_unicode_marks",
]

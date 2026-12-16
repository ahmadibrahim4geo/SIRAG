"""SIRAG Phase 15B — Arabic Linguistic Knowledge Pack (ALKP) engine and tooling."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALKP_DIR = ROOT / "knowledge" / "arabic" / "linguistic-pack"

__all__ = ["ALKP_DIR", "ROOT"]

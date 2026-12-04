"""Convenience module/script wrapper: python scripts/sirag_bench.py or python -m scripts.sirag_bench."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.benchmark.cli import main

if __name__ == "__main__":
    raise SystemExit(main())

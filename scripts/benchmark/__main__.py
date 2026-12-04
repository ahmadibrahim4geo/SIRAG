"""Module execution support: python -m scripts.benchmark ..."""
import sys
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())

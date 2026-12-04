#!/usr/bin/env python3
"""Build the Lig-ZH font from the JSON lexicon."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ligzh.font import build  # noqa: E402


def main() -> int:
    stats = build()
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print(f"TTF   {stats['ttf'] / 1e6:.2f} MB")
    print(f"WOFF2 {stats['woff2'] / 1e6:.2f} MB")
    print(f"plain {stats['plain_woff2'] / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

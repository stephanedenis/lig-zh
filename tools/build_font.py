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
    for key in ("code", "fr", "en", "plain"):
        item = stats[key]
        line = f"{item['family']:<16} TTF {item['ttf'] / 1e6:5.2f} MB"
        if "woff2" in item:
            line += f"  WOFF2 {item['woff2'] / 1e6:5.2f} MB"
        if "advance_max" in item:
            line += f"  avance max {item['advance_max']}"
        if "gloss_max" in item:
            line += f"  glose max {item['gloss_max']}"
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

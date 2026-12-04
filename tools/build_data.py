#!/usr/bin/env python3
"""Build the frozen code table and the JSON lexicon."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ligzh.codes import build_table  # noqa: E402
from ligzh.data import load_words  # noqa: E402
from ligzh.lexicon import build_lexicon  # noqa: E402


def main() -> int:
    words = load_words()
    table = build_table(words, ROOT / "data" / "codes.tsv")
    lessons_path = ROOT / "data" / "lessons.json"
    lessons = (
        json.loads(lessons_path.read_text(encoding="utf-8"))
        if lessons_path.exists()
        else []
    )
    lexicon = build_lexicon(words, table, lessons)

    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    target = dist / "lexicon.json"
    target.write_text(
        json.dumps(lexicon, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    stats = lexicon["stats"]
    print(f"words       {stats['words']}")
    print(f"characters  {stats['chars']}")
    print(f"readings    {stats['readings']}")
    print(f"targets     {stats['targets']}")
    print(f"rules       {stats['rules']} (multi-character words)")
    print(f"erhua r     {stats['erhua']}")
    print(f"groups      {lexicon['table']}")
    print(f"lexicon     {target} ({target.stat().st_size / 1e6:.2f} MB)")

    by_char = {}
    for row in lexicon["codes"]:
        by_char.setdefault(row["c"], []).append(row)
    for char in "是事试室视长行乐得还着":
        rows = by_char.get(char, [])
        if rows:
            print(
                char,
                " ".join(
                    f"{r['code']}{'*' if r['d'] else ''}" for r in rows
                ),
            )
    for word in lexicon["words"]:
        if word["w"] in {"银行", "音乐", "朋友", "学生", "长大", "觉得"}:
            print(
                word["w"],
                word["py"],
                " ".join(word["codes"]),
                "→",
                ",".join(t["code"] for t in word["targets"]) or "-",
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

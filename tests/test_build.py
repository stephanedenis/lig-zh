"""The generated artefacts are internally consistent and reproducible."""

from __future__ import annotations

import csv

from fontTools.ttLib import TTFont

from ligzh.codes import build_table
from ligzh.font import _timestamp


def test_codes_tsv(root):
    path = root / "data" / "codes.tsv"
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    assert len(rows) == 2848
    assert sum(1 for row in rows if row["default"] == "1") == 2632
    assert rows[0]["code"]


def test_rebuild_keeps_letters(words, root):
    first = build_table(words, root / "data" / "codes.tsv")
    second = build_table(words, root / "data" / "codes.tsv")
    assert {key: r.letter for key, r in first.readings.items()} == {
        key: r.letter for key, r in second.readings.items()
    }


def test_font_timestamp(font):
    assert font["head"].modified == _timestamp()
    assert font["head"].created == _timestamp()


def test_font_glyphs(font):
    assert len(font.getGlyphOrder()) == 5540
    assert len([char for char in font.getBestCmap() if "\u3400" <= chr(char) <= "\u9fff"]) == 2632


def test_lexicon_and_font_agree(lexicon, font):
    cmap = font.getBestCmap()
    for char in lexicon["chars"]:
        assert ord(char) in cmap, char
    for word in lexicon["words"]:
        for char in word["chars"]:
            assert char in lexicon["chars"]


def test_dist_files(root):
    dist = root / "dist"
    for name in (
        "fonts.css",
        "lexicon.json",
        "LigZH-Regular.ttf",
        "LigZH-Regular.woff2",
        "LigZHPlain-Regular.ttf",
        "LigZHPlain-Regular.woff2",
    ):
        assert (dist / name).exists(), name
    ttf = TTFont(dist / "LigZH-Regular.ttf")
    assert ttf["name"].getDebugName(1) == "Lig-ZH"

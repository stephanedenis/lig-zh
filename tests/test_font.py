"""The built font: metadata, cmap, shaping, calt/ss01, rendering, sizes."""

from __future__ import annotations

import json

import freetype
import pytest
import uharfbuzz as hb
from PIL import Image
from fontTools.ttLib import TTFont

from ligzh.font import _timestamp


def shape(font: TTFont, path, text: str, features: dict | None = None) -> list[str]:
    blob = hb.Blob.from_file_path(str(path))
    face = hb.Face(blob)
    hb_font = hb.Font(face)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb_font, buf, features if features is not None else {"calt": True})
    order = font.getGlyphOrder()
    return [order[info.codepoint] for info in buf.glyph_infos]


def render(path, text: str, size: int = 64) -> Image.Image:
    blob = hb.Blob.from_file_path(str(path))
    face = hb.Face(blob)
    hb_font = hb.Font(face)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb_font, buf, {"calt": True})
    ft = freetype.Face(str(path))
    ft.set_char_size(size * 64)
    scale = size / 1000
    width = int(sum(pos.x_advance for pos in buf.glyph_positions) * scale) + 40
    height = int(size * 1.9)
    image = Image.new("RGB", (width, height), "#f6f1e7")
    x = 20
    base = int(size * 1.25)
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        ft.load_glyph(info.codepoint, freetype.FT_LOAD_RENDER)
        bitmap = ft.glyph.bitmap
        if bitmap.width and bitmap.rows:
            mask = Image.frombytes("L", (bitmap.width, bitmap.rows), bytes(bitmap.buffer))
            image.paste(
                (28, 27, 25),
                (
                    int(x + pos.x_offset * scale + ft.glyph.bitmap_left),
                    int(base - pos.y_offset * scale - ft.glyph.bitmap_top),
                ),
                mask,
            )
        x += pos.x_advance * scale
    return image


def bands(image: Image.Image) -> list[tuple[int, int]]:
    pixels = image.load()
    width, height = image.size
    rows = [y for y in range(height) if any(pixels[x, y][0] < 120 for x in range(width))]
    result: list[tuple[int, int]] = []
    start = previous = None
    for y in rows:
        if start is None:
            start = y
        elif y != previous + 1:
            result.append((start, previous))
            start = y
        previous = y
    if start is not None:
        result.append((start, previous))
    return result


def test_metadata(font, font_path):
    assert font_path.stat().st_size > 500_000
    assert font["name"].getDebugName(1) == "Lig-ZH"
    assert font["name"].getDebugName(6) == "LigZH-Regular"
    assert "SIL Open Font License" in (font["name"].getDebugName(13) or "")
    assert font["OS/2"].achVendID == "LIGZ"
    assert font["hhea"].ascent == 1000
    assert font["hhea"].descent == -450
    assert font["OS/2"].sTypoAscender == 1000
    assert font["OS/2"].sTypoDescender == -450
    assert font["OS/2"].usWinAscent == 1000
    assert font["OS/2"].usWinDescent == 450
    assert font["head"].modified == _timestamp()


def test_glyph_count(font):
    assert len(font.getGlyphOrder()) == 5540


def test_cmap(font):
    cmap = font.getBestCmap()
    assert len([char for char in cmap if "\u3400" <= chr(char) <= "\u9fff"]) == 2632
    assert cmap[ord("是")] != cmap[ord("学")]
    assert cmap[ord("a")] == "a"


def test_glyph_is_composite(font):
    cmap = font.getBestCmap()
    name = cmap[ord("是")]
    glyph = font["glyf"][name]
    assert glyph.numberOfContours == -1
    assert len(glyph.components) >= 2
    assert glyph.yMin < -300
    advance, _ = font["hmtx"][name]
    assert 1000 <= advance <= 1073


def test_advance_range(font):
    cmap = font.getBestCmap()
    advances = [font["hmtx"][cmap[ord(char)]][0] for char in "是学生银行音乐朋友便宜头发"]
    assert min(advances) >= 1000
    assert max(advances) <= 1073


def test_gsub_features(font):
    tags = {record.FeatureTag for record in font["GSUB"].table.FeatureList.FeatureRecord}
    assert "calt" in tags
    assert "ss01" in tags
    scripts = {record.ScriptTag for record in font["GSUB"].table.ScriptList.ScriptRecord}
    assert "hani" in scripts


def test_calt_words(font, font_path):
    cmap = font.getBestCmap()

    plain = shape(font, font_path, "是")
    assert plain == [cmap[ord("是")]]

    student = shape(font, font_path, "学生")
    assert student[0] == cmap[ord("学")]
    assert student[1] != cmap[ord("生")]

    bank = shape(font, font_path, "银行")
    assert bank[1] != cmap[ord("行")]

    music = shape(font, font_path, "音乐")
    assert music[1] != cmap[ord("乐")]

    friend = shape(font, font_path, "朋友")
    assert friend[1] != cmap[ord("友")]

    father = shape(font, font_path, "爸爸")
    assert father[0] == cmap[ord("爸")]
    assert father[1] != cmap[ord("爸")]

    thanks = shape(font, font_path, "谢谢")
    assert thanks[0] == cmap[ord("谢")]
    assert thanks[1] != cmap[ord("谢")]

    erhua = shape(font, font_path, "一会儿")
    assert erhua[2] != cmap[ord("儿")]

    hair = shape(font, font_path, "头发")
    assert hair[0] != cmap[ord("头")]
    assert hair[1] != cmap[ord("发")]

    repeat = shape(font, font_path, "重复")
    assert repeat[0] != cmap[ord("重")]

    still = shape(font, font_path, "还是")
    assert still[1] != cmap[ord("是")]

    anxious = shape(font, font_path, "着急")
    assert anxious[0] != cmap[ord("着")]


def test_calt_can_be_disabled(font, font_path):
    cmap = font.getBestCmap()
    student = shape(font, font_path, "学生", {"calt": False})
    assert student == [cmap[ord("学")], cmap[ord("生")]]


def test_ss01(font, font_path):
    cmap = font.getBestCmap()
    hidden = shape(font, font_path, "是", {"ss01": True})
    assert hidden != [cmap[ord("是")]]
    assert shape(font, font_path, "学生", {"ss01": True, "calt": False}) != shape(
        font, font_path, "学生"
    )


def test_plain_font(built):
    path = built / "dist" / "LigZHPlain-Regular.ttf"
    assert path.exists()
    plain = TTFont(path)
    assert plain["name"].getDebugName(1) == "Lig-ZH Plain"
    cmap = plain.getBestCmap()
    assert cmap[ord("是")]
    assert "GSUB" not in plain or not plain["GSUB"].table.FeatureList.FeatureRecord


def test_woff2(built, font_path):
    path = built / "dist" / "LigZH-Regular.woff2"
    assert path.exists()
    assert path.stat().st_size < 1_000_000
    woff = TTFont(path)
    assert woff.flavor == "woff2"
    assert len(woff.getBestCmap()) > 2600


def test_rendering_has_a_pinyin_band(font_path, built):
    annotated = render(font_path, "我是学生。")
    plain = render(built / "dist" / "LigZHPlain-Regular.ttf", "我是学生。")
    annotated_bands = bands(annotated)
    plain_bands = bands(plain)
    assert len(annotated_bands) == 2
    assert len(plain_bands) == 1
    assert annotated_bands[0][1] < annotated_bands[1][0]
    assert annotated_bands[1][0] - annotated_bands[0][1] >= 2


def test_font_covers_the_lexicon(font, lexicon):
    cmap = font.getBestCmap()
    missing = [char for char in lexicon["chars"] if ord(char) not in cmap]
    assert not missing


def test_font_size(font_path, built):
    assert font_path.stat().st_size < 2_000_000
    lexicon = built / "dist" / "lexicon.json"
    assert lexicon.stat().st_size < 3_000_000


def test_meaning_metadata(font_fr):
    assert font_fr["name"].getDebugName(1) == "Lig-ZH FR"
    assert font_fr["name"].getDebugName(6) == "LigZHFR-Regular"
    assert font_fr["hhea"].ascent == 1180
    assert font_fr["OS/2"].sTypoAscender == 1180
    assert font_fr["OS/2"].usWinAscent == 1180
    assert font_fr["hhea"].descent == -450


def test_meaning_glyph_has_three_levels(font_fr, root):
    import csv

    with (root / "data" / "glosses.tsv").open(encoding="utf-8") as handle:
        glosses = {
            (row["char"], row["reading"]): row["fr"]
            for row in csv.DictReader(handle, delimiter="\t")
        }
    cmap = font_fr.getBestCmap()
    glyph = font_fr["glyf"][cmap[ord("是")]]
    assert glyph.numberOfContours == -1
    assert glyph.yMax > 1000, "la glose doit dépasser le caractère"
    assert glyph.yMin < -300, "le pinyin doit rester sous la ligne de base"
    assert len(glyph.components) == 1 + len("shi4a") + len(glosses[("是", "shi4")])


def test_meaning_calt(font_fr, font_fr_path):
    cmap = font_fr.getBestCmap()
    bank = shape(font_fr, font_fr_path, "银行")
    assert bank[1] != cmap[ord("行")]
    plain = shape(font_fr, font_fr_path, "银行", {"calt": False})
    assert plain[1] == cmap[ord("行")]


def test_meaning_advance(font_en):
    cmap = font_en.getBestCmap()
    advances = [font_en["hmtx"][cmap[ord(char)]][0] for char in "是学生银行音乐朋友"]
    assert min(advances) >= 1000
    assert max(advances) <= 1500


def test_glosses_complete(root):
    import csv

    with (root / "data" / "glosses.tsv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    assert len(rows) == 2848
    assert all(row["fr"] and row["en"] for row in rows)
    assert all(row["fr"] != "?" and row["en"] != "?" for row in rows)
    assert max(len(row["fr"]) for row in rows) <= 14
    assert max(len(row["en"]) for row in rows) <= 14
    with (root / "data" / "codes.tsv").open(encoding="utf-8") as handle:
        codes = list(csv.DictReader(handle, delimiter="\t"))
    assert len(rows) == len(codes)
    assert {row["char"] for row in rows} == {row["char"] for row in codes}


def test_meaning_fonts_differ(font_fr, font_en):
    cmap_fr = font_fr.getBestCmap()
    cmap_en = font_en.getBestCmap()
    assert cmap_fr[ord("是")] == cmap_en[ord("是")]
    fr = font_fr["glyf"][cmap_fr[ord("是")]]
    en = font_en["glyf"][cmap_en[ord("是")]]
    assert len(fr.components) != len(en.components) or fr.components[1].glyphName != en.components[1].glyphName

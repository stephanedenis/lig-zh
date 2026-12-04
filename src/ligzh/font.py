"""Build the Lig-ZH font: Noto Sans SC + pinyin codes under every character.

Each covered Han character gets an annotated glyph: the character at its
normal size, and a small ``pinyin + tone + letter`` code below the baseline.
The cmap points the character to its default reading; a ``calt`` lookup
switches to the alternate reading in the HSK words where it is needed
(银行 háng, 音乐 yuè, 便宜 pián yi...). The ``ss01`` lookup hides the codes by
falling back to the plain character.

The pinyin code is drawn as scaled components of the font's own Latin glyphs,
so the annotation follows the font size and stays crisp.
"""

from __future__ import annotations

import copy
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
DIST = ROOT / "dist"
BASE_FONT = ASSETS / "NotoSansSC-VF.ttf"

VERSION = "0.1"
FAMILY = "Lig-ZH"
PLAIN_FAMILY = "Lig-ZH Plain"
STYLE = "Regular"
COPYRIGHT = (
    "Copyright 2026 Stéphane Denis. Derived from Noto Sans SC, "
    "Copyright 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font "
    "Name 'Source', under the SIL Open Font License 1.1."
)
LICENSE = (
    "This Font Software is licensed under the SIL Open Font License, "
    "Version 1.1. This license is available with a FAQ at "
    "https://openfontlicense.org"
)
URL = "https://github.com/stephanedenis/lig-zh"

#: Pinyin code geometry, in font units (the font is 1000 units/em).
PINYIN_SCALE = 0.22
PINYIN_Y = -360
PAD = 60

#: Latin characters needed by the codes, plus Chinese punctuation.
LATIN = "abcdefghijklmnopqrstuvwxyz0123456789üê"
PUNCTUATION = "，。！？：；、（）《》“”‘’…—· "


def _timestamp() -> int:
    """Fixed build timestamp, in seconds since 1904-01-01 (TrueType epoch)."""
    unix = datetime(2026, 12, 4, tzinfo=timezone.utc).timestamp()
    return int(unix) + 2_082_844_800


def _variant_name(char: str, code: str) -> str:
    slug = code.replace("ü", "v").replace("ê", "e")
    return f"z{ord(char):04X}_{slug}"


def _subset_base(unicodes: set[int]) -> TTFont:
    """Instantiate Noto Sans SC at 400 and subset it to the covered glyphs."""
    font = TTFont(BASE_FONT)
    if "fvar" not in font:
        raise ValueError(f"{BASE_FONT} is not a variable font")
    instantiateVariableFont(font, {"wght": 400}, inplace=True, updateFontNames=False)
    options = Options()
    options.layout_features = []
    options.drop_tables += ["BASE", "STAT", "vhea", "vmtx", "VORG", "GSUB", "GPOS", "GDEF"]
    subsetter = Subsetter(options=options)
    subsetter.populate(unicodes=unicodes)
    subsetter.subset(font)
    for tag in ("GSUB", "GPOS", "GDEF", "BASE", "STAT", "vhea", "vmtx", "VORG"):
        if tag in font:
            del font[tag]
    return font


def _rename(font: TTFont, family: str, ps_name: str, description: str) -> None:
    name = font["name"]
    drop = {1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 16, 17, 18, 20, 21, 22, 25}
    for record in list(name.names):
        if record.nameID in drop:
            name.names.remove(record)
    records = {
        0: COPYRIGHT,
        1: family,
        2: STYLE,
        3: f"{VERSION};LIGZ;{ps_name}",
        4: f"{family} {STYLE}",
        5: f"Version {VERSION}",
        6: ps_name,
        7: description,
        8: "Stéphane Denis",
        9: "Stéphane Denis",
        11: URL,
        12: URL,
        13: LICENSE,
        14: "https://openfontlicense.org",
        16: family,
        17: STYLE,
    }
    for name_id, value in records.items():
        name.setName(value, name_id, 3, 1, 0x409)
        name.setName(value, name_id, 1, 0, 0)
    font["head"].fontRevision = float(VERSION)
    font["OS/2"].achVendID = "LIGZ"


def _set_metrics(font: TTFont, annotated: bool) -> None:
    head = font["head"]
    head.created = _timestamp()
    head.modified = _timestamp()
    if annotated:
        font["hhea"].ascent = 1000
        font["hhea"].descent = -450
        font["hhea"].lineGap = 0
        os2 = font["OS/2"]
        os2.sTypoAscender = 1000
        os2.sTypoDescender = -450
        os2.sTypoLineGap = 0
        os2.usWinAscent = 1000
        os2.usWinDescent = 450
        os2.fsSelection |= 0x80
    os2 = font["OS/2"]
    os2.usWeightClass = 400
    advances = [advance for advance, _ in font["hmtx"].metrics.values()]
    if advances:
        os2.xAvgCharWidth = int(sum(advances) / len(advances))
    font["hhea"].advanceWidthMax = max(advances, default=1000)
    x_min = y_min = 10**9
    x_max = y_max = -10**9
    for glyph in font["glyf"].glyphs.values():
        if not hasattr(glyph, "numberOfContours"):
            continue
        if glyph.numberOfContours == 0:
            continue
        glyph.recalcBounds(font["glyf"])
        x_min = min(x_min, glyph.xMin)
        y_min = min(y_min, glyph.yMin)
        x_max = max(x_max, glyph.xMax)
        y_max = max(y_max, glyph.yMax)
    if x_min <= x_max:
        head.xMin, head.yMin, head.xMax, head.yMax = x_min, y_min, x_max, y_max


def _code_width(font: TTFont, cmap: dict[int, str], code: str) -> float:
    return sum(font["hmtx"][cmap[ord(char)]][0] * PINYIN_SCALE for char in code)


def _add_variant(
    font: TTFont,
    cmap: dict[int, str],
    char: str,
    code: str,
    advance: int,
) -> None:
    base_name = cmap[ord(char)]
    han_advance = font["hmtx"][base_name][0]
    glyph = Glyph()
    glyph.numberOfContours = -1
    glyph.components = []

    dx = (advance - han_advance) // 2
    component = GlyphComponent()
    component.glyphName = base_name
    component.x = dx
    component.y = 0
    component.flags = 0
    glyph.components.append(component)

    width = _code_width(font, cmap, code)
    x = math.floor((advance - width) / 2)
    for char_code in code:
        latin_name = cmap[ord(char_code)]
        component = GlyphComponent()
        component.glyphName = latin_name
        component.transform = [[PINYIN_SCALE, 0], [0, PINYIN_SCALE]]
        component.x = x
        component.y = PINYIN_Y
        component.flags = 0
        glyph.components.append(component)
        x += font["hmtx"][latin_name][0] * PINYIN_SCALE

    name = _variant_name(char, code)
    font["glyf"][name] = glyph
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = (advance, glyph.xMin)


def _feature_text(
    lexicon: dict,
    chars: list[str],
    variants: dict[str, set[str]],
    plain_names: dict[str, str],
) -> str:
    words = lexicon["words"]
    rules: list[str] = []
    ordered = sorted(
        (word for word in words if len(word["chars"]) > 1 and word["targets"]),
        key=lambda word: (-len(word["chars"]), word["lvl"], word["w"]),
    )
    for word in ordered:
        sequence = [
            _variant_name(char, lexicon["chars"][char]["default"])
            for char in word["chars"]
        ]
        for target in word["targets"]:
            index = target["i"]
            alt = _variant_name(target["c"], target["code"])
            marked = list(sequence)
            marked[index] = marked[index] + "'"
            rules.append("  sub " + " ".join(marked) + " by " + alt + ";")
            sequence[index] = alt

    plain_rules = []
    for char in chars:
        for code in sorted(variants[char]):
            plain_rules.append(
                f"  sub {_variant_name(char, code)} by {plain_names[char]};"
            )

    return f"""languagesystem DFLT dflt;
languagesystem hani dflt;

lookup POLY {{
{chr(10).join(rules)}
}} POLY;

lookup PLAIN {{
{chr(10).join(plain_rules)}
}} PLAIN;

feature calt {{ lookup POLY; }} calt;
feature ss01 {{ lookup PLAIN; }} ss01;
"""


def _set_cmap(font: TTFont, chars: list[str], lexicon: dict) -> None:
    for char in chars:
        default = lexicon["chars"][char]["default"]
        name = _variant_name(char, default)
        for table in font["cmap"].tables:
            if ord(char) in table.cmap:
                table.cmap[ord(char)] = name


def _save(font: TTFont, ttf_path: Path, woff2_path: Path) -> None:
    font.recalcTimestamp = False
    font.flavor = None
    font.save(ttf_path)
    font.flavor = "woff2"
    font.save(woff2_path)
    font.flavor = None


def build(lexicon_path: Path = DIST / "lexicon.json") -> dict:
    lexicon = json.loads(lexicon_path.read_text(encoding="utf-8"))
    chars = list(lexicon["chars"])
    unicodes = {ord(char) for char in chars}
    unicodes |= {ord(char) for char in LATIN}
    unicodes |= {ord(char) for char in PUNCTUATION}
    unicodes.add(0x3000)

    base = _subset_base(unicodes)
    plain = copy.deepcopy(base)
    cmap = base.getBestCmap()

    variants: dict[str, set[str]] = defaultdict(set)
    for char in chars:
        info = lexicon["chars"][char]
        variants[char].add(info["default"])
        variants[char].update(info["readings"])
    for word in lexicon["words"]:
        for target in word["targets"]:
            variants[target["c"]].add(target["code"])

    advances: dict[str, int] = {}
    for char in chars:
        han_advance = base["hmtx"][cmap[ord(char)]][0]
        widest = max(
            (_code_width(base, cmap, code) for code in variants[char]),
            default=0,
        )
        advances[char] = max(han_advance, math.ceil(widest) + PAD)

    plain_names = {char: cmap[ord(char)] for char in chars}
    for char in chars:
        for code in variants[char]:
            _add_variant(base, cmap, char, code, advances[char])

    _set_cmap(base, chars, lexicon)
    print("DEBUG tables", [(t.platformID, t.platEncID, t.format, len(t.cmap), t.cmap.get(ord("是")), t.cmap.get(ord("学")), t.cmap.get(ord("生"))) for t in base["cmap"].tables])
    features = _feature_text(lexicon, chars, variants, plain_names)
    addOpenTypeFeaturesFromString(base, features)

    _rename(
        base,
        FAMILY,
        "LigZH-Regular",
        "A self-annotating Simplified Chinese font: pinyin, tone digit and "
        "homophone letter under every character.",
    )
    _set_metrics(base, annotated=True)

    _rename(
        plain,
        PLAIN_FAMILY,
        "LigZHPlain-Regular",
        "The plain Noto Sans SC subset used by Lig-ZH for its annotations-off mode.",
    )
    _set_metrics(plain, annotated=False)

    DIST.mkdir(exist_ok=True)
    _save(base, DIST / "LigZH-Regular.ttf", DIST / "LigZH-Regular.woff2")
    from fontTools.ttLib import TTFont as _T
    _r = _T(DIST / "LigZH-Regular.ttf")
    _save(plain, DIST / "LigZHPlain-Regular.ttf", DIST / "LigZHPlain-Regular.woff2")

    css = f"""@font-face {{
  font-family: "Lig-ZH";
  src: url("LigZH-Regular.woff2") format("woff2");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}}

@font-face {{
  font-family: "Lig-ZH Plain";
  src: url("LigZHPlain-Regular.woff2") format("woff2");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}}
"""
    (DIST / "fonts.css").write_text(css, encoding="utf-8")

    return {
        "glyphs": len(base.getGlyphOrder()),
        "variants": sum(len(v) for v in variants.values()),
        "rules": sum(len(w["targets"]) for w in lexicon["words"] if len(w["chars"]) > 1),
        "ttf": (DIST / "LigZH-Regular.ttf").stat().st_size,
        "woff2": (DIST / "LigZH-Regular.woff2").stat().st_size,
        "plain_woff2": (DIST / "LigZHPlain-Regular.woff2").stat().st_size,
        "advance_min": min(advances.values()),
        "advance_max": max(advances.values()),
    }

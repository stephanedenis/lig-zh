# Lig-ZH

**Read Chinese, with its sound.**

Lig-ZH is a **self-annotating Simplified Chinese font**. Every covered character
is replaced by a composite glyph: the character, then a small
**pinyin + tone digit + homophone letter** code below the baseline. The text
stays Chinese — it copies, searches and reads exactly as before.

Two more families annotate the same characters with their **meaning**:
**Lig-ZH FR** writes the French sense above the character, **Lig-ZH EN** the
English one — the pinyin code stays below.

- **Demo:** <https://stephanedenis.github.io/lig-zh/>
- **Browser test:** <https://stephanedenis.github.io/lig-zh/test.html>
- **Source:** <https://github.com/stephanedenis/lig-zh>
- **Family:** <https://stephanedenis.github.io/fonofonts/> — the three Lig fonts
  (fr, en, zh) in one place.

This is the Chinese member of the **Lig** family, after
[Lig-FR](https://github.com/stephanedenis/lig-fr) and
[Lig-EN](https://github.com/stephanedenis/lig-en). The first two fuse Latin
letter sequences; Lig-ZH annotates Han characters with their reading. The idea
is the same: the font changes the rendering, never the text.

---

## The code

A reading is written `pinyin + tone + letter`, for example **`shi4a`**:

| Part | Meaning | Example |
|---|---|---|
| pinyin | the syllable, without its tone mark | `shi` |
| tone | a digit from 1 to 5 (5 = neutral) | `4` |
| letter | the homophone index inside the same pinyin and tone | `a` |

The letter is what disambiguates homophones. Pinyin and tone alone leave
`是`, `事`, `市`, `试` and a dozen others as `shi4`; the letter gives each one a
unique, readable code:

| Character | Code | Character | Code |
|---|---|---|---|
| 是 | `shi4a` | 视 | `shi4e` |
| 事 | `shi4b` | 室 | `shi4f` |
| 市 | `shi4c` | 试 | `shi4g` |

The letters are assigned **by frequency** inside each `(pinyin, tone)` group:
the most frequent character gets `a`, the next `b`, and so on. The table is
then frozen in [`data/codes.tsv`](data/codes.tsv): adding a word appends the
next free letter instead of renumbering the old codes. Beyond 26 homophones the
letter becomes `aa`, `ab`… — the largest group in HSK 1–6 has **19** members
(`shi4`), so the two-letter case is not used yet.

A few details:

- **Neutral tone** is digit `5`: 的 `de5a`, 了 `le5a`, 吗 `ma5a`.
- **`ü` stays visible**: 女 is `nü3a`; the code uses `ü`, not `v`.
- **Erhua** is not a reading: it has no tone and no letter. In 一会儿
  `yī huì r`, the 儿 gets a bare `r`; the 会 keeps `hui4a`.
- **The code is a reading, not a character**: a polyphonic character has one
  code per reading — 长 is `chang2a` and `zhang3a`, 行 is `xing2a` and `hang2a`.

The code belongs to this project. It is not a standard, and it is scoped to the
2 632 characters below; it is meant to be read, copied into flashcards, and
typed in the quiz.

### Tone chart

| Digit | Contour | Example | Note |
|---|---|---|---|
| **1** | high, flat | 妈 `ma1a` mā | |
| **2** | rising | 麻 `ma2a` má | |
| **3** | dipping | 马 `ma3a` mǎ | |
| **4** | falling | 骂 `ma4a` mà | |
| **5** | neutral | 吗 `ma5a` ma | **no contour, unstressed** |

The digit `5` is the **neutral tone** — the syllable is light, without a tone
contour (的 `de5a`, 了 `le5a`, 吗 `ma5a`, 得 `de5c`). The demo and the browser test
both carry this chart; the site also colours the digit in every copied code.

## The font

Each covered character gets an annotated variant built from the Noto Sans SC
glyph and the font's own Latin glyphs, scaled to 22 % and placed under the
baseline. The annotation is drawn by the font, so it follows the font size and
stays crisp.

| File | What | Size |
|---|---|---|
| `dist/LigZH-Regular.woff2` | pinyin code under the character | **0.42 MB** |
| `dist/LigZH-Regular.ttf` | same, TrueType | 0.99 MB |
| `dist/LigZHFR-Regular.woff2` | French meaning above, pinyin below | **0.45 MB** |
| `dist/LigZHFR-Regular.ttf` | same, TrueType | 1.19 MB |
| `dist/LigZHEN-Regular.woff2` | English meaning above, pinyin below | **0.45 MB** |
| `dist/LigZHEN-Regular.ttf` | same, TrueType | 1.17 MB |
| `dist/LigZHPlain-Regular.woff2` | plain Noto Sans SC subset | 0.37 MB |
| `dist/fonts.css` | `@font-face` declarations | — |

The code font has **5 540 glyphs**: 2 632 characters, 2 849 reading variants
and the Latin/punctuation. Each meaning font has 5 605 — the same variants plus
the accented Latin the French glosses need. The advance of a covered character grows
from 1 000 to at most 1 073 units (the longest code is eight characters), so
the layout stays tight. The font's vertical metrics are 1 000 / −450 units:
give the text a line height of **1.7 to 1.9** so the code does not collide with
the next line.

### Usage

```css
@font-face {
  font-family: "Lig-ZH";
  src: url("dist/LigZH-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}

.chinese {
  font-family: "Lig-ZH", "Noto Sans SC", system-ui, sans-serif;
  font-feature-settings: "calt" 1;
  line-height: 1.85;
}
```

The `calt` feature (on by default in the font) is what switches a character to
its word reading: 银行 uses 行 `hang2a`, 音乐 uses 乐 `yue4c`, 便宜 uses 便
`pian2a`, 头发 uses 头 `tou2a` and 发 `fa5a`, 一会儿 uses 儿 `r`.

To hide the codes, use **Lig-ZH Plain** (a separate font, same subset), or turn
on `ss01` in the annotated font:

```css
.chinese.plain {
  font-family: "Lig-ZH Plain", "Noto Sans SC", sans-serif;
  line-height: 1.4;
}

/* or, on the annotated font: */
.chinese.hide-codes {
  font-feature-settings: "ss01" 1, "calt" 0;
}
```

`ss01` maps every annotated variant back to the plain character. The advance
stays the annotated one, so prefer the plain font when you need a compact
layout.

## The meaning

Two families carry the **sense** of the character, above it, in the language of
the learner. The pinyin code stays below: one glyph, three levels.

| Character | Lig-ZH | Lig-ZH FR | Lig-ZH EN |
|---|---|---|---|
| 是 | `shi4a` | **être** | **be** |
| 行 | `xing2a` | **marcher** | **walk** |
| 银 | `yin2a` | **argent** | **silver** |
| 学 | `xue2a` | **étudier** | **learn** |

The sense follows the **reading**, not just the character: 行 is *marcher /
walk* alone, but the `calt` rule for 银行 switches it to *rang / row*. The gloss
is a component of the variant glyph, exactly like the code.

```css
@font-face {
  font-family: "Lig-ZH FR";
  src: url("dist/LigZHFR-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}

.meaning-fr {
  font-family: "Lig-ZH FR", "Noto Sans SC", system-ui, sans-serif;
  font-feature-settings: "calt" 1;
  line-height: 2.1;
}
```

The gloss is drawn at 17 % of the em, above the character; the ascent of the
meaning fonts is 1 180 units (against 1 000), so give the text a line height of
**1.9 to 2.2**. A cell widens only when its gloss is longer than the character:
the median advance stays at 1 000 units, the longest gloss takes 1 422.

The glosses come from **CC-CEDICT** (English) and **CFDICT** (French), one sense
per reading, with the particles and the wrong automatic choices corrected by
hand in `data/glosses-overrides.tsv`. The table is
[`data/glosses.tsv`](data/glosses.tsv); the licences are in
[`NOTICE.md`](NOTICE.md).

## Install on the desktop

`tools/install-user-font.sh` installs the French meaning font in the user
profile and points Chrome at it for Simplified Chinese:

```bash
make build
make user-font
```

The script copies `dist/LigZHFR-Regular.ttf` to `~/.local/share/fonts` under
the family name **LigZH FR** — without the hyphen, because fontconfig and
Chrome read a hyphen in a family name as a style separator, and a hyphenated
name then matches nothing when asked for as a system font. It adds a fontconfig
rule so Chinese patterns prefer it, aliases the families Chinese sites ask for
— `PingFang SC`, `Microsoft YaHei`, `Noto Sans SC`, `Hiragino Sans GB`,
`Source Han Sans SC`, `SimHei`… — with the original family kept behind for the
characters outside the 2 632 covered ones, runs `fc-cache`, and sets Chrome's
per-script font for Chinese (Simplified) to `LigZH FR`. Chrome must be closed
for that last step: the script says so and skips it otherwise. Chrome's own
font settings only expose the four generic families, not the per-script ones,
so the script writes `webkit.webprefs.fonts.*.Hans` directly.

Characters outside the 2 632 covered ones fall back to the system CJK font, so
the page keeps working; the annotation simply stops at the edge of the HSK set.
To undo, delete the `Hans` entries under `webkit.webprefs.fonts` in Chrome's
`Preferences` (Chrome closed), or simply delete
`~/.local/share/fonts/LigZHFR-Regular.ttf` and
`~/.config/fontconfig/conf.d/60-lig-zh-fr.conf`; Chrome then falls back to the
system CJK font.

## Polyphony

A font cannot parse Chinese. It knows the words it was taught. Lig-ZH carries
the **5 000 HSK 1–6 words**: for each word whose reading differs from the
character's default, the build emits a contextual `calt` rule. There are **382
substitutions** across **368 words**.

- 银行 *yín háng* — bank, vs 行走 *xíng zǒu* — to walk
- 音乐 *yīn yuè* — music, vs 快乐 *kuài lè* — happy
- 便宜 *pián yi* — cheap, vs 方便 *fāng biàn* — convenient
- 头发 *tóu fa* — hair, vs 发现 *fā xiàn* — to discover
- 还是 *hái shi* — still, vs 还书 *huán shū* — to return a book (the second is
  outside the HSK list; see **Limits**)

Outside the 5 000 words, a polyphonic character shows its **default reading**,
chosen as the most frequent reading in the lexicon. That default is why the
font is an aid, not an oracle: 行 alone is *xíng*; 银行 is *háng* because the
word is known.

## Coverage

| | |
|---|---|
| Words | 5 000 (HSK 1–6, 2010 list) |
| Characters | 2 632 simplified characters |
| Reading codes | 2 848 |
| Homophone groups | 1 133 |
| Largest group | 19 (`shi4`) |
| Polyphony words | 368 |
| Polyphony substitutions | 382 |
| Erhua suffixes | 9 |
| Annotated glyphs | 5 540 (code) · 5 605 (meaning) |

The font covers the characters of the HSK 1–6 vocabulary. A character outside
that set falls back to the system font, with no pinyin; the demo's paste box
reports how many characters of your text are known. The annotated file is
2 849 variants of 2 632 characters, not a general-purpose 20 000-character CJK
font.

## Build

Requirements: Python ≥ 3.10, and a browser for the demo. The font source
(`assets/NotoSansSC-VF.ttf`, 17 MB) is committed so the build needs no network.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

make build       # data/codes.tsv + dist/lexicon.json + the two fonts
make test        # pytest (data, codes, lexicon, font shaping, site)
make site        # python -m http.server 8000
```

`make build` runs:

1. `tools/build_data.py` — loads the HSK lists, computes the reading weights,
   assigns or extends the codes, writes [`data/codes.tsv`](data/codes.tsv) and
   [`dist/lexicon.json`](dist/lexicon.json).
2. `tools/build_font.py` — subsets Noto Sans SC, builds the annotated
   composites, compiles the `calt` and `ss01` lookups, renames the family and
   writes the TTF/WOFF2 pairs and `dist/fonts.css`.

The code table is frozen: a rebuild reuses the letters already in
`data/codes.tsv` and only appends new ones. Delete the file to reassign
everything (this changes the codes). The font timestamps are fixed, so the
build is reproducible.

### Structure

```
assets/                    Noto Sans SC variable font + OFL
data/hsk/                  HSK 1–6 word lists (JSON)
data/codes.tsv             the frozen reading codes
data/glosses.tsv           French and English senses, one per reading
data/glosses-overrides.tsv hand-written corrections for particles
data/lessons.json          ten short lessons (Chinese + English)
src/ligzh/                 syllables, data, codes, lexicon, font builder
tools/                     build_data.py, build_glosses.py, build_font.py
tests/                     pytest suite
dist/                      LigZH*, LigZHFR*, LigZHEN* — TTF, WOFF2, fonts.css, lexicon.json
web/                       app.js, style.css
index.html                 the demo
test.html                  the browser test
```

## Data and licenses

- **Words and pinyin**: [clem109/hsk-vocabulary](https://github.com/clem109/hsk-vocabulary),
  itself from [gigacool/hanyu-shuiping-kaoshi](https://github.com/gigacool/hanyu-shuiping-kaoshi).
  The list is used as data; the French translations of an earlier prototype
  were removed — this repository is Chinese + English only.
- **Frequency ordering**: [wordfreq](https://github.com/rspeer/wordfreq)
  (Apache 2.0), used to order homophones and choose default readings. The
  frequencies themselves are not redistributed.
- **Typeface**: [Noto Sans SC](https://fonts.google.com/noto/specimen/Noto+Sans+SC),
  Copyright 2014–2021 Adobe, under the SIL Open Font License 1.1. The
  `Lig-ZH`/`Lig-ZH Plain` names are derivatives; the OFL notice is kept in
  `assets/OFL-NotoSansSC.txt` and in the font's name table.
- **Tooling**: [fontTools](https://github.com/fonttools/fonttools) (MIT) and
  [HarfBuzz](https://harfbuzz.github.io/) (MIT) for the build and the tests.
- **The code**: MIT — see [`LICENSE`](LICENSE).
- **The data** (codes, lexicon, lessons): CC BY-SA 4.0 — see
  [`NOTICE.md`](NOTICE.md).
- **The glosses**: [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict)
  (CC BY-SA 4.0) for the English senses,
  [CFDICT](https://chine.in/mandarin/dictionnaire/CFDICT/) in its translated
  edition (CC BY-SA 3.0 / 4.0) for the French ones. The extracted table
  `data/glosses.tsv` is CC BY-SA 4.0.
- **The font files**: SIL OFL 1.1 — see [`OFL.txt`](OFL.txt).

## Limits

- **HSK only.** Characters outside the 2 632-character set get no code. This is
  a learner's font, not a newspaper font.
- **The words are the limit.** A polyphonic character inside a word that is not
  in the 5 000 HSK words uses its default reading. 还书 is a good example: 还书
  is not in the list, so 还 shows `hai2a` (the default) instead of `huan2a`.
  Add the word to the lexicon and the rule follows.
- **No word segmentation.** The `calt` rules match character sequences, not
  words. A short word's rule can in principle match inside a longer sequence;
  the build orders longer words first and the HSK list is small, but this is a
  heuristic, not a parser.
- **The annotations are not text.** Copying the Chinese gives the characters,
  not the codes. Use the Table tab to copy a code.
- **Small pinyin.** The code is drawn at 22 % of the em. At 16 px it is tiny;
  the font is meant for reading at 32 px and above, or with the size slider.
- **One sense, not all senses.** A character has many meanings; the meaning
  fonts show the first dictionary sense of its reading. 花 is *fleur / flower*,
  not *dépenser / spend*. The gloss is an aid to reading, not a translation of
  the text — and it is drawn from the dictionary, not from the sentence.
- **Monochrome.** The tone digit is not coloured in the font. The demo's code
  table colours the digits in the UI; the font itself is one ink.
- **Simplified only.** No traditional characters, no Cantonese, no ruby.

## Roadmap

- A larger character set (the 3 000–7 000 most frequent characters) with the
  same code table.
- More HSK words, and a mode that adds words without shifting existing codes
  (the frozen table already supports it).
- `COLR`/`CPAL` tone colours, if browsers and apps make them practical.
- Traditional characters (`lig-zh-hant`?).
- A small reader with audio and spaced repetition, built on `dist/lexicon.json`.

## Credits

The Lig family: [Lig-FR](https://github.com/stephanedenis/lig-fr) for French,
[Lig-EN](https://github.com/stephanedenis/lig-en) for English, Lig-ZH for
Chinese. The idea — the text stays, the font explains — is the same in all
three; the script is not.

The font is a derivative of Noto Sans SC. The HSK lists come from the sources
above. The code is MIT; the data is CC BY-SA 4.0; the fonts are OFL 1.1.

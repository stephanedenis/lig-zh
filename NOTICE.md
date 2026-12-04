# Notice and sources

Lig-ZH is built from data and tools that are not all under the same licence.

## The font

`dist/LigZH-Regular.ttf`, `dist/LigZH-Regular.woff2`,
`dist/LigZHPlain-Regular.ttf` and `dist/LigZHPlain-Regular.woff2` are
derivatives of **Noto Sans SC**, Copyright 2014–2021 Adobe
(<http://www.adobe.com/>), with Reserved Font Name 'Source', under the
**SIL Open Font License, Version 1.1**. The licence is reproduced in
[`OFL.txt`](OFL.txt) and in `assets/OFL-NotoSansSC.txt`; it is also embedded in
the fonts' name table (name IDs 0, 13 and 14). The derivative names
`Lig-ZH` and `Lig-ZH Plain` are not the Noto/Source names.

The `LigZH` glyphs are composites: the original Noto Sans SC character plus the
font's own Latin glyphs scaled to 22 % and placed under the baseline. The
`calt`/`ss01` lookups and the annotated glyphs are modifications by Stéphane
Denis, released under the same OFL 1.1.

## The data

The word lists in `data/hsk/` come from
[clem109/hsk-vocabulary](https://github.com/clem109/hsk-vocabulary), itself from
[gigacool/hanyu-shuiping-kaoshi](https://github.com/gigacool/hanyu-shuiping-kaoshi).
They are the HSK 1–6 (2010) vocabulary, with English glosses and pinyin.

The **reading weights** used to order homophones and choose default readings
come from [wordfreq](https://github.com/rspeer/wordfreq) (Apache 2.0). The
frequencies themselves are not redistributed; only the resulting letters and
default choices are.

The generated data — `data/codes.tsv`, `data/lessons.json`,
`dist/lexicon.json` and the `calt` rules — is released under
**CC BY-SA 4.0**. The word lists keep their own terms; the English glosses are
from the HSK source.

No French material is included in this repository: the Chinese font is a
separate member of the Lig family (see `lig-fr` and `lig-en` for the Latin
fonts).

## The code

`src/`, `tools/`, `tests/`, `web/` and the HTML pages are **MIT**; see
[`LICENSE`](LICENSE).

## Tools

- [fontTools](https://github.com/fonttools/fonttools) — MIT
- [HarfBuzz](https://harfbuzz.github.io/) — MIT
- [wordfreq](https://github.com/rspeer/wordfreq) — Apache 2.0
- [Noto Sans SC](https://fonts.google.com/noto/specimen/Noto+Sans+SC) — SIL OFL 1.1

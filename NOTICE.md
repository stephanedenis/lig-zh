# Notice and sources

Lig-ZH is built from data and tools that are not all under the same licence.

## The font

`dist/LigZH-Regular.ttf`, `dist/LigZH-Regular.woff2`,
`dist/LigZHFR-Regular.ttf`, `dist/LigZHFR-Regular.woff2`,
`dist/LigZHEN-Regular.ttf`, `dist/LigZHEN-Regular.woff2`,
`dist/LigZHPlain-Regular.ttf` and `dist/LigZHPlain-Regular.woff2` are
derivatives of **Noto Sans SC**, Copyright 2014–2021 Adobe
(<http://www.adobe.com/>), with Reserved Font Name 'Source', under the
**SIL Open Font License, Version 1.1**. The licence is reproduced in
[`OFL.txt`](OFL.txt) and in `assets/OFL-NotoSansSC.txt`; it is also embedded in
the fonts' name table (name IDs 0, 13 and 14). The derivative names
`Lig-ZH`, `Lig-ZH FR`, `Lig-ZH EN` and `Lig-ZH Plain` are not the Noto/Source
names.

The `LigZH` glyphs are composites: the original Noto Sans SC character plus the
font's own Latin glyphs scaled to 22 % and placed under the baseline. In the
meaning fonts, a second run of Latin glyphs, scaled to 17 %, sits above the
character and carries the French or English sense. The `calt`/`ss01` lookups
and the annotated glyphs are modifications by Stéphane Denis, released under
the same OFL 1.1.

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

The **glosses** of the meaning fonts come from two community dictionaries,
both under **CC BY-SA**:

- [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) — the
  Chinese–English dictionary, CC BY-SA 4.0. The English glosses are its first
  sense for each reading of a covered character.
- [CFDICT](https://chine.in/mandarin/dictionnaire/CFDICT/) in its translated
  edition ([french-cedict](https://github.com/MityaPolianskii/french-cedict)) —
  CC BY-SA 3.0 for the original dictionary, CC BY-SA 4.0 for the adaptation.
  The French glosses are its first sense for each reading.

`data/glosses.tsv` is the extracted table (character, reading, French, English);
`data/glosses-overrides.tsv` holds the hand-written corrections for particles
and for the entries where the automatic choice was wrong. Both are
**CC BY-SA 4.0**, as is the rest of the generated data.

The Chinese font is a separate member of the Lig family (see `lig-fr` and
`lig-en` for the Latin fonts); the glosses are the only French and English
material in this repository.

## The code

`src/`, `tools/`, `tests/`, `web/` and the HTML pages are **MIT**; see
[`LICENSE`](LICENSE).

## Tools

- [fontTools](https://github.com/fonttools/fonttools) — MIT
- [HarfBuzz](https://harfbuzz.github.io/) — MIT
- [wordfreq](https://github.com/rspeer/wordfreq) — Apache 2.0
- [Noto Sans SC](https://fonts.google.com/noto/specimen/Noto+Sans+SC) — SIL OFL 1.1

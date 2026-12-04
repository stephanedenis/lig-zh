"""Build the JSON lexicon used by the font and the demo."""

from __future__ import annotations

from collections import defaultdict

from .codes import CodeTable
from .data import Word

SCHEME = "pinyin + tone digit (1-5) + homophone letter"
VERSION = "0.1.0"


def _word_json(word: Word, table: CodeTable) -> dict:
    codes: list[str] = []
    targets: list[dict] = []
    for index, (char, syllable) in enumerate(zip(word.chars, word.syllables)):
        default = table.defaults[char].code
        if syllable.suffix:
            code = "r"
        else:
            code = table.readings[(char, syllable.base, syllable.tone)].code
        codes.append(code)
        if code != default:
            targets.append(
                {
                    "i": index,
                    "c": char,
                    "code": code,
                    "default": default,
                }
            )
    translations = [item for item in word.translations if item]
    return {
        "k": word.key,
        "w": word.hanzi,
        "py": word.pinyin,
        "lvl": word.level,
        "codes": codes,
        "chars": list(word.chars),
        "en": translations[:2],
        "targets": targets,
        "weight": round(word.weight, 3),
    }


def build_lexicon(
    words: list[Word], table: CodeTable, lessons: list[dict]
) -> dict:
    char_words: dict[str, list[str]] = defaultdict(list)
    for word in words:
        for char in word.chars:
            if len(char_words[char]) < 12:
                char_words[char].append(word.key)

    chars: dict[str, dict] = {}
    by_char: dict[str, list] = defaultdict(list)
    for reading in table.readings.values():
        by_char[reading.char].append(reading)
    for char, readings in by_char.items():
        readings.sort(key=lambda r: (not r.default, r.code))
        chars[char] = {
            "default": table.defaults[char].code,
            "readings": [r.code for r in readings],
            "words": char_words.get(char, []),
            "lvl": min(r.level for r in readings),
            "w": round(table.total[char], 3),
        }

    words_json = [_word_json(word, table) for word in words]

    rules = [
        word
        for word in words_json
        if len(word["chars"]) > 1 and word["targets"]
    ]

    return {
        "meta": {
            "version": VERSION,
            "scheme": SCHEME,
            "font": "Lig-ZH",
            "coverage": "HSK 1-6",
            "sources": [
                "HSK 1-6 vocabulary (clem109/hsk-vocabulary, from gigacool/hanyu-shuiping-kaoshi)",
                "wordfreq (Apache 2.0) for frequency ordering",
                "Noto Sans SC (SIL OFL 1.1) as the base typeface",
            ],
            "license": "font OFL 1.1 / code MIT / data CC BY-SA 4.0",
        },
        "stats": {
            "words": len(words_json),
            "chars": len(chars),
            "readings": len(table.readings),
            "codes": len(table.readings),
            "targets": sum(len(w["targets"]) for w in words_json),
            "rules": len(rules),
            "substitutions": sum(
                len(w["targets"]) for w in words_json if len(w["chars"]) > 1
            ),
            "erhua": sum(
                1
                for w in words_json
                for c in w["codes"]
                if c == "r"
            ),
        },
        "table": table.stats(),
        "codes": [
            {
                "c": r.char,
                "b": r.base,
                "t": r.tone,
                "l": r.letter,
                "code": r.code,
                "w": round(r.weight, 3),
                "lvl": r.level,
                "d": 1 if r.default else 0,
            }
            for r in sorted(
                table.readings.values(), key=lambda r: (r.char, r.base, r.tone)
            )
        ],
        "chars": chars,
        "words": words_json,
        "lessons": lessons,
    }

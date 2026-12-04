"""Load the HSK 1-6 list and compute word weights."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from wordfreq import zipf_frequency

from .syllables import Syllable, parse_pinyin

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
HSK_DIR = DATA / "hsk"


@dataclass(frozen=True, slots=True)
class Word:
    level: int
    order: int
    hanzi: str
    pinyin: str
    syllables: tuple[Syllable, ...]
    translations: tuple[str, ...]
    weight: float

    @property
    def key(self) -> str:
        return f"{self.hanzi}|{self.pinyin}"

    @property
    def chars(self) -> tuple[str, ...]:
        return tuple(self.hanzi)


def _word_weight(hanzi: str, level: int) -> float:
    """Word weight: wordfreq, with the HSK level as a fallback."""
    try:
        freq = float(zipf_frequency(hanzi, "zh"))
    except Exception:
        freq = 0.0
    if freq <= 0.0:
        return max(0.1, 7.0 - level)
    return freq


def load_words() -> list[Word]:
    """Load the 5 000 HSK 1-6 words, in source order."""
    words: list[Word] = []
    order = 0
    for level in range(1, 7):
        path = HSK_DIR / f"hsk{level}.json"
        if not path.exists():
            raise FileNotFoundError(path)
        for entry in json.loads(path.read_text(encoding="utf-8")):
            hanzi = entry["hanzi"].strip()
            pinyin = entry["pinyin"].strip().lower()
            order += 1
            syllables = parse_pinyin(pinyin, len(hanzi))
            translations = tuple(
                item.strip() for item in entry.get("translations", []) if item.strip()
            )
            words.append(
                Word(
                    level=level,
                    order=order,
                    hanzi=hanzi,
                    pinyin=pinyin,
                    syllables=syllables,
                    translations=translations,
                    weight=_word_weight(hanzi, level),
                )
            )
    return words


def characters(words: list[Word]) -> list[str]:
    """Unique characters, in order of first appearance."""
    seen: dict[str, None] = {}
    for word in words:
        for char in word.chars:
            seen.setdefault(char, None)
    return list(seen)

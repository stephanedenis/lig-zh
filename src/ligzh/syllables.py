"""Pinyin syllables and 字音 codes.

A reading code is ``pinyin + tone + letter`` -- ``shi4a``. The pinyin is the
syllable without its tone mark, the tone is a digit from 1 to 5 (5 = neutral),
and the letter is the homophone index inside the ``(pinyin, tone)`` group.

The ``r`` suffix of erhua (``一会儿`` -> ``yī huì r``) is not a reading: it has
no tone and no letter. The font draws it as a bare ``r`` under 儿.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

#: Accented vowels -> (base, tone). 1..4 are carried by the vowel; no mark
#: means the neutral tone (5).
_TONE_MARKS: dict[str, tuple[str, int]] = {
    "ā": ("a", 1), "á": ("a", 2), "ǎ": ("a", 3), "à": ("a", 4),
    "ē": ("e", 1), "é": ("e", 2), "ě": ("e", 3), "è": ("e", 4),
    "ī": ("i", 1), "í": ("i", 2), "ǐ": ("i", 3), "ì": ("i", 4),
    "ō": ("o", 1), "ó": ("o", 2), "ǒ": ("o", 3), "ò": ("o", 4),
    "ū": ("u", 1), "ú": ("u", 2), "ǔ": ("u", 3), "ù": ("u", 4),
    "ǖ": ("ü", 1), "ǘ": ("ü", 2), "ǚ": ("ü", 3), "ǜ": ("ü", 4),
    "ń": ("n", 2), "ň": ("n", 3), "ǹ": ("n", 4),
    "ế": ("ê", 2), "ề": ("ê", 4), "ê": ("ê", 5),
}

_ALPHABET = set("abcdefghijklmnopqrstuvwxyzüê")
_BASE_RE = re.compile(r"^[a-züê]+$")


@dataclass(frozen=True, slots=True)
class Syllable:
    """One syllable of an HSK word, as the source list spells it."""

    raw: str
    base: str
    tone: int  # 1..5, or 0 for the erhua r suffix
    suffix: bool = False

    @property
    def key(self) -> tuple[str, int]:
        return (self.base, self.tone)

    @property
    def label(self) -> str:
        """Plain syllable with its digit, no letter: ``shi4``."""
        return "r" if self.suffix else f"{self.base}{self.tone}"


def parse_syllable(raw: str) -> Syllable:
    """Parse one pinyin syllable from the HSK list.

    >>> parse_syllable("shì").label
    'shi4'
    >>> parse_syllable("r").suffix
    True
    """
    s = raw.strip().lower().replace("u:", "ü").replace("v", "ü")
    if not s:
        raise ValueError("empty syllable")
    if s == "r":
        return Syllable(raw=raw, base="r", tone=0, suffix=True)
    tone = 5
    base: list[str] = []
    for char in s:
        if char in _TONE_MARKS:
            b, t = _TONE_MARKS[char]
            base.append(b)
            tone = t
        elif char in _ALPHABET:
            base.append(char)
        elif char in "'-·":
            continue
        else:
            raise ValueError(f"unexpected character {char!r} in syllable {raw!r}")
    b = "".join(base)
    if not _BASE_RE.match(b):
        raise ValueError(f"invalid syllable {raw!r} -> base {b!r}")
    return Syllable(raw=raw, base=b, tone=tone)


def parse_pinyin(pinyin: str, n_chars: int) -> tuple[Syllable, ...]:
    """Split an HSK word pinyin and check there is one syllable per character."""
    parts = pinyin.split()
    if len(parts) != n_chars:
        raise ValueError(
            f"{pinyin!r}: {len(parts)} syllables for {n_chars} characters"
        )
    return tuple(parse_syllable(part) for part in parts)


def letter_for(index: int) -> str:
    """Homophone letter: a, b, ..., z, aa, ab, ...

    >>> [letter_for(i) for i in (0, 25, 26, 27)]
    ['a', 'z', 'aa', 'ab']
    """
    if index < 0:
        raise ValueError("negative index")
    letters: list[str] = []
    while True:
        letters.append(chr(ord("a") + index % 26))
        index = index // 26 - 1
        if index < 0:
            break
    return "".join(reversed(letters))


def letter_index(letter: str) -> int:
    """Inverse of :func:`letter_for`."""
    if not letter or not letter.isalpha() or not letter.islower():
        raise ValueError(f"invalid letter {letter!r}")
    index = 0
    for char in letter:
        index = index * 26 + (ord(char) - ord("a") + 1)
    return index - 1


def make_code(base: str, tone: int, letter: str) -> str:
    """Assemble a 字音 code, e.g. ``shi4a``.

    >>> make_code("shi", 4, "a")
    'shi4a'
    """
    if not 1 <= tone <= 5:
        raise ValueError(f"tone outside 1..5: {tone}")
    if not letter or not letter.isalpha() or not letter.islower():
        raise ValueError(f"invalid letter: {letter!r}")
    return f"{base}{tone}{letter}"


def code_slug(code: str) -> str:
    """ASCII form of a code, for a glyph name: ``nü3a`` -> ``nv3a``."""
    return code.replace("ü", "v").replace("ê", "e")

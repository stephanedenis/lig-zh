"""The pinyin parser and the code scheme."""

from __future__ import annotations

import pytest

from ligzh.syllables import (
    code_slug,
    letter_for,
    letter_index,
    make_code,
    parse_pinyin,
    parse_syllable,
)


def test_tone_marks():
    assert parse_syllable("shì").label == "shi4"
    assert parse_syllable("mā").label == "ma1"
    assert parse_syllable("má").label == "ma2"
    assert parse_syllable("mǎ").label == "ma3"
    assert parse_syllable("mà").label == "ma4"


def test_neutral_tone_is_five():
    assert parse_syllable("ma").label == "ma5"
    assert parse_syllable("de").label == "de5"


def test_umlaut_and_v():
    assert parse_syllable("nǚ").label == "nü3"
    assert parse_syllable("nv").label == "nü5"
    assert parse_syllable("lǜ").label == "lü4"


def test_erhua_suffix():
    suffix = parse_syllable("r")
    assert suffix.suffix
    assert suffix.tone == 0
    assert suffix.label == "r"
    assert parse_syllable("ér").label == "er2"


def test_parse_pinyin_counts():
    syllables = parse_pinyin("nǚ ér", 2)
    assert [syllable.label for syllable in syllables] == ["nü3", "er2"]
    with pytest.raises(ValueError):
        parse_pinyin("nǚ ér", 3)


def test_letters():
    assert [letter_for(i) for i in (0, 25, 26, 27)] == ["a", "z", "aa", "ab"]
    assert [letter_index(letter) for letter in ("a", "z", "aa", "ab")] == [0, 25, 26, 27]


def test_codes():
    assert make_code("shi", 4, "a") == "shi4a"
    assert code_slug("nü3a") == "nv3a"
    with pytest.raises(ValueError):
        make_code("shi", 6, "a")

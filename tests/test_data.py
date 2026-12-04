"""The HSK 1-6 input: 5 000 words, 2 632 characters, no pinyin mismatch."""

from __future__ import annotations

from collections import Counter

from ligzh.data import characters, load_words


def test_counts(words):
    assert len(words) == 5000
    assert len(characters(words)) == 2632


def test_levels(words):
    counts = Counter(word.level for word in words)
    assert dict(counts) == {1: 150, 2: 150, 3: 299, 4: 601, 5: 1300, 6: 2500}


def test_every_word_has_one_syllable_per_character(words):
    for word in words:
        assert len(word.syllables) == len(word.hanzi), word.key
        assert all("\u3400" <= char <= "\u9fff" for char in word.hanzi)


def test_weights_are_positive(words):
    assert all(word.weight > 0 for word in words)


def test_some_polyphony(words):
    readings = set()
    for word in words:
        for char, syllable in zip(word.chars, word.syllables):
            if not syllable.suffix:
                readings.add((char, syllable.base, syllable.tone))
    by_char = {}
    for char, base, tone in readings:
        by_char.setdefault(char, set()).add((base, tone))
    assert len(by_char["长"]) == 2
    assert len(by_char["行"]) == 2
    assert len(by_char["乐"]) == 2
    assert len(by_char["得"]) == 3
    assert len(by_char["着"]) == 3

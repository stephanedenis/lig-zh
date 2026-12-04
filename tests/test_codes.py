"""The frozen code table: unique letters, stable rebuilds, sane defaults."""

from __future__ import annotations

import re

from ligzh.codes import build_table

CODE_RE = re.compile(r"^[a-züê]+[1-5][a-z]+$")


def test_counts(table):
    assert len(table.readings) == 2848
    assert len(table.defaults) == 2632


def test_codes_are_well_formed(table):
    for reading in table.readings.values():
        assert CODE_RE.match(reading.code), reading.code
        assert reading.letter
        assert reading.base
        assert 1 <= reading.tone <= 5


def test_one_default_per_character(table):
    for char, reading in table.defaults.items():
        assert reading.default
        assert reading.char == char


def test_letters_are_unique_inside_a_group(table):
    groups = {}
    for reading in table.readings.values():
        group = (reading.base, reading.tone)
        groups.setdefault(group, []).append(reading.letter)
    for group, letters in groups.items():
        assert len(letters) == len(set(letters)), group


def test_examples(table):
    assert table.readings[("是", "shi", 4)].code == "shi4a"
    assert table.readings[("事", "shi", 4)].code == "shi4b"
    assert table.readings[("试", "shi", 4)].code == "shi4g"
    assert table.readings[("长", "chang", 2)].code == "chang2a"
    assert table.readings[("长", "zhang", 3)].code == "zhang3a"
    assert table.readings[("行", "xing", 2)].code == "xing2a"
    assert table.readings[("行", "hang", 2)].code == "hang2a"
    assert table.readings[("乐", "le", 4)].code == "le4a"
    assert table.readings[("乐", "yue", 4)].code == "yue4c"
    assert table.readings[("得", "de", 5)].code == "de5c"
    assert table.readings[("还", "hai", 2)].code == "hai2a"
    assert table.readings[("着", "zhe", 5)].code == "zhe5a"
    assert table.readings[("爸", "ba", 4)].code == "ba4a"
    assert table.readings[("女", "nü", 3)].code == "nü3a"


def test_defaults(table):
    assert table.defaults["长"].code == "chang2a"
    assert table.defaults["行"].code == "xing2a"
    assert table.defaults["乐"].code == "le4a"
    assert table.defaults["得"].code == "de5c"
    assert table.defaults["还"].code == "hai2a"
    assert table.defaults["着"].code == "zhe5a"
    assert table.defaults["爸"].code == "ba4a"


def test_largest_group(table):
    groups = {}
    for reading in table.readings.values():
        groups.setdefault((reading.base, reading.tone), []).append(reading)
    largest = max(groups.values(), key=len)
    assert len(largest) == 19
    assert largest[0].base == "shi" and largest[0].tone == 4


def test_frozen_rebuild_is_stable(words, table, root):
    before = {key: reading.letter for key, reading in table.readings.items()}
    again = build_table(words, root / "data" / "codes.tsv")
    after = {key: reading.letter for key, reading in again.readings.items()}
    assert before == after
    assert len(again.readings) == len(table.readings)

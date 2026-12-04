"""The JSON lexicon: the codes, the words, the lessons, no French content."""

from __future__ import annotations

import json

from ligzh.data import load_words
from ligzh.lexicon import build_lexicon


def find_word(lexicon, hanzi, pinyin=None):
    for word in lexicon["words"]:
        if word["w"] != hanzi:
            continue
        if pinyin is None or word["py"] == pinyin:
            return word
    raise AssertionError(f"word not found: {hanzi} {pinyin}")


def test_stats(lexicon):
    stats = lexicon["stats"]
    assert stats["words"] == 5000
    assert stats["chars"] == 2632
    assert stats["readings"] == 2848
    assert stats["substitutions"] == 382
    assert stats["rules"] == 368
    assert stats["erhua"] == 9
    assert lexicon["table"]["largest_group"] == 19


def test_meta(lexicon):
    assert lexicon["meta"]["font"] == "Lig-ZH"
    assert "pinyin" in lexicon["meta"]["scheme"]
    assert any("HSK" in source for source in lexicon["meta"]["sources"])
    assert "OFL" in lexicon["meta"]["license"]


def test_lesson_words(lexicon):
    assert len(lexicon["lessons"]) == 10
    for lesson in lexicon["lessons"]:
        assert lesson["id"]
        assert lesson["title"]
        assert 1 <= lesson["level"] <= 6
        assert lesson["lines"]
        for line in lesson["lines"]:
            assert line["zh"]
            assert line["en"]
            assert "fr" not in line


def test_lessons_are_covered(lexicon):
    chars = lexicon["chars"]
    for lesson in lexicon["lessons"]:
        for line in lesson["lines"]:
            for char in line["zh"]:
                if "\u3400" <= char <= "\u9fff":
                    assert char in chars, (lesson["id"], char)


def test_words_have_codes(lexicon):
    for word in lexicon["words"]:
        assert word["w"]
        assert word["py"]
        assert len(word["codes"]) == len(word["chars"])
        assert all(code == "r" or code for code in word["codes"])
        assert "fr" not in word


def test_polyphonic_words(lexicon):
    student = find_word(lexicon, "学生")
    assert student["codes"] == ["xue2a", "sheng5a"]
    assert student["targets"][0]["code"] == "sheng5a"

    bank = find_word(lexicon, "银行")
    assert bank["codes"] == ["yin2a", "hang2a"]

    music = find_word(lexicon, "音乐")
    assert music["codes"] == ["yin1b", "yue4c"]

    cheap = find_word(lexicon, "便宜")
    assert cheap["codes"] == ["pian2a", "yi5b"]

    hair = find_word(lexicon, "头发")
    assert hair["codes"] == ["tou2a", "fa5a"]
    assert len(hair["targets"]) == 2

    father = find_word(lexicon, "爸爸")
    assert father["codes"] == ["ba4a", "ba5c"]
    assert father["targets"][0]["i"] == 1

    still = find_word(lexicon, "还是")
    assert still["codes"] == ["hai2a", "shi5a"]

    anxious = find_word(lexicon, "着急")
    assert anxious["codes"] == ["zhao2a", "ji2f"]

    erhua = find_word(lexicon, "一会儿")
    assert erhua["codes"] == ["yi1a", "hui4a", "r"]
    assert erhua["targets"][0]["code"] == "r"


def test_characters(lexicon):
    chars = lexicon["chars"]
    assert chars["是"]["default"] == "shi4a"
    assert chars["事"]["default"] == "shi4b"
    assert chars["试"]["default"] == "shi4g"
    assert chars["长"]["readings"] == ["chang2a", "zhang3a"]
    assert chars["行"]["readings"] == ["xing2a", "hang2a"]
    assert chars["乐"]["readings"] == ["le4a", "yue4c"]
    assert chars["得"]["readings"] == ["de5c", "de2a", "dei3a"]
    assert chars["还"]["readings"] == ["hai2a", "huan2a"]
    assert chars["着"]["readings"] == ["zhe5a", "zhao2a", "zhuo2a"]
    assert chars["女"]["default"] == "nü3a"
    assert chars["儿"]["default"].startswith("er2")


def test_no_french_in_lexicon(lexicon):
    blob = json.dumps(lexicon, ensure_ascii=False)
    assert '"fr"' not in blob
    assert "traductions" not in blob


def test_lessons_source_has_no_french(root):
    data = json.loads((root / "data" / "lessons.json").read_text(encoding="utf-8"))
    for lesson in data:
        for line in lesson["lines"]:
            assert "fr" not in line

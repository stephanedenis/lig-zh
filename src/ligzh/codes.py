"""Assign and freeze the homophone letters.

The letter is the disambiguator: two characters with the same pinyin and tone
get different letters (``shi4a`` = 是, ``shi4b`` = 事). Letters are assigned by
frequency inside the ``(pinyin, tone)`` group -- the most frequent character
gets ``a`` -- then frozen in ``data/codes.tsv``. Adding a new word appends the
next free letter to each group instead of renumbering the old ones.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from wordfreq import zipf_frequency

from .data import Word
from .syllables import letter_for, letter_index, make_code

DEFAULT_READINGS = {
    "还": ("hai", 2),
    "得": ("de", 5),
    "着": ("zhe", 5),
    "长": ("chang", 2),
    "行": ("xing", 2),
    "乐": ("le", 4),
    "地": ("di", 4),
    "的": ("de", 5),
    "了": ("le", 5),
    "都": ("dou", 1),
    "为": ("wei", 4),
    "和": ("he", 2),
    "大": ("da", 4),
    "会": ("hui", 4),
    "几": ("ji", 3),
    "少": ("shao", 3),
    "好": ("hao", 3),
    "中": ("zhong", 1),
    "重": ("zhong", 4),
    "种": ("zhong", 3),
    "发": ("fa", 1),
    "分": ("fen", 1),
    "干": ("gan", 1),
    "空": ("kong", 1),
    "数": ("shu", 4),
    "相": ("xiang", 1),
    "兴": ("xing", 1),
    "应": ("ying", 1),
    "要": ("yao", 4),
    "只": ("zhi", 3),
    "处": ("chu", 4),
    "当": ("dang", 1),
    "倒": ("dao", 3),
    "度": ("du", 4),
    "更": ("geng", 4),
    "号": ("hao", 4),
    "假": ("jia", 3),
    "间": ("jian", 1),
    "将": ("jiang", 1),
    "降": ("jiang", 4),
    "教": ("jiao", 4),
    "结": ("jie", 2),
    "解": ("jie", 3),
    "看": ("kan", 4),
    "累": ("lei", 4),
    "量": ("liang", 4),
    "没": ("mei", 2),
    "难": ("nan", 2),
    "便": ("bian", 4),
    "片": ("pian", 4),
    "强": ("qiang", 2),
    "曲": ("qu", 1),
    "任": ("ren", 4),
    "散": ("san", 4),
    "色": ("se", 4),
    "舍": ("she", 3),
    "省": ("sheng", 3),
    "似": ("si", 4),
    "台": ("tai", 2),
    "提": ("ti", 2),
    "挑": ("tiao", 1),
    "调": ("tiao", 2),
    "同": ("tong", 2),
    "系": ("xi", 4),
    "吓": ("xia", 4),
    "鲜": ("xian", 1),
    "校": ("xiao", 4),
    "血": ("xue", 4),
    "咽": ("yan", 1),
    "载": ("zai", 3),
    "脏": ("zang", 1),
    "扎": ("zha", 1),
    "粘": ("zhan", 1),
    "涨": ("zhang", 3),
    "折": ("zhe", 2),
    "挣": ("zheng", 1),
    "正": ("zheng", 4),
    "转": ("zhuan", 3),
    "传": ("chuan", 2),
    "差": ("cha", 4),
    "场": ("chang", 3),
    "称": ("cheng", 1),
    "乘": ("cheng", 2),
    "冲": ("chong", 1),
    "臭": ("chou", 4),
    "畜": ("chu", 4),
    "创": ("chuang", 4),
    "单": ("dan", 1),
    "缝": ("feng", 2),
    "杆": ("gan", 1),
    "供": ("gong", 1),
    "冠": ("guan", 1),
    "横": ("heng", 2),
    "哄": ("hong", 1),
    "混": ("hun", 4),
    "济": ("ji", 4),
    "夹": ("jia", 1),
    "尽": ("jin", 4),
    "劲": ("jin", 4),
    "卷": ("juan", 3),
    "露": ("lu", 4),
    "落": ("luo", 4),
    "蒙": ("meng", 2),
    "宁": ("ning", 2),
    "弄": ("nong", 4),
    "胖": ("pang", 4),
    "漂": ("piao", 1),
    "迫": ("po", 4),
    "铺": ("pu", 1),
    "翘": ("qiao", 4),
    "切": ("qie", 1),
    "亲": ("qin", 1),
    "圈": ("quan", 1),
    "扫": ("sao", 3),
    "塞": ("sai", 1),
    "煞": ("sha", 1),
    "厦": ("sha", 4),
    "扇": ("shan", 4),
    "上": ("shang", 4),
    "稍": ("shao", 1),
    "蛇": ("she", 2),
    "什": ("shen", 2),
    "盛": ("sheng", 4),
    "识": ("shi", 2),
    "宿": ("su", 4),
    "缩": ("suo", 1),
    "弹": ("dan", 4),
    "吐": ("tu", 3),
    "拓": ("tuo", 4),
    "瓦": ("wa", 3),
    "尾": ("wei", 3),
    "削": ("xiao", 1),
}

TSV_HEADER = [
    "char",
    "base",
    "tone",
    "letter",
    "code",
    "weight",
    "level",
    "first_word",
    "default",
]


@dataclass
class Reading:
    char: str
    base: str
    tone: int
    weight: float = 0.0
    first_word: str = ""
    level: int = 6
    letter: str = ""
    default: bool = False
    order: int = 0
    position: int = 0

    @property
    def key(self) -> tuple[str, str, int]:
        return (self.char, self.base, self.tone)

    @property
    def code(self) -> str:
        return make_code(self.base, self.tone, self.letter)


@dataclass
class CodeTable:
    readings: dict[tuple[str, str, int], Reading]
    defaults: dict[str, Reading]
    total: dict[str, float]
    path: Path

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        rows = sorted(
            self.readings.values(),
            key=lambda r: (r.char, r.base, r.tone),
        )
        with self.path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
            writer.writerow(TSV_HEADER)
            for reading in rows:
                writer.writerow(
                    [
                        reading.char,
                        reading.base,
                        reading.tone,
                        reading.letter,
                        reading.code,
                        f"{reading.weight:.3f}",
                        reading.level,
                        reading.first_word,
                        1 if reading.default else 0,
                    ]
                )

    def stats(self) -> dict[str, int]:
        groups: dict[tuple[str, int], list[Reading]] = defaultdict(list)
        for reading in self.readings.values():
            groups[(reading.base, reading.tone)].append(reading)
        biggest = max(groups.values(), key=len)
        return {
            "readings": len(self.readings),
            "chars": len(self.defaults),
            "groups": len(groups),
            "largest_group": len(biggest),
            "largest_group_key": biggest[0].base + str(biggest[0].tone),
        }


def _collect(words: list[Word]) -> tuple[dict, dict[str, float]]:
    readings: dict[tuple[str, str, int], Reading] = {}
    total: dict[str, float] = defaultdict(float)
    for word in words:
        for index, (char, syllable) in enumerate(zip(word.chars, word.syllables)):
            if syllable.suffix:
                continue
            key = (char, syllable.base, syllable.tone)
            reading = readings.get(key)
            if reading is None:
                reading = Reading(
                    char=char,
                    base=syllable.base,
                    tone=syllable.tone,
                    first_word=word.hanzi,
                    level=word.level,
                )
                readings[key] = reading
            if not reading.order:
                reading.order = word.order
                reading.position = index
                reading.first_word = word.hanzi
            reading.weight += word.weight
            if word.level < reading.level:
                reading.level = word.level
            reading.order = min(reading.order, word.order)
            total[char] += word.weight
    for char in total:
        freq = float(zipf_frequency(char, "zh"))
        total[char] = freq if freq > 0 else total[char] * 0.1
    return readings, total


def _pick_defaults(readings: dict, chars: list[str]) -> None:
    by_char: dict[str, list[Reading]] = defaultdict(list)
    for reading in readings.values():
        by_char[reading.char].append(reading)
    for char in chars:
        candidates = by_char.get(char, [])
        if not candidates:
            continue
        forced = DEFAULT_READINGS.get(char)
        best = None
        if forced is not None:
            best = next(
                (r for r in candidates if r.base == forced[0] and r.tone == forced[1]),
                None,
            )
        if best is None:
            best = max(
                candidates,
                key=lambda r: (r.weight, -r.level, -r.order, -r.position, r.base, r.tone),
            )
        best.default = False
        for reading in candidates:
            reading.default = reading is best


def _assign_group_letters(
    readings: dict,
    groups: dict[tuple[str, int], list[Reading]],
    TOTAL: dict[str, float],
) -> None:
    for group_readings in groups.values():
        group_readings.sort(key=lambda r: (-TOTAL.get(r.char, 0.0), r.char))
        for index, reading in enumerate(group_readings):
            reading.letter = letter_for(index)
        # Guard against a letter collision inside the group.
        letters = [r.letter for r in group_readings]
        if len(set(letters)) != len(letters):
            raise ValueError("letter collision inside a homophone group")


def _read_frozen(path: Path) -> dict[tuple[str, str, int], tuple[str, bool]]:
    frozen: dict[tuple[str, str, int], tuple[str, bool]] = {}
    if not path.exists():
        return frozen
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            key = (row["char"], row["base"], int(row["tone"]))
            if key in frozen:
                raise ValueError(f"duplicate frozen reading {key}")
            frozen[key] = (row["letter"], row["default"] == "1")
    return frozen


def build_table(words: list[Word], path: Path) -> CodeTable:
    """Build the code table, reusing and extending the frozen file if present."""
    readings, total = _collect(words)
    chars = sorted(total, key=lambda c: (-total[c], c))
    frozen = _read_frozen(path)

    if frozen:
        groups: dict[tuple[str, int], list[Reading]] = defaultdict(list)
        for key, reading in readings.items():
            if key in frozen:
                letter, is_default = frozen[key]
                reading.letter = letter
                reading.default = is_default
            groups[(reading.base, reading.tone)].append(reading)
        # New readings are appended after the existing letters of their group.
        for group_key, group_readings in groups.items():
            used = [
                letter_index(r.letter)
                for r in group_readings
                if r.letter
            ]
            next_index = max(used, default=-1) + 1
            new = sorted(
                [r for r in group_readings if not r.letter],
                key=lambda r: (-r.weight, r.char),
            )
            for reading in new:
                reading.letter = letter_for(next_index)
                next_index += 1
        # Defaults: keep the frozen ones, complete the missing characters.
        by_char: dict[str, list[Reading]] = defaultdict(list)
        for reading in readings.values():
            by_char[reading.char].append(reading)
        for char, candidates in by_char.items():
            if any(r.default for r in candidates):
                if sum(1 for r in candidates if r.default) != 1:
                    raise ValueError(f"{char}: more than one default reading")
                continue
            best = max(
                candidates,
                key=lambda r: (r.weight, -r.level, r.base, r.tone),
            )
            best.default = True
        _validate(readings, total)
    else:
        groups = defaultdict(list)
        for reading in readings.values():
            groups[(reading.base, reading.tone)].append(reading)
        _pick_defaults(readings, chars)
        _assign_group_letters(readings, groups, total)
        _validate(readings, total)

    defaults = {r.char: r for r in readings.values() if r.default}
    table = CodeTable(readings=readings, defaults=defaults, total=dict(total), path=path)
    table.save()
    return table


def _validate(readings: dict, total: dict[str, float]) -> None:
    groups: dict[tuple[str, int], set[str]] = defaultdict(set)
    for key, reading in readings.items():
        if not reading.letter:
            raise ValueError(f"missing letter for {key}")
        code = reading.code
        if not code.endswith(reading.letter):
            raise ValueError(f"bad code {code!r}")
        group = (reading.base, reading.tone)
        if reading.letter in groups[group]:
            raise ValueError(f"letter collision {group} {reading.letter}")
        groups[group].add(reading.letter)
    chars = {r.char for r in readings.values()}
    defaults = [r for r in readings.values() if r.default]
    if len({r.char for r in defaults}) != len(chars):
        raise ValueError("every character must have exactly one default reading")
    for char in chars:
        if char not in total:
            raise ValueError(f"missing total weight for {char}")

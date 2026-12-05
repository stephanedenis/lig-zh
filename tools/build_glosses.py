#!/usr/bin/env python3
"""Build the French and English glosses for the Lig-ZH meaning fonts.

Sources, both CC BY-SA:

- **CC-CEDICT** (Chinese–English, CC BY-SA 4.0) — the reference community
  dictionary, published by MDBG: every entry is ``trad simp [pinyin] /sense/…/``.
- **CFDICT**, the Chinese–French dictionary derived from CEDICT, in its
  translated edition (CC BY-SA 3.0 for the original, CC BY-SA 4.0 for the
  adaptation), published as JSON by the french-cedict project.

For every ``(character, reading)`` pair of ``data/codes.tsv`` the script keeps
the **first usable sense** in dictionary order — the primary meaning, not the
shortest one — after dropping meta-definitions ("variant of …", "surname …",
"classifier for …"), parentheticals and cross-references. Suffix senses
("‑ologie") and one-letter noise are dropped. A reading with no sense borrows
the character's default-reading sense; a hand-written override table
(``data/glosses-overrides.tsv``) wins over everything.

The result is ``data/glosses.tsv``: character, reading, French, English. It is
small enough to live in the repository, which keeps the font build offline and
reproducible; ``tools/build_glosses.py --refresh`` downloads the sources again.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache"
TARGET = ROOT / "data" / "glosses.tsv"
OVERRIDES = ROOT / "data" / "glosses-overrides.tsv"

CEDICT_URL = (
    "https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.txt.gz"
)
FRENCH_URL = (
    "https://raw.githubusercontent.com/MityaPolianskii/french-cedict/"
    "main/data/dictionary.json.gz"
)

#: Longest gloss we accept without shrinking the annotation further.
MAX_LEN = 14

#: Senses that describe the entry instead of giving a meaning.
META_EN = (
    "variant of",
    "used in",
    "used as",
    "surname",
    "abbr.",
    "see ",
    "old variant",
    "archaic variant",
    "classifier for",
    "cl:",
    "also written",
    "taiwan pr.",
    "erhua variant",
    "same as",
    "euphemistic variant",
    "name of",
    "surname ",
)
META_FR = (
    "variante de",
    "utilisé dans",
    "utilisé comme",
    "nom de famille",
    "abréviation",
    "voir ",
    "ancienne variante",
    "classificateur pour",
    "aussi écrit",
    "prononciation de taiwan",
    "même que",
    "nom propre",
    "surnom",
)

PARENS = re.compile(r"\([^)]*\)|\[[^\]]*\]")
CLEAN = re.compile(r"\s+")
PUNCT_TAIL = re.compile(r"[\s.;:,、]+$")
SUFFIX = re.compile(r"^[-‑–—+]")


def _download(url: str, target: Path) -> Path:
    if target.exists():
        return target
    target.parent.mkdir(exist_ok=True)
    print(f"téléchargement {url}", file=sys.stderr)
    with urllib.request.urlopen(url, timeout=120) as response:
        target.write_bytes(response.read())
    return target


def _pinyin(base: str, tone: str) -> str:
    """codes.tsv ``nü`` + ``3`` → CEDICT ``nu:3``."""
    return base.replace("ü", "u:") + tone


def _senses_fr(text: str) -> list[str]:
    out: list[str] = []
    for line in text.split("\n"):
        for chunk in line.split(";"):
            chunk = chunk.strip()
            if chunk:
                out.append(chunk)
    return out


def _senses_en(text: str) -> list[str]:
    out: list[str] = []
    for chunk in text.split("/"):
        for piece in chunk.split(";"):
            piece = piece.strip()
            if piece:
                out.append(piece)
    return out


def _clean(sense: str, lang: str) -> str | None:
    """Reduce a dictionary sense to a short gloss, or drop it."""
    low = sense.lower()
    meta = META_EN if lang == "en" else META_FR
    if any(low.startswith(prefix) for prefix in meta):
        return None
    if "[" in sense or "|" in sense or "..." in sense:
        return None
    if SUFFIX.match(sense):
        return None
    sense = PARENS.sub(" ", sense)
    sense = sense.strip(" -–—,;:.")
    if lang == "en":
        for prefix in ("to ", "a ", "the "):
            if sense.lower().startswith(prefix):
                sense = sense[len(prefix):]
                break
    sense = sense.split(",")[0].strip()
    sense = CLEAN.sub(" ", sense)
    sense = PUNCT_TAIL.sub("", sense)
    if not sense or len(sense) > MAX_LEN:
        return None
    if not re.search(r"[A-Za-zÀ-ÿœ]", sense):
        return None
    if re.fullmatch(r"[\W\d]+", sense):
        return None
    return sense


def _shorten(sense: str, lang: str) -> str | None:
    """Last resort: cut a long sense at a word boundary."""
    low = sense.lower()
    meta = META_EN if lang == "en" else META_FR
    if any(low.startswith(prefix) for prefix in meta):
        return None
    if "[" in sense or "|" in sense or "..." in sense or SUFFIX.match(sense):
        return None
    noun = PARENS.sub(" ", sense).strip()
    if lang == "en":
        noun = noun.removeprefix("to ").removeprefix("the ").removeprefix("a ")
    noun = noun.split(";")[0].split(",")[0].strip()
    words = noun.split()
    while words and len(" ".join(words)) > MAX_LEN:
        words.pop()
    value = " ".join(words).strip(" -–—,;:.")
    # Une coupe au milieu d'un groupe prépositionnel laisse « garder dans la » :
    # on retire les mots outils qui traînent en fin de glose.
    stop = {
        "à", "de", "la", "le", "les", "un", "une", "des", "du", "au", "aux",
        "et", "ou", "pour", "dans", "sur", "avec", "en", "par", "se", "s'",
        "the", "of", "in", "to", "a", "an", "on", "by", "with", "for", "and",
        "or", "at", "from", "as", "that",
    }
    while True:
        parts = value.split()
        if len(parts) > 1 and parts[-1].lower() in stop:
            value = " ".join(parts[:-1]).strip(" -–—,;:.'")
            continue
        break
    if not re.search(r"[A-Za-zÀ-ÿœ]", value):
        return None
    if re.fullmatch(r"[\W\d]+", value):
        return None
    return value


def _pick(candidates: list[str], lang: str) -> str | None:
    """First usable sense, in dictionary order."""
    for sense in candidates:
        value = _clean(sense, lang)
        if value:
            return value
    for sense in candidates:
        value = _shorten(sense, lang)
        if value and re.search(r"[A-Za-zÀ-ÿœ]", value):
            return value
    return None


def _load_cedict(path: Path) -> dict[str, dict[str, list[str]]]:
    """simplified → pinyin → senses (English)."""
    table: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("#"):
                continue
            match = re.match(r"^(\S+) (\S+) \[([^\]]+)\] /(.*)/\s*$", line)
            if not match:
                continue
            _trad, simp, pinyin, body = match.groups()
            table[simp][pinyin].extend(_senses_en(body))
    return table


def _load_french(path: Path) -> dict[str, dict[str, list[str]]]:
    """simplified → pinyin → senses (French)."""
    table: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for entry in json.load(handle):
            simp = entry.get("simplified", "")
            pinyin = entry.get("pinyin", "")
            text = entry.get("translation") or ""
            if len(simp) != 1 or not pinyin or not text:
                continue
            table[simp][pinyin].extend(_senses_fr(text))
    return table


def _load_codes() -> list[dict[str, str]]:
    with (ROOT / "data" / "codes.tsv").open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def _load_overrides() -> dict[tuple[str, str], tuple[str, str]]:
    if not OVERRIDES.exists():
        return {}
    out = {}
    with OVERRIDES.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            out[(row["char"], row["reading"])] = (row["fr"], row["en"])
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Extrait les gloses FR/EN.")
    parser.add_argument("--refresh", action="store_true", help="télécharger à nouveau")
    parser.add_argument("--sample", type=int, default=0, help="afficher N lignes")
    args = parser.parse_args()

    CACHE.mkdir(exist_ok=True)
    cedict_path = CACHE / "cedict.gz"
    french_path = CACHE / "french-cedict.json.gz"
    if args.refresh:
        for path in (cedict_path, french_path):
            path.unlink(missing_ok=True)
    cedict = _load_cedict(_download(CEDICT_URL, cedict_path))
    french = _load_french(_download(FRENCH_URL, french_path))
    overrides = _load_overrides()

    codes = _load_codes()
    rows = []
    for row in codes:
        char = row["char"]
        reading = _pinyin(row["base"], row["tone"])
        rows.append(
            {
                "char": char,
                "reading": reading,
                "fr": _pick(french.get(char, {}).get(reading, []), "fr") or "",
                "en": _pick(cedict.get(char, {}).get(reading, []), "en") or "",
            }
        )

    stats = defaultdict(int)

    # Overrides first, so the fallback below copies a corrected default sense.
    for item in rows:
        if (item["char"], item["reading"]) in overrides:
            item["fr"], item["en"] = overrides[(item["char"], item["reading"])]
            stats["override"] += 1

    by_char: dict[str, list[dict[str, str]]] = defaultdict(list)
    for item in rows:
        by_char[item["char"]].append(item)
    defaults = {
        r["char"]: _pinyin(r["base"], r["tone"]) for r in codes if r.get("default") == "1"
    }

    # Per-language fallback: reading → default reading → first glossed reading.
    for item in rows:
        for lang in ("fr", "en"):
            if item[lang]:
                stats[f"{lang}_direct"] += 1
                continue
            donor = next(
                (
                    other
                    for other in by_char[item["char"]]
                    if other["reading"] == defaults.get(item["char"]) and other[lang]
                ),
                None,
            )
            if donor is None:
                donor = next(
                    (other for other in by_char[item["char"]] if other[lang]), None
                )
            if donor:
                item[lang] = donor[lang]
                stats[f"{lang}_fallback"] += 1
            else:
                stats[f"{lang}_missing"] += 1

    for item in rows:
        item["fr"] = item["fr"] or "?"
        item["en"] = item["en"] or "?"

    TARGET.parent.mkdir(exist_ok=True)
    with TARGET.open("w", encoding="utf-8") as handle:
        handle.write("char\treading\tfr\ten\n")
        for item in rows:
            handle.write(
                f"{item['char']}\t{item['reading']}\t{item['fr']}\t{item['en']}\n"
            )

    print(f"lignes       {len(rows)}")
    print(f"fr           {stats['fr_direct']} directs, {stats['fr_fallback']} repliés, {stats['fr_missing']} manquants")
    print(f"en           {stats['en_direct']} directs, {stats['en_fallback']} repliés, {stats['en_missing']} manquants")
    print(f"corrections  {stats['override']} manuelles")
    print(f"fichier      {TARGET} ({TARGET.stat().st_size / 1e3:.0f} kB)")

    longest_fr = max(rows, key=lambda x: len(x["fr"]))
    longest_en = max(rows, key=lambda x: len(x["en"]))
    print(f"plus long fr {longest_fr['char']} « {longest_fr['fr']} » ({len(longest_fr['fr'])})")
    print(f"plus long en {longest_en['char']} « {longest_en['en']} » ({len(longest_en['en'])})")

    sample = "是吃好行水市的了么学生银行音乐长大觉得朋友"
    for char in sample:
        for item in by_char[char]:
            print(f"  {char} {item['reading']:<8} {item['fr']:<12} {item['en']}")
    if args.sample:
        import random

        random.seed(7)
        print("--- échantillon ---")
        for item in random.sample(rows, args.sample):
            print(f"  {item['char']} {item['reading']:<8} {item['fr']:<12} {item['en']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

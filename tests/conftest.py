"""Shared fixtures for the Lig-ZH tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def lexicon(root: Path) -> dict:
    path = root / "dist" / "lexicon.json"
    if not path.exists():
        pytest.skip("run `make build` first")
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def words():
    from ligzh.data import load_words

    return load_words()


@pytest.fixture(scope="session")
def table(words, root: Path):
    from ligzh.codes import build_table

    return build_table(words, root / "data" / "codes.tsv")


@pytest.fixture(scope="session")
def built(root: Path) -> Path:
    from ligzh.font import build

    build()
    return root


@pytest.fixture(scope="session")
def font_path(built: Path) -> Path:
    return built / "dist" / "LigZH-Regular.ttf"


@pytest.fixture(scope="session")
def font(font_path: Path):
    from fontTools.ttLib import TTFont

    return TTFont(font_path)

@pytest.fixture(scope="session")
def font_fr_path(built: Path) -> Path:
    return built / "dist" / "LigZHFR-Regular.ttf"


@pytest.fixture(scope="session")
def font_en_path(built: Path) -> Path:
    return built / "dist" / "LigZHEN-Regular.ttf"


@pytest.fixture(scope="session")
def font_fr(font_fr_path):
    from fontTools.ttLib import TTFont

    return TTFont(font_fr_path)


@pytest.fixture(scope="session")
def font_en(font_en_path):
    from fontTools.ttLib import TTFont

    return TTFont(font_en_path)

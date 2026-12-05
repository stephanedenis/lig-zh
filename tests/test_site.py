"""The deliverable: the site, the fonts, the docs, the data, no French."""

from __future__ import annotations

import json
import shutil
import subprocess


def test_files_exist(root):
    for relative in (
        "index.html",
        "test.html",
        "favicon.svg",
        "README.md",
        "LICENSE",
        "NOTICE.md",
        "OFL.txt",
        "Makefile",
        "pyproject.toml",
        "requirements.txt",
        "package.json",
        ".gitignore",
        ".nojekyll",
        "dist/fonts.css",
        "dist/lexicon.json",
        "dist/LigZH-Regular.ttf",
        "dist/LigZH-Regular.woff2",
        "dist/LigZHPlain-Regular.ttf",
        "dist/LigZHPlain-Regular.woff2",
        "dist/LigZHFR-Regular.ttf",
        "dist/LigZHFR-Regular.woff2",
        "dist/LigZHEN-Regular.ttf",
        "dist/LigZHEN-Regular.woff2",
        "data/glosses.tsv",
        "data/glosses-overrides.tsv",
        "data/lessons.json",
        "data/codes.tsv",
        "web/style.css",
        "web/app.js",
        "tools/install-user-font.sh",
    ):
        assert (root / relative).exists(), relative
    for level in range(1, 7):
        assert (root / "data" / "hsk" / f"hsk{level}.json").exists()


def test_html(root):
    html = (root / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in html
    assert "Lig-ZH" in html
    assert "Lig-ZH Plain" in html
    assert "Lig-ZH FR" in html
    assert "Lig-ZH EN" in html
    assert "2 632" in html
    assert "5 000" in html
    assert "shi4a" in html
    assert 'dist/fonts.css' in html
    assert '"web/app.js"' in html
    assert 'lang="zh-Hans"' in html
    assert "calt" in html
    for anchor in ("view-read", "view-table", "view-quiz", "view-paste"):
        assert f'id="{anchor}"' in html
    for field in ("hero-sample", "lesson", "table-body", "quiz-options", "paste-editor", "toast", "tone-chart"):
        assert f'id="{field}"' in html
    assert "5 = neutral" in html


def test_test_page(root):
    html = (root / "test.html").read_text(encoding="utf-8")
    assert "Lig-ZH" in html
    assert "ss01" in html
    assert "document.fonts" in html
    assert "dist/fonts.css" in html
    assert "tone-chart" in html


def test_fonts_css(root):
    css = (root / "dist" / "fonts.css").read_text(encoding="utf-8")
    assert '@font-face' in css
    assert 'font-family: "Lig-ZH"' in css
    assert 'font-family: "Lig-ZH Plain"' in css
    assert 'font-family: "Lig-ZH FR"' in css
    assert 'font-family: "Lig-ZH EN"' in css
    assert "LigZH-Regular.woff2" in css
    assert "LigZHPlain-Regular.woff2" in css
    assert "LigZHFR-Regular.woff2" in css
    assert "LigZHEN-Regular.woff2" in css


def test_js_syntax(root):
    node = shutil.which("node")
    if not node:
        return
    result = subprocess.run(
        [node, "--check", str(root / "web" / "app.js")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_lexicon_stats(lexicon):
    stats = lexicon["stats"]
    assert stats["words"] == 5000
    assert stats["chars"] == 2632
    assert stats["readings"] == 2848
    assert stats["substitutions"] == 382


def test_lessons_are_english(root):
    data = json.loads((root / "data" / "lessons.json").read_text(encoding="utf-8"))
    assert len(data) == 10
    for lesson in data:
        for line in lesson["lines"]:
            assert "en" in line
            assert "fr" not in line


def test_no_french_in_lexicon(lexicon):
    blob = json.dumps(lexicon, ensure_ascii=False)
    assert '"fr"' not in blob
    for word in lexicon["words"]:
        assert "fr" not in word
        assert word["en"]


def test_readme(root):
    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "# Lig-ZH" in readme
    assert "## The code" in readme
    assert "## The font" in readme
    assert "## Limits" in readme
    assert "shi4a" in readme
    assert "OFL" in readme
    assert "CC BY-SA" in readme
    assert "MIT" in readme
    assert "Noto" in readme
    assert "HSK" in readme


def test_licenses(root):
    license_text = (root / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in license_text
    assert "2026" in license_text
    notice = (root / "NOTICE.md").read_text(encoding="utf-8")
    assert "HSK" in notice
    assert "wordfreq" in notice
    assert "Noto" in notice
    assert "OFL" in notice
    assert "CC BY-SA" in notice
    assert "MIT" in notice
    ofl = (root / "OFL.txt").read_text(encoding="utf-8")
    assert "SIL Open Font License" in ofl


def test_build_files(root):
    makefile = (root / "Makefile").read_text(encoding="utf-8")
    for target in ("build:", "data:", "font:", "test:", "site:", "user-font:"):
        assert target in makefile
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert "ligzh" in pyproject
    assert "fonttools" in pyproject
    requirements = (root / "requirements.txt").read_text(encoding="utf-8")
    assert "fonttools" in requirements
    package = json.loads((root / "package.json").read_text(encoding="utf-8"))
    assert package["name"] == "lig-zh"
    gitignore = (root / ".gitignore").read_text(encoding="utf-8")
    assert ".venv" in gitignore
    assert (root / ".nojekyll").exists()
    favicon = (root / "favicon.svg").read_text(encoding="utf-8")
    assert "<svg" in favicon


def test_sizes(root):
    assert (root / "dist" / "LigZH-Regular.woff2").stat().st_size < 1_000_000
    assert (root / "dist" / "LigZHPlain-Regular.woff2").stat().st_size < 1_000_000
    assert (root / "dist" / "lexicon.json").stat().st_size < 3_000_000

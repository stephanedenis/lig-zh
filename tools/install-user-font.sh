#!/usr/bin/env bash
# Install Lig-ZH FR in the user profile and make Chrome use it for Chinese.
#
# The font family is installed as "LigZH FR", without the hyphen: fontconfig
# and Chrome parse a hyphen in a family name as a style separator, so
# "Lig-ZH FR" matches nothing when it is asked for as a system font.
#
#   1. copy dist/LigZHFR-Regular.ttf to ~/.local/share/fonts, family renamed
#   2. add a fontconfig rule: Chinese patterns prefer it
#   3. set Chrome's per-script fonts (Chinese Simplified) to "LigZH FR",
#      which requires Chrome to be closed
#
# Re-run it after `make build` to refresh the installed copy.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FONT_SRC="$ROOT/dist/LigZHFR-Regular.ttf"
FAMILY="LigZH FR"
FONT_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/fonts"
CONF_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/fontconfig/conf.d"
CONF_FILE="$CONF_DIR/60-lig-zh-fr.conf"

if [[ ! -f "$FONT_SRC" ]]; then
  echo "fonte absente : $FONT_SRC — lance « make build » d'abord." >&2
  exit 1
fi

PYTHON="$ROOT/.venv/bin/python"
[[ -x "$PYTHON" ]] || PYTHON="$(command -v python3)"

mkdir -p "$FONT_DIR" "$CONF_DIR"

# 1. La fonte installée porte le nom de famille sans tiret.
"$PYTHON" - "$FONT_SRC" "$FONT_DIR/LigZHFR-Regular.ttf" "$FAMILY" <<'PY'
import sys
from fontTools.ttLib import TTFont

source, target, family = sys.argv[1:4]
font = TTFont(source)
for record in font["name"].names:
    if record.nameID in (1, 16):
        record.string = family
    elif record.nameID == 4:
        record.string = f"{family} Regular"
    elif record.nameID == 6:
        record.string = "LigZHFR-Regular"
font.save(target)
print(f"fonte installée : {target} ({family})")
PY

# 2. Règle fontconfig : le chinois préfère cette famille.
cat > "$CONF_FILE" <<'XML'
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <!-- Le chinois prend LigZH FR quand une famille générique est demandée. -->
  <match target="pattern">
    <test name="lang" compare="contains"><string>zh</string></test>
    <test name="family" compare="eq"><string>sans-serif</string></test>
    <edit name="family" mode="prepend" binding="strong"><string>LigZH FR</string></edit>
  </match>
  <match target="pattern">
    <test name="lang" compare="contains"><string>zh</string></test>
    <test name="family" compare="eq"><string>system-ui</string></test>
    <edit name="family" mode="prepend" binding="strong"><string>LigZH FR</string></edit>
  </match>

  <!-- Les sites chinois demandent presque toujours une de ces familles : on
       les préfixe avec LigZH FR. La famille demandée reste derrière, donc les
       caractères hors des 2 632 HSK gardent leur glyphe chinois. -->
  <alias binding="same"><family>PingFang SC</family><prefer><family>LigZH FR</family></prefer></alias>
  <alias binding="same"><family>Hiragino Sans GB</family><prefer><family>LigZH FR</family></prefer></alias>
  <alias binding="same"><family>Microsoft YaHei</family><prefer><family>LigZH FR</family></prefer></alias>
  <alias binding="same"><family>Noto Sans SC</family><prefer><family>LigZH FR</family></prefer></alias>
  <alias binding="same"><family>Source Han Sans SC</family><prefer><family>LigZH FR</family></prefer></alias>
  <alias binding="same"><family>Source Han Sans CN</family><prefer><family>LigZH FR</family></prefer></alias>
  <alias binding="same"><family>Noto Sans CJK SC</family><prefer><family>LigZH FR</family></prefer></alias>
  <alias binding="same"><family>SimHei</family><prefer><family>LigZH FR</family></prefer></alias>
  <alias binding="same"><family>Heiti SC</family><prefer><family>LigZH FR</family></prefer></alias>
  <alias binding="same"><family>STHeiti</family><prefer><family>LigZH FR</family></prefer></alias>
  <alias binding="same"><family>WenQuanYi Micro Hei</family><prefer><family>LigZH FR</family></prefer></alias>
</fontconfig>
XML

fc-cache -f >/dev/null
echo "règle fontconfig : $CONF_FILE"
fc-match -s "sans-serif:lang=zh-cn" -f '  → %{family}\n' | head -2

# 3. Chrome : polices par écriture (chinois simplifié = Hans).
mapfile -t PROFILES < <(for base in "$HOME/.config/google-chrome" "$HOME/.config/chromium"; do
  [[ -d "$base/Default" ]] && echo "$base/Default"
done)

if [[ ${#PROFILES[@]} -eq 0 ]]; then
  echo "profil Chrome introuvable — le réglage Chrome est sauté."
  exit 0
fi

# SingletonLock est un lien symbolique vers « hôte-pid » : -e suit le lien et
# renvoie faux alors que Chrome tourne, d'où le test sur -L.
if [[ -L "$HOME/.config/google-chrome/SingletonLock" || -e "$HOME/.config/google-chrome/SingletonLock" \
   || -L "$HOME/.config/chromium/SingletonLock" || -e "$HOME/.config/chromium/SingletonLock" ]]; then
  echo
  echo "Chrome tourne : ferme-le puis relance ce script pour le réglage Chrome."
  echo "(Chrome n'expose pas les polices par écriture dans ses réglages ; c'est"
  echo " le pref webkit.webprefs.fonts.*.Hans que ce script écrit.)"
  exit 0
fi

"$PYTHON" - "${PROFILES[@]}" "$FAMILY" <<'PY'
import json
import sys
from pathlib import Path

family = sys.argv[-1]
for profile in sys.argv[1:-1]:
    path = Path(profile) / "Preferences"
    if not path.exists():
        continue
    data = json.loads(path.read_text(encoding="utf-8") or "{}")
    fonts = data.setdefault("webkit", {}).setdefault("webprefs", {}).setdefault("fonts", {})
    for key in ("standard", "sansserif", "serif", "fixed"):
        fonts.setdefault(key, {})["Hans"] = family
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(f"Chrome : {path} → Hans = {family}")
PY

echo
echo "C'est prêt. Relance Chrome : les pages en chinois simplifié sont"
echo "annotées du sens français. Pour revenir en arrière, choisis une autre"
echo "police dans chrome://settings/fonts."

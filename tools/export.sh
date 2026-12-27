#!/usr/bin/env bash
# Stellt das oeffentliche Paket zusammen: nur eigene Dateien, die Daten des Demos neu erzeugt
# mit der freien Schrift, fertige Kassetten und Bilder dazu, am Ende eine Pruefung auf Dinge,
# die nicht hinein duerfen. Veroeffentlicht nichts.
#
#   tools/export.sh [ziel]        Standard: dist/zxlab
#
# Braucht das eingerichtete Projekt (tools/venv, tools/bin, web/jsspeccy).
set -euo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
DST=${1:-$SRC/dist/zxlab}
PY=$SRC/tools/venv/bin/python
cd "$SRC"

FILES=(
  README.md README.de.md LICENSE NOTICE.md CLAUDE.md Makefile start.sh setup.sh .gitignore .gitattributes
  start.cmd setup.cmd serve.cmd build.cmd tools/findpy.cmd
  src/hello.bas src/border.asm src/ut26.asm src/ut26de.asm src/ut26/intro.asm src/lib/tape.inc
  assets/ut26/README.md assets/ut26/logo.svg assets/ut26/logo-3200.png
  "assets/ut26/Outfit[wght].ttf" assets/ut26/Outfit-OFL.txt
  tools/setup.py tools/build.py tools/bas2tap.py
  tools/serve.py tools/manifest.py tools/bascheck.mjs tools/shot.mjs tools/film.py
  tools/ut26_assets.py tools/ut26_logo.mjs tools/jsspeccy_fix.py tools/export.sh tools/package.json tools/package-lock.json
  tools/patches/zmakebas-zxlab.patch
  tests/oracle.py tests/difftest.py tests/convtest.py tests/zx.py tests/corpus.txt
  web/index.html web/basic.mjs
  docs/index.html docs/.nojekyll
)

# Das Ziel behaelt sein .git, alles andere wird neu aufgebaut
mkdir -p "$DST"
find "$DST" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
for f in "${FILES[@]}"; do
  mkdir -p "$DST/$(dirname "$f")"
  cp -p "$f" "$DST/$f"
done
# Private Anspielung im Begruessungstext
sed -i 's/Hello from zxlab (NUC)/   Hello from zxlab   /' "$DST/src/hello.bas"
if grep -q 'NUC' "$DST/src/hello.bas" || ! grep -q '"   Hello from zxlab   "' "$DST/src/hello.bas"; then
  echo "export: der Gruss in src/hello.bas ist nicht der erwartete, bitte die Ersetzung anpassen" >&2; exit 1
fi

# Daten des Demos mit der freien Schrift (die Hausschrift liegt im Ziel nicht vor)
"$PY" "$DST/tools/ut26_assets.py" >/dev/null
grep -q 'Schrift: Outfit' "$DST/src/ut26/assets_de.inc" "$DST/src/ut26/assets_en.inc" \
  || { echo "export: Daten sind nicht mit der freien Schrift erzeugt" >&2; exit 1; }

# Kassetten bauen (mit den Werkzeugen dieses Projekts), als fertige Dateien nach tapes/
ln -s "$SRC/tools/bin" "$DST/tools/bin"
ln -s "$SRC/web/jsspeccy" "$DST/web/jsspeccy"
make -s -C "$DST" >/dev/null
mkdir -p "$DST/tapes" "$DST/docs"
cp "$DST"/web/tapes/*.tap "$DST/tapes/"

# Bilder fuer die README: die Seite aus dem Browser-Emulator, das Demo aus dem Simulator
PORT=8049
python3 "$DST/tools/serve.py" $PORT 127.0.0.1 >/dev/null 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true' EXIT
sleep 1
shot() { (cd "$SRC" && node tools/shot.mjs "$@" --url "http://127.0.0.1:$PORT/" >/dev/null); }
shot hello --wait 5 --page --lang en --out "$DST/docs/zxlab.png"
shot hello --wait 5 --page --lang de --out "$DST/docs/zxlab.de.png"
# Eine Zeile, die der Editor ablehnt (nur getippt, nicht gespeichert), und die aufgeklappte Tastatur.
# Die Zeile mit der Uhrzeit des Builds ist ausgeblendet, damit das Bild bei jedem Lauf dasselbe ist.
shot hello --wait 3 --lang en --edit '160 PRNT "hi"{Enter}' --element aside --hide '#status' --out "$DST/docs/syntax.png"
shot hello --wait 3 --lang de --edit '160 PRNT "hi"{Enter}' --element aside --hide '#status' --out "$DST/docs/syntax.de.png"
shot hello --wait 3 --lang en --query keys --element section --out "$DST/docs/keyboard.png"
shot hello --wait 3 --lang de --query keys --element section --out "$DST/docs/keyboard.de.png"
kill $SERVER 2>/dev/null || true
trap - EXIT
"$PY" "$SRC/tools/film.py" "$DST/web/tapes/ut26.tap" --seconds 112 \
  --sheet "$DST/docs/ut26.png" --at 8,13.2,27,49,66,82,94,104 --cols 4 --scale 1 >/dev/null
# border aus dem Simulator statt aus dem Browser: dort ist das Bild bei jedem Lauf dasselbe
"$PY" "$SRC/tools/film.py" "$DST/web/tapes/border.tap" --seconds 2 \
  --png "$DST/docs/border.png" --at 1.5 --scale 2 >/dev/null

# Aufraeumen: nichts Erzeugtes ausser tapes/ und docs/ bleibt liegen
rm -f "$DST/tools/bin" "$DST/web/jsspeccy"
rm -rf "$DST/web/tapes" "$DST/build" "$DST/tools/__pycache__" "$DST/tests/__pycache__"

# Pruefung: keine lizenzpflichtige Schrift, keine privaten Spuren, keine fremden Binaerdateien
bad=0
if find "$DST" -path "$DST/.git" -prune -o \( -name '*.woff2' -o -name '*.rom' -o -name '*.wasm' -o -name '*.szx' -o -name '*.mp4' \) -print | grep -q .; then
  echo "export: fremde oder lizenzpflichtige Datei im Paket:" >&2
  find "$DST" -path "$DST/.git" -prune -o \( -name '*.woff2' -o -name '*.rom' -o -name '*.wasm' -o -name '*.szx' -o -name '*.mp4' \) -print >&2
  bad=1
fi
if grep -rIl --exclude-dir=.git -e 'UntroubleCy-ExtraBold.woff2)' -e 'tail89499e' -e 'nuc7i5' -e '/home/' "$DST" | grep -v -e '/tools/export.sh$' -e '/tools/ut26_assets.py$' -e '/CLAUDE.md$' | grep -q .; then
  echo "export: private Spuren in:" >&2
  grep -rIl --exclude-dir=.git -e 'UntroubleCy-ExtraBold.woff2)' -e 'tail89499e' -e 'nuc7i5' -e '/home/' "$DST" | grep -v -e '/tools/export.sh$' -e '/tools/ut26_assets.py$' -e '/CLAUDE.md$' >&2
  bad=1
fi
if grep -rIlE --exclude-dir=.git '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(de|com|net|org)\b' "$DST" | grep -v -e '/LICENSE$' -e 'package-lock.json$' | grep -q .; then
  echo "export: E-Mail-Adresse in:" >&2
  grep -rIlE --exclude-dir=.git '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(de|com|net|org)\b' "$DST" | grep -v -e '/LICENSE$' -e 'package-lock.json$' >&2
  bad=1
fi
[ $bad = 0 ] || exit 1

echo "Paket: $DST"
(cd "$DST" && find . -path ./.git -prune -o -type f -print | sort | sed 's/^/  /')
du -sh --exclude=.git "$DST" | cut -f1

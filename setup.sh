#!/usr/bin/env bash
# zxlab setup: downloads and builds the third-party parts that are deliberately
# NOT part of this repository, each from its original source and at a pinned version:
#
#   JSSpeccy 3.2   emulator (GPL-3.0); its release bundles the Spectrum ROM images
#   sjasmplus      Z80 assembler (BSD-3-Clause), built from source
#   zmakebas       BASIC text -> .tap (public domain), built from source + tools/patches
#
#   ./setup.sh          emulator + build tools, then builds the demo tapes
#   ./setup.sh --dev    additionally: Python venv (ROM tests, film tool) and Playwright (screenshots)
#
# Needs: bash, curl, unzip, tar (with xz), patch, make, a C and a C++ compiler, python3.
set -euo pipefail
cd "$(dirname "$0")"

JSSPECCY_URL="https://github.com/gasman/jsspeccy3/releases/download/v3.2/jsspeccy-3.2.zip"
JSSPECCY_SHA="5434b5565da96a05089491f722c8fbcd8b3b70ab0277746309d2ee1db1fdbcb9"
SJASMPLUS_URL="https://github.com/z00m128/sjasmplus/releases/download/v1.24.1/sjasmplus-1.24.1-src.tar.xz"
SJASMPLUS_SHA="d7788d5cfc53170813c0639c68951cba73348209d36ca993e3a6f38be61d356d"
ZMAKEBAS_COMMIT="667090faf392e0083bbcf238084dcdd996957285"
ZMAKEBAS_URL="https://github.com/z00m128/zmakebas/archive/$ZMAKEBAS_COMMIT.tar.gz"
ZMAKEBAS_C_SHA="64f46fc610c40a90dbb9f103180262e15d10724c6d2ec38a340dca85aea9d1a9"   # zmakebas.c before patching

say()  { printf '\n== %s\n' "$*"; }
die()  { printf 'setup: %s\n' "$*" >&2; exit 1; }
sha()  { if command -v sha256sum >/dev/null; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }
check() { [ "$(sha "$1")" = "$2" ] || die "checksum mismatch for $1 - not using it"; }
fetch() { [ -s "$2" ] || curl -fsSL --retry 2 -o "$2" "$1" || die "download failed: $1"; }

for tool in curl unzip tar patch make cc c++ python3; do
  command -v "$tool" >/dev/null || die "missing tool: $tool"
done
mkdir -p vendor/dl tools/bin

say "JSSpeccy 3.2 (emulator, GPL-3.0)"
fetch "$JSSPECCY_URL" vendor/dl/jsspeccy-3.2.zip
check vendor/dl/jsspeccy-3.2.zip "$JSSPECCY_SHA"
rm -rf vendor/jsspeccy-3.2 && mkdir -p vendor/jsspeccy-3.2
unzip -q -o vendor/dl/jsspeccy-3.2.zip -x '__MACOSX/*' '*.DS_Store' -d vendor/jsspeccy-3.2
rm -rf web/jsspeccy && mkdir -p web/jsspeccy
cp -R vendor/jsspeccy-3.2/jsspeccy/. web/jsspeccy/
rm -f web/jsspeccy/*.map
cp vendor/jsspeccy-3.2/COPYING web/jsspeccy/COPYING
cp vendor/jsspeccy-3.2/favicon.ico web/favicon.ico
# Work around a bug in JSSpeccy 3.2's snapshot reader that breaks instant tape loading
# (one padding byte in each of its loader snapshots, see the tool for the details)
python3 tools/jsspeccy_fix.py

say "sjasmplus 1.24.1 (Z80 assembler, BSD-3-Clause)"
if [ ! -x tools/bin/sjasmplus ]; then
  fetch "$SJASMPLUS_URL" vendor/dl/sjasmplus-src.tar.xz
  check vendor/dl/sjasmplus-src.tar.xz "$SJASMPLUS_SHA"
  rm -rf vendor/sjasmplus && mkdir -p vendor/sjasmplus
  tar -xJf vendor/dl/sjasmplus-src.tar.xz -C vendor/sjasmplus --strip-components=1
  make -C vendor/sjasmplus -j"$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 2)" >vendor/sjasmplus-build.log 2>&1 \
    || die "building sjasmplus failed, see vendor/sjasmplus-build.log"
  cp vendor/sjasmplus/sjasmplus tools/bin/
fi
tools/bin/sjasmplus --version 2>&1 | head -1

say "zmakebas (BASIC -> .tap, public domain) with the zxlab patch"
if [ ! -x tools/bin/zmakebas ]; then
  fetch "$ZMAKEBAS_URL" vendor/dl/zmakebas.tar.gz
  rm -rf vendor/zmakebas && mkdir -p vendor/zmakebas
  tar -xzf vendor/dl/zmakebas.tar.gz -C vendor/zmakebas --strip-components=1
  check vendor/zmakebas/zmakebas.c "$ZMAKEBAS_C_SHA"
  patch -s -p1 -d vendor/zmakebas < tools/patches/zmakebas-zxlab.patch
  make -C vendor/zmakebas >vendor/zmakebas-build.log 2>&1 || die "building zmakebas failed, see vendor/zmakebas-build.log"
  cp vendor/zmakebas/zmakebas tools/bin/
fi
echo "zmakebas ready"

if [ "${1:-}" = "--dev" ]; then
  say "Python venv: SkoolKit (ROM tests), numpy, Pillow, ffmpeg (film tool)"
  [ -x tools/venv/bin/python ] || python3 -m venv tools/venv
  tools/venv/bin/pip install -q skoolkit numpy pillow imageio-ffmpeg
  # Playwright needs Node.js 20 or newer; without it only tools/shot.mjs is unavailable
  if command -v npm >/dev/null && node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 20 ? 0 : 1)' 2>/dev/null; then
    say "Playwright (screenshots with tools/shot.mjs)"
    (cd tools && npm install --silent && npx --yes playwright-core install chromium-headless-shell) \
      || echo "Playwright could not be installed: tools/shot.mjs will not work, everything else does"
  else
    echo "Node.js 20+ with npm not found: skipping Playwright (only needed for tools/shot.mjs)"
  fi
fi

say "Building the tapes"
make

cat <<'MSG'

Done. Start the page with

    make serve          # http://127.0.0.1:8040/

and pick a program on the right. Click into the Spectrum screen first: browsers only
play sound after a click.
MSG
